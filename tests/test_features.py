import json

import numpy as np
import pandas as pd
import pytest

from eletricidade import calendario, config, features, meteo
from tests.conftest import payload_meteo


def test_grade_local_mudancas_de_hora():
    idx = pd.date_range("2025-10-25 00:00", "2025-10-27 23:00", freq="1h", tz="UTC")
    tabela = pd.DataFrame({"consumo": np.arange(idx.size, dtype=float)}, index=idx)
    grade = features.para_grade_local(tabela)
    assert grade.index.get_level_values("hora").max() == 23
    # 26/10: 01:00 local repete-se -> média das duas horas UTC 00:00 e 01:00
    v = grade.loc[(pd.Timestamp("2025-10-26").date(), 1), "consumo"]
    assert v == pytest.approx(
        (tabela.loc["2025-10-26 00:00"].iloc[0] + tabela.loc["2025-10-26 01:00"].iloc[0]) / 2
    )

    idx = pd.date_range("2025-03-29", "2025-03-31 23:00", freq="1h", tz="UTC")
    grade = features.para_grade_local(pd.DataFrame({"consumo": 1.0}, index=idx))
    assert np.isnan(grade.loc[(pd.Timestamp("2025-03-30").date(), 1), "consumo"])  # 01:00 não existe


def _exemplos(horario):
    grade = features.para_grade_local(horario)
    return grade, features.construir_exemplos(grade, None, "consumo")


def test_features_sem_fuga_de_informacao(horario_sintetico):
    grade, ex = _exemplos(horario_sintetico)
    origem = ex["origem"].iloc[len(ex) // 2]
    # Alterar tudo a partir da origem não pode mudar as features dessa origem.
    alterado = horario_sintetico.copy()
    alterado.loc[alterado.index.tz_convert("Europe/Lisbon").normalize().tz_localize(None) >= origem] *= 10
    _, ex2 = _exemplos(alterado)
    cols = [c for c in features.colunas_features(ex) if c != "y"]
    a = ex[ex["origem"] == origem][cols].reset_index(drop=True)
    b = ex2[ex2["origem"] == origem][cols].reset_index(drop=True)
    pd.testing.assert_frame_equal(a, b)


def test_definicao_das_referencias(horario_sintetico):
    grade, ex = _exemplos(horario_sintetico)
    m = grade["consumo"].unstack("hora")
    m.index = pd.DatetimeIndex(m.index)
    linha = ex[(ex["lead"] == 2)].iloc[100]
    dia, hora = linha["dia"], linha["hora"]
    assert linha["persistencia"] == pytest.approx(m.loc[dia - pd.Timedelta(days=2), hora])
    assert linha["naive_sazonal"] == pytest.approx(m.loc[dia - pd.Timedelta(days=7), hora])
    janela = [m.loc[dia - pd.Timedelta(days=k), hora] for k in range(2, 9)]
    assert linha["media_semana"] == pytest.approx(np.mean(janela))
    assert linha["origem"] == dia - pd.Timedelta(days=1)


def test_extensao_para_o_futuro(horario_sintetico):
    grade = features.para_grade_local(horario_sintetico)
    ultimo = pd.Timestamp(max(grade.index.get_level_values("dia")))
    # o último dia local sintético está incompleto; em produção D-1 está fechado
    grade = grade[grade.index.get_level_values("dia") < ultimo.date()]
    ultimo -= pd.Timedelta(days=1)
    ex = features.construir_exemplos(grade, None, "consumo", ate=ultimo + pd.Timedelta(days=2))
    hoje = ex[ex["origem"] == ultimo + pd.Timedelta(days=1)]  # emissão à meia-noite seguinte
    assert len(hoje) == 48 and sorted(hoje["lead"].unique()) == [1, 2]
    assert hoje["y"].isna().all()
    cols = ["persistencia", "naive_sazonal", "media_semana", "max_30d"]
    assert hoje[cols].notna().all().all()


def test_meteo_interpretar_e_juntar(horario_sintetico, monkeypatch):
    monkeypatch.setattr(config, "REGRA_METEO", "conservadora")
    longo = meteo.interpretar(payload_meteo("2024-01-01", "2024-03-01"))
    grupos = meteo.agregar_por_grupo(longo)
    assert {"vento__wind_speed_100m", "sol__shortwave_radiation"} <= set(grupos.columns)
    grade = features.para_grade_local(horario_sintetico)
    ex = features.construir_exemplos(grade, grupos, "eolica")
    jan = ex[ex["dia"] < "2024-02-28"]
    # lead 1 usa previous_day2, lead 2 usa previous_day3 (valores sintéticos = índice do ponto + N)
    idx_vento = [k for k, p in enumerate(config.PONTOS) if config.VENTO in p.grupos]
    media = np.mean(idx_vento)
    assert jan.loc[jan["lead"] == 1, "vento__wind_speed_100m"].dropna().unique() == pytest.approx([media + 2])
    assert jan.loc[jan["lead"] == 2, "vento__wind_speed_100m"].dropna().unique() == pytest.approx([media + 3])
    # séries por ponto e proxy de potência (média de min(v, 13)^3, não o cubo da média)
    k = idx_vento[0]
    assert jan.loc[jan["lead"] == 1, f"ponto_{config.PONTOS[k].nome}__wind_speed_100m"].dropna().unique() == (
        pytest.approx([k + 2])
    )
    proxy = np.mean([min(i + 2, config.V_NOMINAL_EOLICA) ** 3 for i in idx_vento])
    assert jan.loc[jan["lead"] == 1, "vento__potencia_proxy"].dropna().unique() == pytest.approx([proxy])
    assert set(meteo.colunas_por_ponto("eolica")) <= set(ex.columns)


def test_um_ponto_pode_estar_em_varios_grupos(monkeypatch):
    monkeypatch.setattr(config, "REGRA_METEO", "conservadora")
    longo = meteo.interpretar(payload_meteo("2024-01-01", "2024-01-02"))
    grupos = meteo.agregar_por_grupo(longo)
    idx_sol = [k for k, p in enumerate(config.PONTOS) if config.SOL in p.grupos]
    assert any(config.POP in config.PONTOS[k].grupos for k in idx_sol)  # Lisboa e Porto
    valor = grupos.xs(1, level="lead_dias")["sol__cloud_cover"].iloc[0]
    assert valor == pytest.approx(np.mean(idx_sol) + 2)


def test_assinatura_muda_com_os_pontos(monkeypatch):
    antes = meteo.assinatura()
    monkeypatch.setattr(config, "PONTOS", config.PONTOS[:-1])
    assert meteo.assinatura() != antes


def test_calendario_feriados_e_pontes():
    dias = pd.Series(pd.to_datetime(["2026-04-25", "2026-06-05", "2026-12-07", "2026-11-04"]))
    cal = calendario.features_calendario(dias, pd.Series([0, 0, 0, 0]))
    assert cal["feriado"].tolist() == [1, 0, 0, 0]
    # 05/06/2026 é sexta depois do Corpo de Deus (quinta); 07/12 é segunda antes de 08/12
    assert cal["ponte"].tolist() == [0, 1, 1, 0]


def test_meteo_continua_quando_um_mes_falha(tmp_path, monkeypatch):
    """Um mês que falha não deita fora os outros: ficam gravados e a falha é reportada no fim."""
    from datetime import date

    def descarregar(a, b):
        if a.month == 2:
            raise meteo.ErroMeteo("timeout")
        return payload_meteo(str(a), str(b))

    monkeypatch.setattr(meteo, "descarregar", descarregar)
    monkeypatch.setattr(meteo.time, "sleep", lambda s: None)
    with pytest.raises(meteo.ErroMeteo, match="1 meses falharam"):
        meteo.atualizar(date(2024, 1, 1), date(2024, 3, 31), raiz=tmp_path)
    assert sorted(f.stem for f in tmp_path.glob("*.json")) == ["2024-01", "2024-03"]


def _meteo_temperatura(dias: int = 20, f=None) -> pd.DataFrame:
    """Temperatura sintética constante por dia local e lead: f(dia, lead)."""
    f = f or (lambda d, lead: 10.0 + d + 100 * (lead - 1))
    ts = pd.date_range("2025-01-01", periods=dias * 24, freq="1h", tz="Europe/Lisbon").tz_convert("UTC")
    dia_local = (
        ts.tz_convert("Europe/Lisbon").normalize().tz_localize(None) - pd.Timestamp("2025-01-01")
    ).days
    partes = []
    for lead in (1, 2):
        idx = pd.MultiIndex.from_arrays([ts, [lead] * len(ts)], names=["ts_utc", "lead_dias"])
        partes.append(pd.DataFrame({"populacao__temperature_2m": [f(d, lead) for d in dia_local]}, index=idx))
    return pd.concat(partes).sort_index()


def test_features_termicas_valores_e_inercia():
    meteo_t = _meteo_temperatura()
    t2 = features.features_termicas(meteo_t, lead=2)
    dia = pd.Timestamp("2025-01-10")  # d = 9
    linha = t2.loc[(dia, 13)]
    assert linha["temp_media_dia"] == pytest.approx(10 + 9 + 100)  # corrida do lead 2
    # inércia: dias 6, 7 e 8 da corrida de lead 1
    assert linha["temp_media_3d_antes"] == pytest.approx(10 + 7)
    esperado = np.mean([max(0.0, 16 - (10 + k)) for k in (6, 7, 8)])
    assert linha["graus_aquecimento_3d_antes"] == pytest.approx(esperado)
    assert (t2.loc[dia]["temp_min_dia"] == 10 + 9 + 100).all()


def test_features_termicas_sem_fuga_do_dia_alvo():
    """Mudar a corrida de lead 1 a partir do dia alvo não muda a inércia desse dia."""
    base = features.features_termicas(_meteo_temperatura(), lead=1)
    alterada = features.features_termicas(
        _meteo_temperatura(f=lambda d, lead: 999.0 if d >= 9 else 10.0 + d + 100 * (lead - 1)), lead=1
    )
    dia = pd.Timestamp("2025-01-10")
    cols = ["temp_media_3d_antes", "graus_aquecimento_3d_antes"]
    pd.testing.assert_frame_equal(base.loc[dia, cols], alterada.loc[dia, cols])
    assert (alterada.loc[dia, "temp_media_dia"] == 999.0).all()  # o próprio dia usa a sua previsão


def test_consumo_recebe_features_termicas(horario_sintetico):
    grupos = meteo.agregar_por_grupo(meteo.interpretar(payload_meteo("2024-01-01", "2024-03-01")))
    grade = features.para_grade_local(horario_sintetico)
    ex = features.construir_exemplos(grade, grupos, "consumo")
    fev = ex[(ex["dia"] >= "2024-02-05") & (ex["dia"] < "2024-02-28")]
    assert fev["temp_media_dia"].notna().all() and fev["temp_media_3d_antes"].notna().all()
    assert "temp_media_dia" not in features.construir_exemplos(grade, grupos, "eolica")


def test_regra_fresca_so_usa_corridas_ja_publicadas_na_emissao():
    """Para cada hora válida t e horizonte, a corrida (≈ t − 24N h) + atraso ≤ meia-noite de emissão."""
    ts = pd.date_range("2026-03-27", "2026-04-02", freq="1h", tz="UTC")  # inclui mudança de hora
    local = ts.tz_convert(config.FUSO)
    for lead in (1, 2):
        n = meteo.offset_para(ts, lead, "fresca").to_numpy()
        # emissão: meia-noite local do dia de t menos (lead − 1) dias
        dia_emissao = (local.normalize().tz_localize(None) - pd.Timedelta(days=lead - 1)).normalize()
        t0 = dia_emissao.tz_localize(config.FUSO).tz_convert("UTC")
        inicio_corrida = ts - pd.to_timedelta(24 * n, unit="h")
        assert (inicio_corrida + pd.Timedelta(hours=config.ATRASO_PUBLICACAO_METEO_H) <= t0).all()
        # e é a mais fresca possível: N − 1 já violaria a regra (ou não existe). Se houver uma
        # mudança de hora entre a emissão e t, a regra pode ficar 1 h mais conservadora (lado seguro).
        mais_fresca = ts - pd.to_timedelta(24 * (n - 1), unit="h")
        atraso = pd.Timedelta(hours=config.ATRASO_PUBLICACAO_METEO_H)
        horas_relogio = (local.tz_localize(None) - dia_emissao).total_seconds() / 3600
        horas_reais = (ts - t0).total_seconds() / 3600
        mudanca_hora = horas_relogio != horas_reais
        violaria = (mais_fresca + atraso > t0) | (
            mudanca_hora & (mais_fresca + atraso + pd.Timedelta(hours=1) > t0)
        )
        assert (violaria | (n - 1 < 1)).all()
        assert set(np.unique(n)) == {lead, lead + 1}


def test_regra_fresca_por_hora(monkeypatch):
    monkeypatch.setattr(config, "REGRA_METEO", "fresca")
    longo = meteo.interpretar(payload_meteo("2024-01-10", "2024-01-11"))  # inverno: hora local = UTC
    k = 0  # primeiro ponto: valor sintético = índice do ponto + N
    d = longo[(longo["ponto"] == config.PONTOS[k].nome) & (longo["variavel"] == "temperature_2m")]
    hora = d["ts_utc"].dt.hour
    limite = 24 - config.ATRASO_PUBLICACAO_METEO_H
    lead1 = d[d["lead_dias"] == 1]
    assert (lead1.loc[hora[lead1.index] <= limite, "valor"] == k + 1).all()
    assert (lead1.loc[hora[lead1.index] > limite, "valor"] == k + 2).all()
    lead2 = d[d["lead_dias"] == 2]
    assert set(lead2["valor"]) == {k + 2, k + 3}


def _payload_extra(grupo: str, inicio: str, fim: str) -> list[dict]:
    from eletricidade import meteo_modelos

    horas = pd.date_range(inicio, pd.Timestamp(fim) + pd.Timedelta(hours=23), freq="1h")
    var = config.VARIAVEL_EXTRA_POR_GRUPO[grupo]
    locais = []
    for _ in meteo_modelos.pontos_do_grupo(grupo):
        h = {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in horas]}
        for j, m in enumerate(config.MODELOS_METEO_EXTRA):
            for n in meteo.OFFSETS_PEDIDOS:
                h[f"{var}_previous_day{n}_{m}"] = [10.0 * (j + 1) + n] * len(horas)
        locais.append({"hourly": h})
    return locais


def test_modelos_extra_colunas_e_dispersao(horario_sintetico, monkeypatch, tmp_path):
    from eletricidade import meteo_modelos

    monkeypatch.setattr(config, "REGRA_METEO", "conservadora")
    for grupo in config.VARIAVEL_EXTRA_POR_GRUPO:
        d = tmp_path / grupo
        d.mkdir()
        (d / "2024-01.json").write_text(json.dumps(_payload_extra(grupo, "2024-01-01", "2024-03-01")))
    extra = meteo_modelos.construir_horario(tmp_path)
    base = meteo.interpretar(payload_meteo("2024-01-01", "2024-03-01"))
    largo = meteo_modelos.com_dispersao(meteo.agregar_por_grupo(pd.concat([base, extra], ignore_index=True)))
    cols = meteo_modelos.colunas_para("eolica")
    assert set(cols) <= set(largo.columns)
    # lead 1 (conservadora) usa previous_day2: modelo j vale 10(j+1)+2
    l1 = largo.xs(1, level="lead_dias")
    m0 = config.MODELOS_METEO_EXTRA[0]
    assert l1[f"vento__wind_speed_100m__{m0}"].iloc[0] == pytest.approx(12)
    assert (l1["vento__wind_speed_100m__dispersao"] > 0).all()
    grade = features.para_grade_local(horario_sintetico)
    ex = features.construir_exemplos(grade, largo, "eolica")
    assert set(cols) <= set(ex.columns)
    # não entram no drift (são muitas e já resumidas pelas médias de grupo)
    from eletricidade import monitor

    assert not [c for c in monitor.colunas_drift(ex) if c.count("__") > 1]


def test_calendario_alargado_do_consumo():
    dias = pd.Series(
        pd.to_datetime(["2026-12-24", "2026-12-28", "2026-06-13", "2026-02-17", "2026-04-22", "2026-04-25"])
    )
    cal = calendario.features_calendario_consumo(dias)
    assert cal["periodo_natal"].tolist() == [1, 1, 0, 0, 0, 0]
    assert cal["vespera_natal_ano_novo"].tolist() == [1, 0, 0, 0, 0, 0]
    assert cal["feriado_municipal_grande"].tolist() == [0, 0, 1, 0, 0, 0]
    assert cal["carnaval"].tolist() == [0, 0, 0, 1, 0, 0]  # Páscoa 2026 = 5/4
    # 22/4/2026 está a 3 dias do 25 de Abril; o próprio 25 de Abril dá 0
    assert cal.loc[4, "dias_ate_feriado"] == 3 and cal.loc[5, "dias_ate_feriado"] == 0
    assert cal["dias_ate_feriado"].between(0, 7).all() and cal["dias_desde_feriado"].between(0, 7).all()
    assert calendario._pascoa(2025) == pd.Timestamp("2025-04-20")


def test_calendario_alargado_so_no_consumo(horario_sintetico):
    grade = features.para_grade_local(horario_sintetico)
    assert "dias_ate_feriado" in features.construir_exemplos(grade, None, "consumo")
    assert "dias_ate_feriado" not in features.construir_exemplos(grade, None, "eolica")


def test_tipo_de_dia_dos_lags_do_consumo():
    from eletricidade import calendario

    dias = pd.Series(pd.to_datetime(["2025-12-15", "2025-12-09", "2026-01-02", "2026-01-07", "2025-12-25"]))
    origens = dias.copy()
    t = calendario.features_lags_consumo(dias, origens)
    # 15/12: D-7 = 8/12 (feriado); último dia = 14/12 (domingo)
    assert t.loc[0, "tipo_lag7"] == calendario.FERIADO_OU_PONTE
    assert t.loc[0, "tipo_ultimo_dia"] == calendario.FIM_DE_SEMANA
    # 9/12: último dia = 8/12 (feriado); D-7 = 2/12 (útil)
    assert (
        t.loc[1, "tipo_ultimo_dia"] == calendario.FERIADO_OU_PONTE
        and t.loc[1, "tipo_lag7"] == calendario.UTIL
    )
    # 2/1: D-7 = 26/12 (Natal); último dia = 1/1 (Natal ganha ao feriado)
    assert t.loc[2, "tipo_lag7"] == calendario.NATAL and t.loc[2, "tipo_ultimo_dia"] == calendario.NATAL
    # 7/1/2026: semana anterior 31/12..6/1 tem 31/12 e 1/1 (Natal) e 2/1 (ponte)
    assert t.loc[3, "baixos_semana_anterior"] == 3
    assert t.loc[4, "tipo_lag7"] == calendario.UTIL  # 18/12 (quinta)


def test_features_dos_lags_so_com_a_opcao(monkeypatch, horario_sintetico):
    from eletricidade import config

    grade = features.para_grade_local(horario_sintetico)
    monkeypatch.setattr(config, "LAGS_CALENDARIO", False)
    sem = features.construir_exemplos(grade, None, "consumo")
    assert "tipo_lag7" not in sem
    monkeypatch.setattr(config, "LAGS_CALENDARIO", True)
    com = features.construir_exemplos(grade, None, "consumo")
    assert {"tipo_lag7", "tipo_ultimo_dia", "baixos_semana_anterior"} <= set(com.columns)
    assert com[["tipo_lag7", "tipo_ultimo_dia", "baixos_semana_anterior"]].notna().all().all()
    assert "tipo_lag7" not in features.construir_exemplos(grade, None, "eolica")
    # lead 2: o último dia conhecido é dia - 2
    l2 = com[com["lead"] == 2].iloc[0]
    from eletricidade import calendario

    esperado = calendario.tipo_dia_codigo(pd.Series([l2["dia"] - pd.Timedelta(days=2)]))[0]
    assert l2["tipo_ultimo_dia"] == esperado


def test_dias_para_natal():
    from eletricidade import calendario

    dias = pd.Series(
        pd.to_datetime(
            [
                "2025-12-24",
                "2025-12-25",
                "2025-12-31",
                "2026-01-01",
                "2026-01-04",
                "2025-12-15",
                "2026-01-05",
                "2025-12-14",
                "2025-07-01",
            ]
        )
    )
    assert calendario.dias_para_natal(dias).tolist() == [-1, 0, 6, 7, 10, -10, 99, 99, 99]


def test_natal_so_com_a_opcao_e_so_no_consumo(monkeypatch, horario_sintetico):
    from eletricidade import config, modelos

    grade = features.para_grade_local(horario_sintetico)
    monkeypatch.setattr(config, "NATAL", "0")
    sem = features.construir_exemplos(grade, None, "consumo")
    assert "dias_para_natal" not in sem
    assert modelos.pesos_treino("consumo", sem) is None
    monkeypatch.setattr(config, "NATAL", "dias")
    com = features.construir_exemplos(grade, None, "consumo")
    assert "dias_para_natal" in com and "dias_para_natal" not in features.construir_exemplos(
        grade, None, "eolica"
    )
    assert modelos.pesos_treino("consumo", com) is None
    monkeypatch.setattr(config, "NATAL", "peso")
    t = pd.DataFrame({"dias_para_natal": [-2, -1, 0, 1, 2, 99]})
    assert modelos.pesos_treino("consumo", t).tolist() == [
        1,
        config.PESO_NATAL,
        config.PESO_NATAL,
        config.PESO_NATAL,
        1,
        1,
    ]
    assert modelos.pesos_treino("eolica", t) is None


def test_peso_na_janela_do_natal(monkeypatch):
    from eletricidade import config, modelos

    t = pd.DataFrame({"dias_para_natal": [-10, -4, -3, 0, 8, 9, 10, 99]})
    peso = config.PESO_NATAL
    monkeypatch.setattr(config, "NATAL", "janela")
    assert modelos.pesos_treino("consumo", t).tolist() == [1, 1, peso, peso, peso, 1, 1, 1]
    monkeypatch.setattr(config, "NATAL", "larga")
    assert modelos.pesos_treino("consumo", t).tolist() == [peso] * 7 + [1]
