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

Variante "escalada" (CQR normalizado): os erros são medidos em unidades da
largura crua do intervalo, w = P90 - P10, e o deslocamento é c × w:

    c_baixo = Q_0.9((P10 - y) / w)      novo P10 = P10 - c_baixo × w
    c_alto  = Q_0.9((y - P90) / w)      novo P90 = P90 + c_alto × w

Os quantis do LightGBM alargam quando o modelo sabe que a hora é difícil
(frio, feriados); com a variante aditiva, o deslocamento em MW é o mesmo numa
hora fácil e numa difícil, e as semanas de calibração (as 12 anteriores) podem
ser de outra estação.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .modelos import QUANTIS

JANELA_SEMANAS = 12
MIN_SEMANAS = 4
NIVEL = 1 - QUANTIS[0]  # 0,9: cada lado deixa 10 % de fora
METODOS = ("aditiva", "escalada")
METODO = "aditiva"  # o usado em produção e na tabela principal do backtest
LARGURA_MIN = 1.0  # MW: evita dividir por zero (solar à noite)


def _escala(baixo, alto, metodo: str) -> np.ndarray:
    baixo, alto = np.asarray(baixo, dtype=float), np.asarray(alto, dtype=float)
    if metodo == "aditiva":
        return np.ones(baixo.shape)
    if metodo == "escalada":
        return np.maximum(alto - baixo, LARGURA_MIN)
    raise ValueError(f"Método de calibração desconhecido: {metodo}")


def ajustes(previsoes: pd.DataFrame, metodo: str | None = None) -> pd.DataFrame:
    """Deslocamentos por (alvo, lead, hora) a partir de previsões fora da amostra com y."""
    metodo = metodo or METODO
    d = previsoes.dropna(subset=["y", "lightgbm_p10", "lightgbm_p90"])
    w = _escala(d["lightgbm_p10"], d["lightgbm_p90"], metodo)
    d = d.assign(e_baixo=(d["lightgbm_p10"] - d["y"]) / w, e_alto=(d["y"] - d["lightgbm_p90"]) / w)
    tabela = (
        d.groupby(["alvo", "lead", "hora"])
        .agg(
            c_baixo=("e_baixo", lambda e: np.quantile(e, NIVEL)),
            c_alto=("e_alto", lambda e: np.quantile(e, NIVEL)),
        )
        .reset_index()
    )
    tabela["metodo"] = metodo
    return tabela


def aplicar(
    bloco: pd.DataFrame, tabela: pd.DataFrame, centro: str, baixo: str, alto: str
) -> tuple[np.ndarray, np.ndarray]:
    """Limites calibrados para as linhas de ``bloco`` (colunas alvo, lead, hora).

    O método vem da própria tabela (coluna ``metodo``); tabelas antigas, sem ela,
    são aditivas.
    """
    metodo = str(tabela["metodo"].iloc[0]) if "metodo" in tabela and len(tabela) else "aditiva"
    m = bloco[["alvo", "lead", "hora"]].merge(
        tabela.drop(columns="metodo", errors="ignore"), on=["alvo", "lead", "hora"], how="left"
    )
    w = _escala(bloco[baixo], bloco[alto], metodo)
    novo_b = bloco[baixo].to_numpy() - m["c_baixo"].to_numpy() * w
    novo_a = bloco[alto].to_numpy() + m["c_alto"].to_numpy() * w
    c = bloco[centro].to_numpy()
    novo_b, novo_a = np.minimum(novo_b, c), np.maximum(novo_a, c)
    producao = bloco["alvo"].isin(["eolica", "solar"]).to_numpy()
    novo_b = np.where(producao, np.clip(novo_b, 0, None), novo_b)
    # sem tabela para a combinação: mantém o intervalo original
    sem = m["c_baixo"].isna().to_numpy()
    return np.where(sem, bloco[baixo], novo_b), np.where(sem, bloco[alto], novo_a)


# Colunas de cada variante nas previsões do backtest (a principal é a de METODO).
COLUNAS = {"aditiva": ("lightgbm_p10c", "lightgbm_p90c"), "escalada": ("lightgbm_p10e", "lightgbm_p90e")}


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
