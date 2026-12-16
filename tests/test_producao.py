"""Ciclo de produção completo sobre dados SINTÉTICOS (treino, promoção, previsão, monitor, painel)."""

import json
from datetime import UTC, datetime

import numpy as np
import pandas as pd
import pytest

from eletricidade import config, features, monitor, painel, producao, registo


@pytest.fixture
def estado(tmp_path, monkeypatch):
    for nome, valor in {
        "ESTADO": tmp_path / "estado",
        "REGISTO": tmp_path / "estado" / "registo",
        "DIR_PREVISOES": tmp_path / "estado" / "previsoes",
        "DIR_MONITOR": tmp_path / "estado" / "monitor",
        "SITE": tmp_path / "site",
    }.items():
        monkeypatch.setattr(config, nome, valor)
    return tmp_path


def test_ciclo_completo(estado, horario_sintetico):
    grade = features.para_grade_local(horario_sintetico)
    corte = pd.Timestamp("2025-04-01")
    passado = grade[pd.to_datetime(grade.index.get_level_values("dia")) < corte]

    # 1. treino + promoção (sem campeão anterior: basta bater o naive sazonal)
    for alvo in config.ALVOS:
        ex = features.construir_exemplos(passado, None, alvo)
        r = producao.treinar_e_promover(alvo, ex, semanas_gate=2)
        assert r["MAE_backtest"] > 0
    campeoes = registo.campeoes()
    assert set(campeoes) <= set(config.ALVOS) and "consumo" in campeoes
    _, meta = registo.carregar("consumo")
    assert meta["seed"] == config.SEED and meta["treino"]["dia_fim"] < "2025-04-01"
    assert meta["perfil_features"]  # perfil para o drift

    # alvos sem campeão (se o sintético não bater o naive) recebem um para o resto do teste
    for alvo in config.ALVOS:
        if alvo not in campeoes:
            versao = sorted(p.name for p in (config.REGISTO / alvo).iterdir())[-1]
            registo.promover(alvo, versao, "teste")

    # 2. previsões diárias, sem ver o futuro
    for k in range(10):
        origem = corte + pd.Timedelta(days=k)
        prev = producao.prever(origem, grade)
        assert len(prev) == 48 * len(config.ALVOS)
        assert set(prev["dia"]) == {origem, origem + pd.Timedelta(days=1)}
        assert (prev["p10"] <= prev["previsao"] + 1e-9).all() and (
            prev["previsao"] <= prev["p90"] + 1e-9
        ).all()
        producao.guardar_previsao(prev)
    # a previsão não muda se o futuro (a partir da origem) for alterado
    alterada = grade.copy()
    alterada[pd.to_datetime(alterada.index.get_level_values("dia")) >= corte] = 0.0
    a = producao.prever(corte, grade)["previsao"].to_numpy()
    b = producao.prever(corte, alterada)["previsao"].to_numpy()
    np.testing.assert_allclose(a, b)

    # 3. monitor
    previsoes = monitor.carregar_previsoes()
    realizadas = monitor.juntar_reais(previsoes, grade)
    assert len(realizadas) == len(previsoes)
    metas = {alvo: registo.carregar(alvo)[1] for alvo in config.ALVOS}
    exemplos = {alvo: features.construir_exemplos(grade, None, alvo) for alvo in config.ALVOS}
    rel = monitor.avaliar(realizadas, exemplos, metas, pd.Timestamp("2025-04-11"))
    assert set(rel["alvos"]) == set(config.ALVOS)
    assert rel["alvos"]["consumo"]["n_horas"] > 24
    hist = monitor.historico_erro(realizadas)
    monitor.guardar(rel, hist)
    assert (config.DIR_MONITOR / "relatorio.md").exists()

    # 4. painel
    dados = painel.dados_painel(grade, previsoes, hist, rel, None)
    destino = painel.escrever(dados)
    html = destino.read_text(encoding="utf-8")
    assert "/*__DADOS__*/" not in html and '"consumo"' in html
    json.dumps(dados, default=str)


def test_drift_detetado_quando_a_distribuicao_muda():
    rng = np.random.default_rng(0)
    treino = pd.DataFrame({"x": rng.normal(0, 1, 5000)})
    perfil = registo.perfil_features(treino, ["x"])["x"]
    igual = monitor.psi(perfil["proporcoes"], perfil["limites"], rng.normal(0, 1, 500))
    mudou = monitor.psi(perfil["proporcoes"], perfil["limites"], rng.normal(1.5, 1, 500))
    assert igual < 0.1 < config.LIMIAR_PSI < mudou


def test_degradacao_gera_alerta():
    dias = pd.date_range("2025-01-01", periods=7)
    linhas = pd.DataFrame(
        [(d, h, 1, "consumo", 5000.0, 5000.0 + 900, 5000.0 + 300) for d in dias for h in range(24)],
        columns=["dia", "hora", "lead", "alvo", "y", "previsao", "naive_sazonal"],
    )
    meta = {"versao": "v", "metricas": {"MAE_backtest": 400.0}, "perfil_features": {}}
    rel = monitor.avaliar(linhas, {}, {"consumo": meta}, pd.Timestamp("2025-01-08"))
    sinais = rel["alvos"]["consumo"]["sinais"]
    assert rel["alerta"] and rel["retreinar"]
    assert any("degradação" in s for s in sinais) and any("naive" in s for s in sinais)


def _realizadas(erro_modelo: float, erro_naive: float, dias: int = 7) -> pd.DataFrame:
    datas = pd.date_range("2025-01-01", periods=dias)
    return pd.DataFrame(
        [
            (d, h, 1, "consumo", 5000.0, 5000.0 + erro_modelo, 5000.0 + erro_naive)
            for d in datas
            for h in range(24)
        ],
        columns=["dia", "hora", "lead", "alvo", "y", "previsao", "naive_sazonal"],
    )


META_CONSUMO = {
    "versao": "v",
    "metricas": {"MAE_backtest": 144.0, "MAE_naive_sazonal_backtest": 286.0},
    "perfil_features": {},
}


def test_semana_dificil_para_todos_nao_e_degradacao():
    """Caso real (dez/2026, ponte e feriado): MAE 1,49× o backtest, mas o naive também piorou."""
    rel = monitor.avaliar(_realizadas(215, 377), {}, {"consumo": META_CONSUMO}, pd.Timestamp("2025-01-08"))
    info = rel["alvos"]["consumo"]
    assert info["MAE_realizado"] / 144.0 > config.LIMIAR_DEGRADACAO  # a regra antiga dava alerta
    assert not info["sinais"] and not rel["alerta"] and not rel["retreinar"]
    assert info["racio_naive"] == pytest.approx(215 / 377)


def test_semana_facil_para_o_naive_nao_e_degradacao():
    """Eólica em dez/2026: rácio face ao naive 1,48× o do backtest, mas MAE abaixo da referência."""
    meta = {"versao": "v", "metricas": {"MAE_backtest": 321.0, "MAE_naive_sazonal_backtest": 1555.0}}
    linhas = _realizadas(270, 890).assign(alvo="eolica")
    rel = monitor.avaliar(linhas, {}, {"eolica": meta}, pd.Timestamp("2025-01-08"))
    info = rel["alvos"]["eolica"]
    assert info["racio_naive"] / info["racio_naive_referencia"] > config.LIMIAR_DEGRADACAO
    assert not info["sinais"] and not rel["alerta"]


def test_perda_de_vantagem_sobre_o_naive_e_degradacao():
    rel = monitor.avaliar(_realizadas(250, 300), {}, {"consumo": META_CONSUMO}, pd.Timestamp("2025-01-08"))
    sinais = rel["alvos"]["consumo"]["sinais"]
    assert len(sinais) == 1 and "degradação" in sinais[0] and "naive" in sinais[0]
    assert rel["alerta"] and rel["retreinar"]


def test_alerta_so_pede_retreino_se_o_ultimo_treino_nao_for_recente():
    hoje = pd.Timestamp("2025-01-08")
    pior = _realizadas(400, 300)  # pior do que o naive
    metas = {"consumo": META_CONSUMO}
    ontem = datetime(2025, 1, 7, 23, 45, tzinfo=UTC)
    rel = monitor.avaliar(pior, {}, metas, hoje, {"consumo": ontem})
    assert rel["alerta"] and not rel["retreinar"]
    assert rel["alvos"]["consumo"]["dias_desde_treino"] == 1
    assert "Retreino não pedido" in monitor.markdown(rel)

    ha_tres_dias = datetime(2025, 1, 5, 3, 0, tzinfo=UTC)
    assert monitor.avaliar(pior, {}, metas, hoje, {"consumo": ha_tres_dias})["retreinar"]
    assert monitor.avaliar(pior, {}, metas, hoje, {"consumo": None})["retreinar"]


def test_retreino_com_os_mesmos_dados_mantem_o_campeao(estado, horario_sintetico, monkeypatch):
    # a versão tem resolução ao minuto; aqui os treinos seguem-se no mesmo minuto
    nomes = iter(f"2025040{k}T0300-teste" for k in range(1, 9))
    monkeypatch.setattr(registo, "nova_versao", lambda: next(nomes))
    grade = features.para_grade_local(horario_sintetico)
    passado = grade[pd.to_datetime(grade.index.get_level_values("dia")) < pd.Timestamp("2025-04-01")]
    ex = features.construir_exemplos(passado, None, "consumo")
    primeiro = producao.treinar_e_promover("consumo", ex, semanas_gate=2)
    if not primeiro["promovido"]:
        registo.promover("consumo", primeiro["versao"], "teste")
    versoes = sorted(p.name for p in (config.REGISTO / "consumo").iterdir())

    segundo = producao.treinar_e_promover("consumo", ex, semanas_gate=2)
    assert segundo["mantido"] and not segundo["promovido"]
    assert segundo["versao"] == primeiro["versao"] == registo.campeoes()["consumo"]
    assert segundo["MAE_backtest"] == pytest.approx(primeiro["MAE_backtest"])
    assert sorted(p.name for p in (config.REGISTO / "consumo").iterdir()) == versoes  # nada gravado
    ultima = json.loads((config.REGISTO / "historico.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert ultima["decisao"] == "mantido"
    assert registo.ultimo_treino("consumo") is not None

    # um dia de dados novos: há candidato outra vez
    mais = grade[pd.to_datetime(grade.index.get_level_values("dia")) < pd.Timestamp("2025-04-02")]
    terceiro = producao.treinar_e_promover(
        "consumo", features.construir_exemplos(mais, None, "consumo"), semanas_gate=2
    )
    assert not terceiro["mantido"] and terceiro["versao"] != primeiro["versao"]


def _exemplos_meteo(dias: pd.DatetimeIndex, valores: np.ndarray) -> pd.DataFrame:
    linhas = pd.DataFrame({"dia": np.repeat(dias, 24), "hora": np.tile(range(24), len(dias))})
    linhas["origem"] = linhas["dia"]
    linhas["vento__wind_speed_100m"] = valores
    linhas["mes"] = linhas["dia"].dt.month  # calendário: nunca entra no drift
    return linhas


def test_drift_sazonal_nao_dispara_so_por_mudar_a_estacao():
    """Vento com ciclo anual mas sem anomalia: o novembro recente compara-se com novembros."""
    rng = np.random.default_rng(1)
    dias = pd.date_range("2024-01-01", "2026-11-04")
    doy = np.repeat(dias.day_of_year.to_numpy(), 24)
    sazonal = 8 + 4 * np.cos(2 * np.pi * doy / 365) + rng.normal(0, 1, doy.size)
    ex = _exemplos_meteo(dias, sazonal)
    hoje = pd.Timestamp("2026-11-04")
    psi = monitor.drift_sazonal(ex, hoje)
    assert set(psi) == {"vento__wind_speed_100m"}
    assert psi["vento__wind_speed_100m"] < config.LIMIAR_PSI

    anomalo = sazonal.copy()
    anomalo[ex["dia"] > hoje - pd.Timedelta(days=14)] += 5  # duas semanas muito mais ventosas
    psi = monitor.drift_sazonal(_exemplos_meteo(dias, anomalo), hoje)
    assert psi["vento__wind_speed_100m"] > config.LIMIAR_PSI


def test_drift_e_aviso_e_nao_dispara_retreino():
    rng = np.random.default_rng(2)
    dias = pd.date_range("2024-01-01", "2026-11-04")
    valores = rng.normal(8, 1, len(dias) * 24)
    ex = _exemplos_meteo(dias, valores)
    ex.loc[ex["dia"] > pd.Timestamp("2026-10-21"), "vento__wind_speed_100m"] += 6
    vazio = pd.DataFrame(columns=["alvo", "dia", "hora", "lead", "y", *monitor.MODELOS_MONITOR])
    meta = {"versao": "v", "metricas": {"MAE_backtest": 400.0}}
    rel = monitor.avaliar(vazio, {"eolica": ex}, {"eolica": meta}, pd.Timestamp("2026-11-04"))
    info = rel["alvos"]["eolica"]
    assert info["avisos"] and not info["sinais"]
    assert not rel["alerta"] and not rel["retreinar"]


def test_primeira_emissao_e_a_que_conta(estado, horario_sintetico, monkeypatch):
    """O CLI não reemite uma previsão já guardada (salvo --forcar) e regista a hora de emissão."""
    from argparse import Namespace

    from eletricidade import cli

    grade = features.para_grade_local(horario_sintetico)
    passado = grade[pd.to_datetime(grade.index.get_level_values("dia")) < pd.Timestamp("2025-04-01")]
    for alvo in config.ALVOS:
        r = producao.treinar_e_promover(
            alvo, features.construir_exemplos(passado, None, alvo), semanas_gate=2
        )
        if not r["promovido"]:
            registo.promover(alvo, r["versao"], "teste")
    monkeypatch.setattr(producao, "carregar_grade", lambda: grade)
    monkeypatch.setattr(producao, "carregar_meteo", lambda: None)

    args = Namespace(origem="2025-04-01", forcar=False, aceitar_incompleto=False)
    assert cli.cmd_prever(args) == 0
    destino = producao.caminho_previsao(pd.Timestamp("2025-04-01"))
    primeira = pd.read_parquet(destino)
    assert primeira["emitida_em"].notna().all()
    assert cli.cmd_prever(args) == 0  # segunda vez: não reescreve
    pd.testing.assert_frame_equal(pd.read_parquet(destino), primeira)
    assert cli.cmd_prever(Namespace(origem="2025-04-01", forcar=True, aceitar_incompleto=False)) == 0
    assert pd.read_parquet(destino)["emitida_em"].iloc[0] >= primeira["emitida_em"].iloc[0]

    atrasos = monitor.atrasos_emissao(monitor.carregar_previsoes())
    assert atrasos["ultima_origem"] == "2025-04-01" and atrasos["atraso_ultima_h"] > 24 * 300


def test_previsao_emitida_com_intervalos_calibrados(estado, horario_sintetico, monkeypatch):
    """O CLI aplica a calibração do último backtest antes de guardar a previsão."""
    from argparse import Namespace

    from eletricidade import cli

    grade = features.para_grade_local(horario_sintetico)
    passado = grade[pd.to_datetime(grade.index.get_level_values("dia")) < pd.Timestamp("2025-04-01")]
    for alvo in config.ALVOS:
        r = producao.treinar_e_promover(
            alvo, features.construir_exemplos(passado, None, alvo), semanas_gate=2
        )
        if not r["promovido"]:
            registo.promover(alvo, r["versao"], "teste")
    monkeypatch.setattr(producao, "carregar_grade", lambda: grade)
    monkeypatch.setattr(producao, "carregar_meteo", lambda: None)
    tabela = pd.DataFrame(
        [(a, lead, h, 100.0, 100.0) for a in config.ALVOS for lead in (1, 2) for h in range(24)],
        columns=["alvo", "lead", "hora", "c_baixo", "c_alto"],
    )
    config.ESTADO.mkdir(parents=True, exist_ok=True)
    tabela.to_csv(config.ESTADO / producao.FICH_CALIBRACAO, index=False)

    origem = pd.Timestamp("2025-04-01")
    assert cli.cmd_prever(Namespace(origem="2025-04-01", forcar=False, aceitar_incompleto=False)) == 0
    guardada = pd.read_parquet(producao.caminho_previsao(origem))
    assert guardada["intervalo_calibrado"].all()
    crua = producao.prever(origem, grade)
    c, g = crua[crua["alvo"] == "consumo"], guardada[guardada["alvo"] == "consumo"]
    np.testing.assert_allclose(g["p10"].to_numpy(), c["p10"].to_numpy() - 100)
    np.testing.assert_allclose(g["p90"].to_numpy(), c["p90"].to_numpy() + 100)


def test_cobertura_conta_so_os_intervalos_calibrados():
    linhas = _realizadas(0, 300, dias=14)
    linhas["p10"], linhas["p90"] = 4900.0, 5100.0  # contém sempre o real
    antigas = linhas["dia"] < pd.Timestamp("2025-01-08")
    linhas.loc[antigas, ["p10", "p90"]] = 5050.0, 5100.0  # quantis crus: nunca contêm
    linhas["intervalo_calibrado"] = pd.array([pd.NA] * len(linhas), dtype="boolean")
    linhas.loc[~antigas, "intervalo_calibrado"] = True
    meta = {"versao": "v", "metricas": {"MAE_backtest": 100.0, "MAE_naive_sazonal_backtest": 300.0}}
    info = monitor.avaliar(linhas, {}, {"consumo": meta}, pd.Timestamp("2025-01-14"))["alvos"]["consumo"]
    assert info["cobertura_80_calibrada"] and info["cobertura_80"] == 100.0
    assert info["cobertura_80_horas"] == 24 * 7

    sem_coluna = linhas.drop(columns="intervalo_calibrado")
    rel = monitor.avaliar(sem_coluna, {}, {"consumo": meta}, pd.Timestamp("2025-01-14"))
    info = rel["alvos"]["consumo"]
    assert not info["cobertura_80_calibrada"] and info["cobertura_80"] < 100.0
    assert "sem calibração" in monitor.markdown(rel)


def test_previsao_adiada_se_o_dia_anterior_estiver_incompleto(estado, horario_sintetico, monkeypatch):
    from argparse import Namespace

    from eletricidade import cli

    grade = features.para_grade_local(horario_sintetico)
    passado = grade[pd.to_datetime(grade.index.get_level_values("dia")) < pd.Timestamp("2025-04-01")]
    for alvo in config.ALVOS:
        r = producao.treinar_e_promover(
            alvo, features.construir_exemplos(passado, None, alvo), semanas_gate=2
        )
        if not r["promovido"]:
            registo.promover(alvo, r["versao"], "teste")
    incompleta = grade.copy()
    dias = pd.to_datetime(incompleta.index.get_level_values("dia"))
    horas = incompleta.index.get_level_values("hora")
    incompleta.loc[(dias == pd.Timestamp("2025-03-31")) & (horas >= 20), "consumo"] = np.nan
    assert not producao.dia_completo(incompleta, pd.Timestamp("2025-03-31"))
    assert producao.dia_completo(grade, pd.Timestamp("2025-03-31"))
    monkeypatch.setattr(producao, "carregar_grade", lambda: incompleta)
    monkeypatch.setattr(producao, "carregar_meteo", lambda: None)
    destino = producao.caminho_previsao(pd.Timestamp("2025-04-01"))
    args = Namespace(origem="2025-04-01", forcar=False, aceitar_incompleto=False)

    def as_horas(hora: str) -> None:
        monkeypatch.setattr(cli, "_agora_local", lambda: pd.Timestamp(hora, tz=config.FUSO))

    as_horas("2025-04-01 03:20")
    assert cli.cmd_prever(args) == 0
    assert not destino.exists()  # adiada: não fica bloqueada uma emissão com lags em falta
    as_horas("2025-04-01 05:59")
    assert cli.cmd_prever(args) == 0 and not destino.exists()
    as_horas(f"2025-04-01 {config.HORA_LIMITE_EMISSAO:02d}:05")
    assert cli.cmd_prever(args) == 0
    assert destino.exists()  # depois da hora limite, esperar só atrasava a previsão

    destino.unlink()
    as_horas("2025-04-01 03:20")
    assert cli.cmd_prever(Namespace(origem="2025-04-01", forcar=False, aceitar_incompleto=True)) == 0
    assert destino.exists()  # à mão: emite já

    destino.unlink()
    as_horas("2025-04-02 01:00")  # origem já passada: não há nada a esperar
    assert cli.cmd_prever(args) == 0
    assert destino.exists()
