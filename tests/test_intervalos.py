"""Calibração conformal dos intervalos (dados sintéticos)."""

import numpy as np
import pandas as pd
import pytest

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


def _fds_mais_dificil(n_semanas=20, seed=1):
    """Fins de semana com erro 3× maior; os quantis crus não sabem disso."""
    rng = np.random.default_rng(seed)
    df = _previsoes(n_semanas=n_semanas, seed=seed)
    df["fim_de_semana"] = (df["dia"].dt.day_of_week >= 5).astype(int)
    df["feriado"] = df["ponte"] = 0
    df["dia_util"] = intervalos.dia_util(df)
    escala = np.where(df["dia_util"] == 1, 1.0, 3.0)
    df["y"] = 5000 + rng.normal(0, 100, len(df)) * escala
    return df


def _cobertura(g, b, a):
    return ((g["y"] >= g[b]) & (g["y"] <= g[a])).mean()


def test_tipo_dia_calibra_uteis_e_fins_de_semana_em_separado():
    df = intervalos.calibrar_backtest(_fds_mais_dificil())
    df = intervalos.calibrar_backtest(df, "tipo_dia").dropna(subset=["lightgbm_p10c", "lightgbm_p10t"])
    for util in (0, 1):
        g = df[df["dia_util"] == util]
        assert 0.78 < _cobertura(g, "lightgbm_p10t", "lightgbm_p90t") < 0.9
    # a aditiva acerta perto da média mas falha nos dois grupos
    assert _cobertura(df[df["dia_util"] == 0], "lightgbm_p10c", "lightgbm_p90c") < 0.65
    assert _cobertura(df[df["dia_util"] == 1], "lightgbm_p10c", "lightgbm_p90c") > 0.87


def test_dia_util_vem_do_calendario():
    ex = pd.DataFrame({"fim_de_semana": [0, 1, 0, 0], "feriado": [0, 0, 1, 0], "ponte": [0, 0, 0, 1]})
    assert intervalos.dia_util(ex).tolist() == [1, 0, 0, 0]


def test_tabela_mista_por_alvo_e_tabelas_antigas():
    bloco = pd.DataFrame(
        {
            "alvo": ["consumo", "consumo", "eolica"],
            "lead": 1,
            "hora": 0,
            "dia_util": [1, 0, 0],
            "previsao": 5000.0,
            "p10": 4900.0,
            "p90": 5100.0,
        }
    )
    antiga = pd.DataFrame(
        {"alvo": ["consumo", "eolica"], "lead": 1, "hora": 0, "c_baixo": [10.0, 5.0], "c_alto": [20.0, 5.0]}
    )
    b, a = intervalos.aplicar(bloco, antiga, "previsao", "p10", "p90")
    assert b.tolist() == [4890.0, 4890.0, 4895.0] and a.tolist() == [5120.0, 5120.0, 5105.0]
    consumo = pd.DataFrame(
        {
            "alvo": "consumo",
            "lead": 1,
            "hora": 0,
            "dia_util": [1, 0],
            "c_baixo": [10.0, 50.0],
            "c_alto": [20.0, 80.0],
            "metodo": "tipo_dia",
        }  # fmt: skip
    )
    eolica = antiga[antiga["alvo"] == "eolica"].assign(metodo="aditiva")
    b, a = intervalos.aplicar(bloco, pd.concat([consumo, eolica]), "previsao", "p10", "p90")
    assert b.tolist() == [4890.0, 4850.0, 4895.0] and a.tolist() == [5120.0, 5180.0, 5105.0]
    with pytest.raises(ValueError, match="dia_util"):
        intervalos.aplicar(bloco.drop(columns="dia_util"), consumo, "previsao", "p10", "p90")


def test_cobertura_por_segmento_compara_variantes_nas_mesmas_linhas():
    df = _fds_mais_dificil()
    for metodo in intervalos.METODOS:
        df = intervalos.calibrar_backtest(df, metodo)
    juntas = df.assign(estacao="inverno", tipo_dia=np.where(df["dia_util"] == 1, "útil", "fds"))
    t = intervalos.por_segmento(juntas, {m: intervalos.COLUNAS[m] for m in intervalos.METODOS})
    assert set(t["dimensao"]) == {"mes", "estacao", "tipo_dia"}
    assert set(t["variante"]) == set(intervalos.METODOS)
    assert t.groupby(["dimensao", "segmento"])["n"].nunique().eq(1).all()


def test_quantil_exato_corrige_a_amostra_finita():
    """Com erros permutáveis, o quantil empírico fica aquém de 90 % por lado; o exato não."""
    rng = np.random.default_rng(3)
    n, ensaios = 24, 20_000
    calib = rng.normal(size=(ensaios, n))
    novo = rng.normal(size=ensaios)
    empirico = np.mean([novo[i] <= intervalos._quantil(calib[i]) for i in range(ensaios)])
    exato = np.mean([novo[i] <= intervalos._quantil_exato(calib[i]) for i in range(ensaios)])
    assert empirico < 0.885 and exato >= 0.9 - 0.005
    assert intervalos._quantil_exato(pd.Series(range(1, 9))) == 8  # ⌈9·0,9⌉ = 9 > 8: o máximo
