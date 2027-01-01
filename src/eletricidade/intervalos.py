"""Calibração conformal dos intervalos de previsão (CQR assimétrico).

Os quantis do LightGBM, sozinhos, ficaram estreitos de mais no backtest real
(cobertura de 63–70 % para 80 % nominal; no solar ~53 %, com o P90 baixo de mais
porque a potência instalada cresce). A correção desloca cada limite pelo quantil
90 % dos erros fora da amostra das semanas anteriores:

    c_baixo = Q_0.9(P10 - y)      novo P10 = P10 - c_baixo
    c_alto  = Q_0.9(y - P90)      novo P90 = P90 + c_alto

por alvo, horizonte e hora do dia (o erro do solar ao meio-dia não é o da noite),
com as últimas JANELA_SEMANAS semanas: a calibração acompanha mudanças lentas.
No backtest, cada semana é calibrada só com semanas anteriores; em produção,
com as semanas mais recentes do último backtest.

Dias especiais do consumo (passo 14, ``ELETRICIDADE_CALIBRACAO_ESPECIAIS=1``):
feriados, pontes e a janela do Natal (15/12 a 4/1) erram mais do que os dias
normais, mas são poucos para terem um deslocamento por hora. Ficam num grupo
próprio (linhas da tabela com hora = ESPECIAL), com todas as horas juntas e
todas as semanas anteriores (numa janela de 12 semanas quase não há feriados).
Os deslocamentos por hora passam a vir só dos dias normais.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import calendario, config
from .modelos import QUANTIS

JANELA_SEMANAS = 12
MIN_SEMANAS = 4
NIVEL = 1 - QUANTIS[0]  # 0,9: cada lado deixa 10 % de fora
ESPECIAL = -1  # "hora" das linhas da tabela com o deslocamento dos dias especiais
MIN_LINHAS_ESPECIAIS = 200  # por alvo e lead; com menos, os dias especiais usam a hora


def e_especial(dias: pd.Series) -> np.ndarray:
    """Feriado nacional, ponte ou janela do Natal (15/12 a 4/1). Só datas."""
    dias = pd.to_datetime(pd.Series(dias)).reset_index(drop=True)
    codigo = calendario.tipo_dia_codigo(dias)
    natal = calendario.dias_para_natal(dias) != calendario.FORA_DO_NATAL
    return np.isin(codigo, [calendario.FERIADO_OU_PONTE, calendario.NATAL]) | natal


def _grupo_especial(bloco: pd.DataFrame) -> np.ndarray:
    """Linhas calibradas à parte: só no consumo e só com a opção ligada."""
    if not config.CALIBRACAO_ESPECIAIS or "dia" not in bloco:
        return np.zeros(len(bloco), dtype=bool)
    esp = bloco["_especial"].to_numpy() if "_especial" in bloco else e_especial(bloco["dia"])
    return esp & (bloco["alvo"] == "consumo").to_numpy()


def _quantis(d: pd.DataFrame, chaves: list[str]) -> pd.DataFrame:
    d = d.assign(e_baixo=d["lightgbm_p10"] - d["y"], e_alto=d["y"] - d["lightgbm_p90"])
    return (
        d.groupby(chaves)
        .agg(
            c_baixo=("e_baixo", lambda e: np.quantile(e, NIVEL)),
            c_alto=("e_alto", lambda e: np.quantile(e, NIVEL)),
            n=("e_baixo", "size"),
        )
        .reset_index()
    )


def ajustes(previsoes: pd.DataFrame, historico: pd.DataFrame | None = None) -> pd.DataFrame:
    """Deslocamentos por (alvo, lead, hora) a partir de previsões fora da amostra com y.

    Com a calibração dos dias especiais ligada, as horas vêm só dos dias normais de
    ``previsoes`` e o grupo ESPECIAL vem dos dias especiais de ``historico`` (todas as
    semanas anteriores; por omissão, as mesmas linhas).
    """
    d = previsoes.dropna(subset=["y", "lightgbm_p10", "lightgbm_p90"])
    if not config.CALIBRACAO_ESPECIAIS:
        return _quantis(d, ["alvo", "lead", "hora"]).drop(columns="n")
    horas = _quantis(d[~_grupo_especial(d)], ["alvo", "lead", "hora"])
    h = (historico if historico is not None else previsoes).dropna(
        subset=["y", "lightgbm_p10", "lightgbm_p90"]
    )
    esp = _quantis(h[_grupo_especial(h)], ["alvo", "lead"])
    esp = esp[esp["n"] >= MIN_LINHAS_ESPECIAIS].assign(hora=ESPECIAL)
    return pd.concat([horas, esp[horas.columns]], ignore_index=True).drop(columns="n")


def aplicar(
    bloco: pd.DataFrame, tabela: pd.DataFrame, centro: str, baixo: str, alto: str
) -> tuple[np.ndarray, np.ndarray]:
    """Limites calibrados para as linhas de ``bloco`` (colunas alvo, lead, hora)."""
    m = bloco[["alvo", "lead", "hora"]].merge(tabela, on=["alvo", "lead", "hora"], how="left")
    esp = _grupo_especial(bloco)
    if esp.any() and (tabela["hora"] == ESPECIAL).any():
        chave = bloco[["alvo", "lead"]].assign(hora=ESPECIAL)
        me = chave.merge(tabela, on=["alvo", "lead", "hora"], how="left")
        usar = esp & me["c_baixo"].notna().to_numpy()
        m.loc[usar, ["c_baixo", "c_alto"]] = me.loc[usar, ["c_baixo", "c_alto"]].to_numpy()
    novo_b = bloco[baixo].to_numpy() - m["c_baixo"].to_numpy()
    novo_a = bloco[alto].to_numpy() + m["c_alto"].to_numpy()
    c = bloco[centro].to_numpy()
    novo_b, novo_a = np.minimum(novo_b, c), np.maximum(novo_a, c)
    producao = bloco["alvo"].isin(["eolica", "solar"]).to_numpy()
    novo_b = np.where(producao, np.clip(novo_b, 0, None), novo_b)
    # sem tabela para a combinação: mantém o intervalo original
    sem = m["c_baixo"].isna().to_numpy()
    return np.where(sem, bloco[baixo], novo_b), np.where(sem, bloco[alto], novo_a)


def calibrar_backtest(previsoes: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta lightgbm_p10c/p90c: cada semana calibrada só com as anteriores."""
    saida = previsoes.copy()
    if config.CALIBRACAO_ESPECIAIS:
        saida["_especial"] = e_especial(saida["dia"])  # calculado uma vez, não em cada semana
    saida["lightgbm_p10c"] = np.nan
    saida["lightgbm_p90c"] = np.nan
    semanas = np.sort(saida["semana"].unique())
    for i, s in enumerate(semanas):
        if i < MIN_SEMANAS:
            continue
        passado = saida[saida["semana"].isin(semanas[max(0, i - JANELA_SEMANAS) : i])]
        historico = saida[saida["semana"].isin(semanas[:i])]
        aqui = saida["semana"] == s
        tabela = ajustes(passado, historico)
        b, a = aplicar(saida[aqui], tabela, "lightgbm", "lightgbm_p10", "lightgbm_p90")
        saida.loc[aqui, "lightgbm_p10c"] = b
        saida.loc[aqui, "lightgbm_p90c"] = a
    return saida.drop(columns="_especial", errors="ignore")


def ajustes_producao(previsoes: pd.DataFrame) -> pd.DataFrame:
    """Tabela para produção: as últimas JANELA_SEMANAS semanas do backtest (horas) e o
    backtest inteiro (dias especiais)."""
    semanas = np.sort(previsoes["semana"].unique())[-JANELA_SEMANAS:]
    return ajustes(previsoes[previsoes["semana"].isin(semanas)], previsoes)


def cobertura_por_tipo_dia(previsoes: pd.DataFrame) -> pd.DataFrame:
    """Cobertura e largura do intervalo calibrado em dias normais e especiais.

    A divisão usa sempre ``e_especial`` (também com a opção desligada), para as
    variantes se compararem nas mesmas linhas. Inclui o Natal de cada ano à parte.
    """
    d = previsoes.dropna(subset=["y", "lightgbm_p10c", "lightgbm_p90c"]).copy()
    d["tipo"] = np.where(e_especial(d["dia"]), "especial", "normal")
    dias = pd.to_datetime(d["dia"])
    natal = calendario.dias_para_natal(dias) != calendario.FORA_DO_NATAL
    ano_natal = np.where(dias.dt.month.to_numpy() == 1, dias.dt.year.to_numpy() - 1, dias.dt.year.to_numpy())
    d["dentro"] = (d["y"] >= d["lightgbm_p10c"]) & (d["y"] <= d["lightgbm_p90c"])
    d["largura"] = d["lightgbm_p90c"] - d["lightgbm_p10c"]
    natais = d[natal].assign(tipo=[f"natal {a}" for a in ano_natal[natal]])
    t = pd.concat([d, natais]).groupby(["alvo", "lead", "tipo"])
    return t.agg(
        n=("dentro", "size"), cobertura=("dentro", "mean"), largura=("largura", "mean")
    ).reset_index()
