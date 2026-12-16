"""Análise por segmento sobre dados SINTÉTICOS."""

import numpy as np
import pandas as pd

from eletricidade import analise, backtest, features


def test_analise_por_segmento(horario_sintetico):
    grade = features.para_grade_local(horario_sintetico)
    ex = features.construir_exemplos(grade, None, "consumo")
    # meteorologia sintética para exercitar o segmento meteorológico
    ex["populacao__temperature_2m"] = np.random.default_rng(0).uniform(0, 35, len(ex))
    prev = backtest.correr(ex, "consumo", n_semanas=4, min_dias_treino=100)
    tabela = analise.tabela_completa(prev, {"consumo": ex})

    assert set(tabela["dimensao"]) == {"estacao", "tipo_dia", "meteo", "lags"}
    # cada dimensão parte as mesmas horas (sem perder nem duplicar linhas)
    total = len(prev.dropna(subset=["y", *backtest.MODELOS]))
    for _, t in tabela.groupby("dimensao"):
        assert t["previsoes"].sum() == total
    # "melhor simples" é mesmo o mínimo das referências em cada segmento
    assert (tabela["MAE_melhor_simples"] <= tabela["MAE_naive_sazonal"] + 1e-9).all()

    md = analise.markdown(tabela)
    assert "**consumo**" in md and "Temperatura prevista" in md and "dia útil" in md


def test_tipo_dia_prioriza_feriado():
    ex = pd.DataFrame({"feriado": [1, 0, 0, 0], "ponte": [0, 1, 0, 0], "fim_de_semana": [1, 0, 1, 0]})
    assert analise.tipo_dia(ex).tolist() == ["feriado", "ponte", "fim de semana", "dia útil"]


def test_vies_mensal_e_diario_de_inverno():
    dias = pd.date_range("2025-11-28", "2026-01-03")
    linhas = pd.DataFrame({"dia": np.repeat(dias, 24), "hora": np.tile(range(24), len(dias))})
    linhas = linhas.assign(alvo="consumo", lead=1, y=5000.0, naive_sazonal=5100.0, tipo_dia="dia útil")
    linhas["lightgbm"] = np.where(linhas["dia"].dt.month == 12, 4800.0, 5000.0)  # dezembro: previsão baixa
    linhas["populacao__temperature_2m"] = 8.0
    mensal, diario = analise.vies(linhas)
    m = mensal.set_index("ano_mes")
    assert m.loc["2025-12", "vies"] == 200.0 and m.loc["2025-11", "vies"] == 0.0
    assert m.loc["2025-12", "MAE_naive_sazonal"] == 100.0
    assert set(pd.to_datetime(diario["dia"]).dt.month) == {12, 1}
    assert diario["temperatura"].eq(8.0).all() and len(diario) == 31 + 3
