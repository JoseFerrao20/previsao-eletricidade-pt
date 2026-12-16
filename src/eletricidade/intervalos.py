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

Correção de amostra finita (variantes "exata" e "tipo_dia"): o conformal só
garante a cobertura se o quantil for o de nível ⌈(n+1)·0,9⌉/n dos n erros, e
não o quantil 0,9 empírico. Com n = 84 (12 semanas × 7 dias, por hora), o
empírico deixa de fora cerca de 11 % de cada lado em vez de 10 %, o que dá
~78 % de cobertura em vez de 80 %; com menos erros, pior.

Variante "tipo_dia" (conformal Mondrian, com a correção): os deslocamentos são calculados em
separado para dias úteis e não úteis (fim de semana, feriado ou ponte, que se
conhecem na emissão). No backtest de 52 semanas, a aditiva dava 82 % de
cobertura no consumo em dias úteis e 70–76 % nos outros: um só deslocamento por
hora fica largo de mais num caso e estreito de mais no outro. Só faz sentido no
consumo; o vento e o sol não dependem do calendário.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .modelos import QUANTIS

JANELA_SEMANAS = 12
MIN_SEMANAS = 4
NIVEL = 1 - QUANTIS[0]  # 0,9: cada lado deixa 10 % de fora
METODOS = ("aditiva", "exata", "tipo_dia")
METODO = "aditiva"  # o usado em produção e na tabela principal do backtest
CHAVES = ["alvo", "lead", "hora"]


def dia_util(exemplos: pd.DataFrame) -> np.ndarray:
    """1 nos dias úteis, 0 em fins de semana, feriados e pontes (calendário da emissão)."""
    nao_util = (exemplos["fim_de_semana"] == 1) | (exemplos["feriado"] == 1) | (exemplos["ponte"] == 1)
    return (~nao_util).astype(int).to_numpy()


def _quantil(e: pd.Series) -> float:
    return float(np.quantile(e, NIVEL))


def _quantil_exato(e: pd.Series) -> float:
    """Quantil conformal: o ⌈(n+1)·NIVEL⌉-ésimo menor erro (garante NIVEL se os erros forem permutáveis)."""
    n = len(e)
    return float(np.quantile(e, min(1.0, np.ceil((n + 1) * NIVEL) / n), method="higher"))


def ajustes(previsoes: pd.DataFrame, metodo: str | None = None) -> pd.DataFrame:
    """Deslocamentos por (alvo, lead, hora[, dia_util]) a partir de previsões fora da amostra com y."""
    metodo = metodo or METODO
    if metodo not in METODOS:
        raise ValueError(f"Método de calibração desconhecido: {metodo}")
    chaves = CHAVES + (["dia_util"] if metodo == "tipo_dia" else [])
    d = previsoes.dropna(subset=["y", "lightgbm_p10", "lightgbm_p90"])
    d = d.assign(e_baixo=d["lightgbm_p10"] - d["y"], e_alto=d["y"] - d["lightgbm_p90"])
    q = _quantil if metodo == "aditiva" else _quantil_exato
    tabela = d.groupby(chaves).agg(c_baixo=("e_baixo", q), c_alto=("e_alto", q)).reset_index()
    tabela["metodo"] = metodo
    return tabela


def aplicar(
    bloco: pd.DataFrame, tabela: pd.DataFrame, centro: str, baixo: str, alto: str
) -> tuple[np.ndarray, np.ndarray]:
    """Limites calibrados para as linhas de ``bloco`` (colunas alvo, lead, hora[, dia_util]).

    Uma tabela pode misturar métodos por alvo: as linhas com ``dia_util`` vazio
    (aditiva, ou tabelas antigas sem a coluna) valem para todos os dias.
    """
    tab = tabela.drop(columns="metodo", errors="ignore")
    if "dia_util" not in tab:
        tab = tab.assign(dia_util=np.nan)
    geral = tab[tab["dia_util"].isna()].drop(columns="dia_util")
    m = bloco[CHAVES].merge(geral, on=CHAVES, how="left")
    especificas = tab[tab["dia_util"].notna()]
    if not especificas.empty:
        if "dia_util" not in bloco:
            raise ValueError("A calibração por tipo de dia precisa da coluna dia_util nas previsões")
        por_dia = bloco[[*CHAVES, "dia_util"]].merge(
            especificas.astype({"dia_util": int}), on=[*CHAVES, "dia_util"], how="left"
        )
        for c in ("c_baixo", "c_alto"):
            m[c] = por_dia[c].combine_first(m[c])
    novo_b = bloco[baixo].to_numpy() - m["c_baixo"].to_numpy()
    novo_a = bloco[alto].to_numpy() + m["c_alto"].to_numpy()
    c = bloco[centro].to_numpy()
    novo_b, novo_a = np.minimum(novo_b, c), np.maximum(novo_a, c)
    producao = bloco["alvo"].isin(["eolica", "solar"]).to_numpy()
    novo_b = np.where(producao, np.clip(novo_b, 0, None), novo_b)
    # sem tabela para a combinação: mantém o intervalo original
    sem = m["c_baixo"].isna().to_numpy()
    return np.where(sem, bloco[baixo], novo_b), np.where(sem, bloco[alto], novo_a)


# Colunas de cada variante nas previsões do backtest (a principal é a de METODO).
COLUNAS = {
    "aditiva": ("lightgbm_p10c", "lightgbm_p90c"),
    "exata": ("lightgbm_p10x", "lightgbm_p90x"),
    "tipo_dia": ("lightgbm_p10t", "lightgbm_p90t"),
}


def calibrar_backtest(previsoes: pd.DataFrame, metodo: str | None = None) -> pd.DataFrame:
    """Acrescenta os limites calibrados: cada semana calibrada só com as anteriores.

    Com o método de produção, as colunas são lightgbm_p10c/p90c; as variantes em
    comparação ficam nas colunas de ``COLUNAS``.
    """
    metodo = metodo or METODO
    col_b, col_a = ("lightgbm_p10c", "lightgbm_p90c") if metodo == METODO else COLUNAS[metodo]
    saida = previsoes.copy()
    saida[col_b] = np.nan
    saida[col_a] = np.nan
    semanas = np.sort(saida["semana"].unique())
    for i, s in enumerate(semanas):
        if i < MIN_SEMANAS:
            continue
        passado = saida[saida["semana"].isin(semanas[max(0, i - JANELA_SEMANAS) : i])]
        aqui = saida["semana"] == s
        tabela = ajustes(passado, metodo)
        b, a = aplicar(saida[aqui], tabela, "lightgbm", "lightgbm_p10", "lightgbm_p90")
        saida.loc[aqui, col_b] = b
        saida.loc[aqui, col_a] = a
    return saida


def ajustes_producao(previsoes: pd.DataFrame, metodo: str | None = None) -> pd.DataFrame:
    """Tabela para produção: as últimas JANELA_SEMANAS semanas do backtest."""
    semanas = np.sort(previsoes["semana"].unique())[-JANELA_SEMANAS:]
    return ajustes(previsoes[previsoes["semana"].isin(semanas)], metodo)


def por_segmento(juntas: pd.DataFrame, variantes: dict[str, tuple[str, str]]) -> pd.DataFrame:
    """Cobertura e pinball de cada variante por segmento (mês, estação, tipo de dia, meteorologia).

    ``juntas`` vem de ``analise.juntar`` (previsões do backtest com as colunas de
    segmentação); todas as variantes são medidas nas mesmas linhas.
    """
    from . import metricas

    j = juntas.assign(mes=pd.to_datetime(juntas["dia"]).dt.month)
    colunas = [c for par in variantes.values() for c in par]
    j = j.dropna(subset=["y", *colunas])
    linhas = []
    for dimensao in ("mes", "estacao", "tipo_dia", "meteo"):
        if dimensao not in j:
            continue
        for (alvo, lead, segmento), g in j.dropna(subset=[dimensao]).groupby(["alvo", "lead", dimensao]):
            for nome, (b, a) in variantes.items():
                m = metricas.intervalo(g["y"], g[b], g[a], QUANTIS)
                chave = {"alvo": alvo, "lead": lead, "dimensao": dimensao, "segmento": segmento}
                linhas.append({**chave, "variante": nome, "n": len(g), **m})
    return pd.DataFrame(linhas)
