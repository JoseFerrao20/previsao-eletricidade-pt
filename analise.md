MAE (MW) por segmento nas mesmas 52 semanas, horizontes D e D+1 agregados. *Melhor simples* é a melhor das três referências **dentro de cada segmento**, escolhida depois de ver o resultado (comparação deliberadamente exigente). A meteorologia é a prevista na emissão, por isso os segmentos são conhecidos de antemão.

**consumo**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 283 | 493 | 493 (naive) | +43% |
| Estação | primavera | 4 400 | 143 | 311 | 311 (naive) | +54% |
| Estação | verão | 4 416 | 156 | 327 | 327 (naive) | +52% |
| Estação | outono | 4 368 | 150 | 268 | 268 (naive) | +44% |
| Tipo de dia | dia útil | 11 848 | 181 | 349 | 349 (naive) | +48% |
| Tipo de dia | fim de semana | 4 796 | 178 | 301 | 301 (naive) | +41% |
| Tipo de dia | feriado | 596 | 217 | 693 | 693 (naive) | +69% |
| Tipo de dia | ponte | 216 | 240 | 447 | 303 (média sem.) | +21% |
| Temperatura prevista | < 10 °C | 1 664 | 233 | 383 | 383 (naive) | +39% |
| Temperatura prevista | 10–20 °C | 10 929 | 181 | 335 | 335 (naive) | +46% |
| Temperatura prevista | 20–28 °C | 4 329 | 161 | 342 | 342 (naive) | +53% |
| Temperatura prevista | ≥ 28 °C | 534 | 234 | 572 | 572 (naive) | +59% |

**eolica**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 331 | 1457 | 1065 (média sem.) | +69% |
| Estação | primavera | 4 400 | 274 | 1135 | 853 (média sem.) | +68% |
| Estação | verão | 4 416 | 199 | 690 | 557 (média sem.) | +64% |
| Estação | outono | 4 368 | 248 | 1146 | 900 (média sem.) | +72% |
| Tipo de dia | dia útil | 11 848 | 258 | 1100 | 829 (média sem.) | +69% |
| Tipo de dia | fim de semana | 4 796 | 283 | 1082 | 857 (média sem.) | +67% |
| Tipo de dia | feriado | 596 | 213 | 1283 | 744 (persist.) | +71% |
| Tipo de dia | ponte | 216 | 199 | 1322 | 1119 (persist.) | +82% |
| Vento previsto a 100 m | < 4 m/s | 8 753 | 193 | 960 | 709 (persist.) | +73% |
| Vento previsto a 100 m | 4–8 m/s | 6 611 | 317 | 1084 | 776 (média sem.) | +59% |
| Vento previsto a 100 m | 8–12 m/s | 1 631 | 384 | 1734 | 1434 (média sem.) | +73% |
| Vento previsto a 100 m | ≥ 12 m/s | 461 | 359 | 1902 | 1270 (persist.) | +72% |

**solar**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 73 | 196 | 146 (média sem.) | +50% |
| Estação | primavera | 4 400 | 123 | 222 | 177 (média sem.) | +30% |
| Estação | verão | 4 416 | 141 | 219 | 190 (média sem.) | +26% |
| Estação | outono | 4 368 | 114 | 225 | 175 (média sem.) | +34% |
| Tipo de dia | dia útil | 11 848 | 111 | 222 | 173 (média sem.) | +36% |
| Tipo de dia | fim de semana | 4 796 | 119 | 205 | 173 (média sem.) | +31% |
| Tipo de dia | feriado | 596 | 114 | 178 | 141 (média sem.) | +19% |
| Tipo de dia | ponte | 216 | 89 | 223 | 154 (persist.) | +42% |
| Nebulosidade prevista (horas de sol) | < 20 % | 2 240 | 245 | 407 | 344 (persist.) | +29% |
| Nebulosidade prevista (horas de sol) | 20–60 % | 2 354 | 239 | 404 | 341 (média sem.) | +30% |
| Nebulosidade prevista (horas de sol) | ≥ 60 % | 3 269 | 234 | 509 | 381 (média sem.) | +39% |
