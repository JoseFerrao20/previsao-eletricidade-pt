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


def _com_feriados(n_semanas=56, seed=1):
    """Dias normais com erro pequeno; feriados e Natal com erro grande (intervalo igual)."""
    df = _previsoes(n_semanas=n_semanas, desvio=50.0, largura=20.0, seed=seed)
    df["semana"] = df["semana"] + pd.Timedelta(weeks=4)  # fev. 2025 a fev. 2026
    df["dia"] = df["dia"] + pd.Timedelta(weeks=4)
    rng = np.random.default_rng(seed)
    esp = intervalos.e_especial(df["dia"])
    df.loc[esp, "y"] = 5000 + rng.normal(0, 400, esp.sum())
    return df, esp


def test_dias_especiais():
    dias = pd.Series(pd.to_datetime(["2025-12-08", "2025-12-15", "2026-01-04", "2026-01-05", "2025-11-12"]))
    assert intervalos.e_especial(dias).tolist() == [True, True, True, False, False]


def test_calibracao_a_parte_dos_dias_especiais(monkeypatch):
    from eletricidade import config

    df, esp = _com_feriados()

    def coberturas():
        c = intervalos.calibrar_backtest(df)
        # os primeiros feriados não têm ainda MIN_LINHAS_ESPECIAIS horas especiais passadas
        ok = c["lightgbm_p10c"].notna() & (pd.to_datetime(c["dia"]) >= "2025-08-01")
        dentro = (c["y"] >= c["lightgbm_p10c"]) & (c["y"] <= c["lightgbm_p90c"])
        return dentro[ok & esp].mean(), dentro[ok & ~esp].mean()

    monkeypatch.setattr(config, "CALIBRACAO_ESPECIAIS", False)
    esp_antes, normal_antes = coberturas()
    monkeypatch.setattr(config, "CALIBRACAO_ESPECIAIS", True)
    esp_depois, normal_depois = coberturas()
    assert esp_antes < 0.4 and esp_depois > 0.7
    # os dias normais deixam de pagar a largura dos especiais: ficam perto dos 80 %
    assert abs(normal_depois - 0.8) < 0.05 and normal_depois < normal_antes


def test_producao_usa_o_grupo_especial(monkeypatch, tmp_path):
    from eletricidade import config, producao

    monkeypatch.setattr(config, "CALIBRACAO_ESPECIAIS", True)
    df, _ = _com_feriados()
    tabela = intervalos.ajustes_producao(intervalos.calibrar_backtest(df))
    assert (tabela["hora"] == intervalos.ESPECIAL).any()
    tabela.to_csv(tmp_path / producao.FICH_CALIBRACAO, index=False)
    prev = pd.DataFrame(
        {
            "alvo": "consumo",
            "lead": 1,
            "hora": 12,
            "previsao": 5000.0,
            "p10": 4980.0,
            "p90": 5020.0,
            "dia": pd.to_datetime(["2026-12-25", "2026-11-12"]),
        }
    )
    cal = producao.calibrar_intervalos(prev, pasta=tmp_path)
    largura = cal["p90"] - cal["p10"]
    assert largura.iloc[0] > 2 * largura.iloc[1]  # Natal bem mais largo do que um dia normal
    # a divisão por tipo de dia do resumo existe mesmo com a opção desligada
    monkeypatch.setattr(config, "CALIBRACAO_ESPECIAIS", False)
    t = intervalos.cobertura_por_tipo_dia(intervalos.calibrar_backtest(df))
    assert {"normal", "especial", "natal 2025"} <= set(t["tipo"])
