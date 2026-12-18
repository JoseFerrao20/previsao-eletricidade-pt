"""Features de calendário: hora, dia da semana, sazonalidade, feriados nacionais."""

from __future__ import annotations

from functools import cache

import holidays
import numpy as np
import pandas as pd


@cache
def _feriados(ano: int) -> frozenset:
    # Feriados nacionais de Portugal (o Carnaval e os feriados municipais não entram).
    return frozenset(holidays.country_holidays("PT", years=ano).keys())


def e_feriado(dias: pd.Series) -> pd.Series:
    datas = pd.to_datetime(dias).dt.date
    return pd.Series([d in _feriados(d.year) for d in datas], index=dias.index)


def features_calendario(dias: pd.Series, horas: pd.Series) -> pd.DataFrame:
    dias = pd.to_datetime(dias)
    dia_semana = dias.dt.day_of_week
    dia_ano = dias.dt.day_of_year
    feriado = e_feriado(dias)
    feriado_ontem = e_feriado(dias - pd.Timedelta(days=1))
    feriado_amanha = e_feriado(dias + pd.Timedelta(days=1))
    # "Ponte": dia útil entre um feriado e o fim de semana.
    ponte = ((dia_semana == 0) & feriado_amanha) | ((dia_semana == 4) & feriado_ontem)
    return pd.DataFrame(
        {
            "hora": horas.astype(int),
            "dia_semana": dia_semana.astype(int),
            "fim_de_semana": (dia_semana >= 5).astype(int),
            "feriado": feriado.astype(int),
            "ponte": (ponte & ~feriado).astype(int),
            "mes": dias.dt.month.astype(int),
            "doy_sin": np.sin(2 * np.pi * dia_ano / 365.25),
            "doy_cos": np.cos(2 * np.pi * dia_ano / 365.25),
            "tendencia_anos": (dias - pd.Timestamp("2024-01-01")).dt.days / 365.25,
        },
        index=dias.index,
    ).drop(columns="hora")


LIMITE_DIAS = 7  # distância a feriados: além de uma semana não interessa


@cache
def _feriados_ordenados() -> np.ndarray:
    datas = sorted(d for ano in range(2023, 2032) for d in _feriados(ano))
    return np.array(datas, dtype="datetime64[D]")


def _pascoa(ano: int) -> pd.Timestamp:
    """Domingo de Páscoa (algoritmo anónimo gregoriano)."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes = (h + l_ - 7 * m + 114) // 31
    dia = (h + l_ - 7 * m + 114) % 31 + 1
    return pd.Timestamp(ano, mes, dia)


def features_calendario_consumo(dias: pd.Series) -> pd.DataFrame:
    """Calendário alargado para o consumo (só datas determinísticas, nada estimado).

    - dias até ao próximo feriado nacional e desde o último (0 = é feriado; limite 7);
    - período de Natal e Ano Novo (24/12 a 1/1) e vésperas (24/12 e 31/12);
    - grandes feriados municipais: Santo António em Lisboa (13/6) e São João no Porto (24/6);
    - Carnaval (terça-feira, Páscoa − 47 dias): facultativo, mas muito observado.
    As férias escolares ficam de fora: o calendário oficial muda todos os anos.
    """
    datas = pd.to_datetime(dias).dt.normalize()
    d64 = datas.to_numpy(dtype="datetime64[D]")
    fer = _feriados_ordenados()
    pos = np.searchsorted(fer, d64, side="left")
    seguinte = fer[np.clip(pos, 0, len(fer) - 1)]
    anterior = fer[np.clip(np.searchsorted(fer, d64, side="right") - 1, 0, len(fer) - 1)]
    ate = (seguinte - d64).astype(int)
    desde = (d64 - anterior).astype(int)
    mes, dia = datas.dt.month, datas.dt.day
    carnaval = datas.apply(lambda d: d == _pascoa(d.year) - pd.Timedelta(days=47))
    return pd.DataFrame(
        {
            "dias_ate_feriado": np.clip(np.where(ate < 0, LIMITE_DIAS, ate), 0, LIMITE_DIAS),
            "dias_desde_feriado": np.clip(np.where(desde < 0, LIMITE_DIAS, desde), 0, LIMITE_DIAS),
            "periodo_natal": (((mes == 12) & (dia >= 24)) | ((mes == 1) & (dia == 1))).astype(int),
            "vespera_natal_ano_novo": ((mes == 12) & dia.isin([24, 31])).astype(int),
            "feriado_municipal_grande": ((mes == 6) & dia.isin([13, 24])).astype(int),
            "carnaval": carnaval.astype(int),
        },
        index=dias.index,
    )


LIMITE_NATAL = 10  # janela à volta do Natal: 15/12 a 4/1
FORA_DO_NATAL = 99


def dias_para_natal(dias: pd.Series) -> np.ndarray:
    """Dias desde o 25/12 mais próximo (-10 a 10: 15/12 a 4/1); 99 fora dessa janela.

    Dá a cada dia do período o seu próprio valor: o 24/12 não é o 31/12 (ambos são
    vésperas, mas só o primeiro tem consumo baixo) e o 25/12 não é o 1/1 nem os
    outros feriados.
    """
    datas = pd.to_datetime(pd.Series(dias)).dt.normalize().reset_index(drop=True)
    natal_deste_ano = pd.to_datetime(datas.dt.year.astype(str) + "-12-25")
    natal_anterior = pd.to_datetime((datas.dt.year - 1).astype(str) + "-12-25")
    depois = (datas - natal_anterior).dt.days.to_numpy()
    antes = (datas - natal_deste_ano).dt.days.to_numpy()
    distancia = np.where(np.abs(antes) <= np.abs(depois), antes, depois)
    return np.where(np.abs(distancia) <= LIMITE_NATAL, distancia, FORA_DO_NATAL).astype(int)


# Tipo de dia de um lag (código numérico para o LightGBM).
UTIL, FIM_DE_SEMANA, FERIADO_OU_PONTE, NATAL = 0, 1, 2, 3


def tipo_dia_codigo(dias: pd.Series) -> np.ndarray:
    """0 útil, 1 fim de semana, 2 feriado nacional ou ponte, 3 período de Natal (24/12 a 1/1).

    O Natal ganha a tudo (é um período com consumo próprio); depois feriado ou ponte,
    depois fim de semana.
    """
    dias = pd.to_datetime(pd.Series(dias)).reset_index(drop=True)
    cal = features_calendario(dias, pd.Series(0, index=dias.index))
    natal = ((dias.dt.month == 12) & (dias.dt.day >= 24)) | ((dias.dt.month == 1) & (dias.dt.day == 1))
    return np.select(
        [natal, (cal["feriado"] == 1) | (cal["ponte"] == 1), cal["fim_de_semana"] == 1],
        [NATAL, FERIADO_OU_PONTE, FIM_DE_SEMANA],
        default=UTIL,
    ).astype(int)


def features_lags_consumo(dias: pd.Series, origens: pd.Series) -> pd.DataFrame:
    """Tipo de dia dos dias de onde vêm os lags (só calendário, conhecido na emissão).

    - ``tipo_lag7``: o dia 7 dias antes do alvo (naive sazonal);
    - ``tipo_ultimo_dia``: o último dia conhecido, D-1 (persistência, nível);
    - ``baixos_semana_anterior``: feriados, pontes e dias de Natal nos 7 dias da
      média semanal (fins de semana não contam: estão sempre lá).
    Sem isto, a seguir a um feriado os lags vêm baixos e o modelo não sabe porquê.
    """
    dias = pd.to_datetime(dias)
    origens = pd.to_datetime(origens)
    ultimo = origens - pd.Timedelta(days=1)
    unicos = pd.Series(
        pd.date_range(min(dias.min(), ultimo.min()) - pd.Timedelta(days=7), dias.max(), freq="D")
    )
    codigo = pd.Series(tipo_dia_codigo(unicos), index=pd.DatetimeIndex(unicos))
    baixo = codigo.isin([FERIADO_OU_PONTE, NATAL]).astype(int)
    baixos_7 = baixo.rolling(7).sum()  # janela que termina no dia do índice
    return pd.DataFrame(
        {
            "tipo_lag7": codigo.reindex(dias - pd.Timedelta(days=7)).to_numpy(),
            "tipo_ultimo_dia": codigo.reindex(ultimo).to_numpy(),
            "baixos_semana_anterior": baixos_7.reindex(ultimo).to_numpy(),
        },
        index=dias.index,
    )
