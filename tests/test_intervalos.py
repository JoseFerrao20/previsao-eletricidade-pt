"""Calibração conformal dos intervalos (dados sintéticos)."""

import numpy as np
import pandas as pd

from eletricidade import backtest, intervalos


def _previsoes(n_semanas=20, desvio=100.0, largura=50.0, seed=0):
    """Previsões com intervalos estreitos de mais: o erro real tem desvio >> largura."""
    rng = np.random.default_rng(seed)
    linhas = []
    for k in range(n_semanas):
        semana = pd.Timestamp("2025-01-06") + pd.Timedelta(weeks=k)
        for d in range(7):
            for h in range(24):
                y = 5000 + rng.normal(0, desvio)
                linhas.append((semana, semana + pd.Timedelta(days=d), h, 1, "consumo", y, 5000.0))
    df = pd.DataFrame(linhas, columns=["semana", "dia", "hora", "lead", "alvo", "y", "lightgbm"])
    df["lightgbm_p10"] = df["lightgbm"] - largura
    df["lightgbm_p90"] = df["lightgbm"] + largura
    df["naive_sazonal"] = df["lightgbm"]
    return df


def test_calibracao_corrige_cobertura_sem_olhar_para_a_semana():
    df = intervalos.calibrar_backtest(_previsoes())
    # as primeiras semanas não têm passado suficiente
    primeiras = df["semana"] < df["semana"].min() + pd.Timedelta(weeks=intervalos.MIN_SEMANAS)
    assert df.loc[primeiras, "lightgbm_p10c"].isna().all()
    resto = df[~primeiras]
    crua = ((resto["y"] >= resto["lightgbm_p10"]) & (resto["y"] <= resto["lightgbm_p90"])).mean()
    cal = ((resto["y"] >= resto["lightgbm_p10c"]) & (resto["y"] <= resto["lightgbm_p90c"])).mean()
    assert crua < 0.5 and abs(cal - 0.8) < 0.05


def test_calibracao_nao_usa_a_propria_semana():
    df = _previsoes()
    ultima = df["semana"] == df["semana"].max()
    alterado = df.copy()
    alterado.loc[ultima, "y"] += 10_000  # semana avaliada absurda
    a = intervalos.calibrar_backtest(df).loc[ultima, "lightgbm_p90c"]
    b = intervalos.calibrar_backtest(alterado).loc[ultima, "lightgbm_p90c"]
    np.testing.assert_allclose(a, b)


def test_resumo_compara_nas_mesmas_linhas():
    t = backtest.resumir_intervalos(intervalos.calibrar_backtest(_previsoes()))
    assert set(t["modelo"]) == {"lightgbm", "lightgbm_calibrado", "naive_empirico"}
    assert t["n"].nunique() == 1


def test_producao_aplica_a_calibracao_do_ultimo_backtest(tmp_path):
    from eletricidade import producao

    bt = intervalos.calibrar_backtest(_previsoes())
    intervalos.ajustes_producao(bt).to_csv(tmp_path / producao.FICH_CALIBRACAO, index=False)
    prev = pd.DataFrame(
        {"alvo": "consumo", "lead": 1, "hora": range(24), "previsao": 5000.0, "p10": 4950.0, "p90": 5050.0}
    )
    cal = producao.calibrar_intervalos(prev, pasta=tmp_path)
    assert cal["intervalo_calibrado"].all()
    assert (cal["p10"] < 4950).all() and (cal["p90"] > 5050).all()
    assert not producao.calibrar_intervalos(prev, pasta=tmp_path / "nada")["intervalo_calibrado"].any()


def _heteroscedasticas(n_semanas=20, seed=1):
    """Metade das horas são difíceis (erro 4× maior) e o quantil cru já é 4× mais largo nelas."""
    rng = np.random.default_rng(seed)
    df = _previsoes(n_semanas=n_semanas, seed=seed)
    dificil = rng.random(len(df)) < 0.5
    escala = np.where(dificil, 4.0, 1.0)
    df["y"] = 5000 + rng.normal(0, 100, len(df)) * escala
    df["lightgbm_p10"] = df["lightgbm"] - 50 * escala
    df["lightgbm_p90"] = df["lightgbm"] + 50 * escala
    df["dificil"] = dificil
    return df


def test_escalada_acompanha_a_dificuldade_da_hora():
    df = intervalos.calibrar_backtest(_heteroscedasticas(), "escalada")
    df = intervalos.calibrar_backtest(df, "aditiva")
    df = df.dropna(subset=["lightgbm_p10c", "lightgbm_p10e"])

    def cobertura(g, b, a):
        return ((g["y"] >= g[b]) & (g["y"] <= g[a])).mean()

    for dificil in (True, False):
        g = df[df["dificil"] == dificil]
        assert abs(cobertura(g, "lightgbm_p10e", "lightgbm_p90e") - 0.8) < 0.05
    # a aditiva acerta na média mas falha nos dois grupos
    assert cobertura(df[df["dificil"]], "lightgbm_p10c", "lightgbm_p90c") < 0.7
    assert cobertura(df[~df["dificil"]], "lightgbm_p10c", "lightgbm_p90c") > 0.9


def test_tabela_guarda_o_metodo_e_tabelas_antigas_sao_aditivas():
    bt = _previsoes()
    escalada = intervalos.ajustes(bt, "escalada")
    assert (escalada["metodo"] == "escalada").all()
    bloco = pd.DataFrame(
        {"alvo": "consumo", "lead": 1, "hora": [0], "previsao": 5000.0, "p10": 4900.0, "p90": 5100.0}
    )
    antiga = pd.DataFrame(
        {"alvo": ["consumo"], "lead": [1], "hora": [0], "c_baixo": [10.0], "c_alto": [20.0]}
    )
    b, a = intervalos.aplicar(bloco, antiga, "previsao", "p10", "p90")
    assert (b[0], a[0]) == (4890.0, 5120.0)
    b, a = intervalos.aplicar(bloco, antiga.assign(metodo="escalada"), "previsao", "p10", "p90")
    assert (b[0], a[0]) == (4900.0 - 10 * 200, 5100.0 + 20 * 200)


def test_cobertura_por_segmento_compara_variantes_nas_mesmas_linhas():
    df = intervalos.calibrar_backtest(intervalos.calibrar_backtest(_previsoes()), "escalada")
    juntas = df.assign(estacao="inverno", tipo_dia=np.where(df["dia"].dt.day_of_week >= 5, "fds", "útil"))
    t = intervalos.por_segmento(
        juntas, {"aditiva": intervalos.COLUNAS["aditiva"], "escalada": intervalos.COLUNAS["escalada"]}
    )
    assert set(t["dimensao"]) == {"mes", "estacao", "tipo_dia"}
    assert set(t["variante"]) == {"aditiva", "escalada"}
    assert t.groupby(["dimensao", "segmento"])["n"].nunique().eq(1).all()
