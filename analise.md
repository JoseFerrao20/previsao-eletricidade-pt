MAE (MW) por segmento nas mesmas 52 semanas, horizontes D e D+1 agregados. *Melhor simples* é a melhor das três referências **dentro de cada segmento**, escolhida depois de ver o resultado (comparação deliberadamente exigente). A meteorologia é a prevista na emissão, por isso os segmentos são conhecidos de antemão.

**consumo**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 260 | 497 | 497 (naive) | +48% |
| Estação | primavera | 4 400 | 142 | 311 | 311 (naive) | +54% |
| Estação | verão | 4 416 | 158 | 327 | 327 (naive) | +52% |
| Estação | outono | 4 368 | 151 | 268 | 268 (naive) | +44% |
| Tipo de dia | dia útil | 11 800 | 176 | 352 | 352 (naive) | +50% |
| Tipo de dia | fim de semana | 4 796 | 174 | 297 | 297 (naive) | +41% |
| Tipo de dia | feriado | 620 | 206 | 676 | 676 (naive) | +70% |
| Tipo de dia | ponte | 240 | 238 | 440 | 300 (média sem.) | +21% |
| Temperatura prevista | < 10 °C | 1 770 | 205 | 395 | 395 (naive) | +48% |
| Temperatura prevista | 10–20 °C | 10 823 | 174 | 335 | 335 (naive) | +48% |
| Temperatura prevista | 20–28 °C | 4 329 | 165 | 342 | 342 (naive) | +52% |
| Temperatura prevista | ≥ 28 °C | 534 | 239 | 572 | 572 (naive) | +58% |
| Dias dos lags | normal | 14 893 | 165 | 303 | 303 (naive) | +46% |
| Dias dos lags | depois de dia baixo | 1 415 | 281 | 657 | 657 (naive) | +57% |
| Dias dos lags | o próprio dia é baixo | 1 148 | 211 | 576 | 538 (média sem.) | +61% |

**eolica**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 310 | 1503 | 1078 (média sem.) | +71% |
| Estação | primavera | 4 400 | 274 | 1135 | 853 (média sem.) | +68% |
| Estação | verão | 4 416 | 199 | 690 | 557 (média sem.) | +64% |
| Estação | outono | 4 368 | 248 | 1146 | 900 (média sem.) | +72% |
| Tipo de dia | dia útil | 11 800 | 253 | 1089 | 817 (média sem.) | +69% |
| Tipo de dia | fim de semana | 4 796 | 279 | 1156 | 902 (média sem.) | +69% |
| Tipo de dia | feriado | 620 | 204 | 1203 | 769 (persist.) | +73% |
| Tipo de dia | ponte | 240 | 194 | 1345 | 1119 (persist.) | +83% |
| Vento previsto a 100 m | < 4 m/s | 8 977 | 193 | 947 | 698 (persist.) | +72% |
| Vento previsto a 100 m | 4–8 m/s | 6 368 | 310 | 1103 | 790 (média sem.) | +61% |
| Vento previsto a 100 m | 8–12 m/s | 1 592 | 382 | 1751 | 1443 (média sem.) | +73% |
| Vento previsto a 100 m | ≥ 12 m/s | 519 | 336 | 2223 | 1275 (persist.) | +74% |
| Dias dos lags | normal | 14 893 | 260 | 1100 | 828 (média sem.) | +69% |
| Dias dos lags | depois de dia baixo | 1 415 | 278 | 1180 | 895 (média sem.) | +69% |
| Dias dos lags | o próprio dia é baixo | 1 148 | 194 | 1235 | 999 (média sem.) | +81% |

**solar**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 75 | 204 | 148 (persist.) | +49% |
| Estação | primavera | 4 400 | 123 | 222 | 177 (média sem.) | +30% |
| Estação | verão | 4 416 | 141 | 219 | 190 (média sem.) | +26% |
| Estação | outono | 4 368 | 114 | 225 | 175 (média sem.) | +34% |
| Tipo de dia | dia útil | 11 800 | 111 | 225 | 176 (média sem.) | +37% |
| Tipo de dia | fim de semana | 4 796 | 120 | 204 | 171 (média sem.) | +29% |
| Tipo de dia | feriado | 620 | 115 | 183 | 144 (média sem.) | +21% |
| Tipo de dia | ponte | 240 | 85 | 221 | 147 (persist.) | +42% |
| Nebulosidade prevista (horas de sol) | < 20 % | 2 341 | 239 | 397 | 326 (persist.) | +27% |
| Nebulosidade prevista (horas de sol) | 20–60 % | 2 363 | 239 | 403 | 335 (média sem.) | +29% |
| Nebulosidade prevista (horas de sol) | ≥ 60 % | 3 176 | 238 | 525 | 398 (média sem.) | +40% |
| Dias dos lags | normal | 14 893 | 115 | 225 | 177 (média sem.) | +35% |
| Dias dos lags | depois de dia baixo | 1 415 | 107 | 177 | 161 (média sem.) | +34% |
| Dias dos lags | o próprio dia é baixo | 1 148 | 103 | 179 | 145 (média sem.) | +29% |
