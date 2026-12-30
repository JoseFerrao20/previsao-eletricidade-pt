MAE (MW) por segmento nas mesmas 52 semanas, horizontes D e D+1 agregados. *Melhor simples* é a melhor das três referências **dentro de cada segmento**, escolhida depois de ver o resultado (comparação deliberadamente exigente). A meteorologia é a prevista na emissão, por isso os segmentos são conhecidos de antemão.

**consumo**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 260 | 533 | 533 (naive) | +51% |
| Estação | primavera | 4 400 | 142 | 311 | 311 (naive) | +54% |
| Estação | verão | 4 416 | 158 | 327 | 327 (naive) | +52% |
| Estação | outono | 4 368 | 151 | 268 | 268 (naive) | +44% |
| Tipo de dia | dia útil | 11 848 | 176 | 359 | 359 (naive) | +51% |
| Tipo de dia | fim de semana | 4 796 | 175 | 307 | 307 (naive) | +43% |
| Tipo de dia | feriado | 620 | 206 | 730 | 727 (persist.) | +72% |
| Tipo de dia | ponte | 192 | 221 | 381 | 274 (média sem.) | +19% |
| Temperatura prevista | < 10 °C | 1 690 | 201 | 414 | 414 (naive) | +51% |
| Temperatura prevista | 10–20 °C | 10 903 | 175 | 346 | 346 (naive) | +49% |
| Temperatura prevista | 20–28 °C | 4 329 | 165 | 342 | 342 (naive) | +52% |
| Temperatura prevista | ≥ 28 °C | 534 | 239 | 572 | 572 (naive) | +58% |
| Dias dos lags | normal | 14 941 | 165 | 306 | 306 (naive) | +46% |
| Dias dos lags | depois de dia baixo | 1 415 | 281 | 657 | 657 (naive) | +57% |
| Dias dos lags | o próprio dia é baixo | 1 100 | 208 | 688 | 631 (média sem.) | +67% |

**eolica**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 317 | 1549 | 1094 (média sem.) | +71% |
| Estação | primavera | 4 400 | 274 | 1135 | 853 (média sem.) | +68% |
| Estação | verão | 4 416 | 199 | 690 | 557 (média sem.) | +64% |
| Estação | outono | 4 368 | 248 | 1146 | 900 (média sem.) | +72% |
| Tipo de dia | dia útil | 11 848 | 256 | 1094 | 823 (média sem.) | +69% |
| Tipo de dia | fim de semana | 4 796 | 278 | 1183 | 888 (persist.) | +69% |
| Tipo de dia | feriado | 620 | 209 | 1176 | 752 (persist.) | +72% |
| Tipo de dia | ponte | 192 | 130 | 1542 | 1105 (persist.) | +88% |
| Vento previsto a 100 m | < 4 m/s | 8 924 | 193 | 956 | 697 (persist.) | +72% |
| Vento previsto a 100 m | 4–8 m/s | 6 423 | 312 | 1112 | 787 (média sem.) | +60% |
| Vento previsto a 100 m | 8–12 m/s | 1 589 | 385 | 1784 | 1425 (média sem.) | +73% |
| Vento previsto a 100 m | ≥ 12 m/s | 520 | 335 | 2226 | 1273 (persist.) | +74% |
| Dias dos lags | normal | 14 941 | 260 | 1103 | 833 (média sem.) | +69% |
| Dias dos lags | depois de dia baixo | 1 415 | 278 | 1180 | 895 (média sem.) | +69% |
| Dias dos lags | o próprio dia é baixo | 1 100 | 215 | 1374 | 932 (persist.) | +77% |

**solar**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 76 | 224 | 150 (persist.) | +49% |
| Estação | primavera | 4 400 | 123 | 222 | 177 (média sem.) | +30% |
| Estação | verão | 4 416 | 141 | 219 | 190 (média sem.) | +26% |
| Estação | outono | 4 368 | 114 | 225 | 175 (média sem.) | +34% |
| Tipo de dia | dia útil | 11 848 | 112 | 229 | 177 (média sem.) | +37% |
| Tipo de dia | fim de semana | 4 796 | 120 | 209 | 173 (média sem.) | +30% |
| Tipo de dia | feriado | 620 | 118 | 213 | 165 (média sem.) | +28% |
| Tipo de dia | ponte | 192 | 75 | 198 | 157 (persist.) | +52% |
| Nebulosidade prevista (horas de sol) | < 20 % | 2 400 | 239 | 419 | 325 (persist.) | +26% |
| Nebulosidade prevista (horas de sol) | 20–60 % | 2 366 | 241 | 409 | 337 (média sem.) | +29% |
| Nebulosidade prevista (horas de sol) | ≥ 60 % | 3 117 | 237 | 530 | 400 (média sem.) | +41% |
| Dias dos lags | normal | 14 941 | 115 | 226 | 177 (média sem.) | +35% |
| Dias dos lags | depois de dia baixo | 1 415 | 107 | 177 | 161 (média sem.) | +34% |
| Dias dos lags | o próprio dia é baixo | 1 100 | 107 | 228 | 157 (persist.) | +32% |
