MAE (MW) por segmento nas mesmas 52 semanas, horizontes D e D+1 agregados. *Melhor simples* é a melhor das três referências **dentro de cada segmento**, escolhida depois de ver o resultado (comparação deliberadamente exigente). A meteorologia é a prevista na emissão, por isso os segmentos são conhecidos de antemão.

**consumo**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 282 | 492 | 492 (naive) | +43% |
| Estação | primavera | 4 400 | 143 | 311 | 311 (naive) | +54% |
| Estação | verão | 4 416 | 156 | 327 | 327 (naive) | +52% |
| Estação | outono | 4 368 | 150 | 268 | 268 (naive) | +44% |
| Tipo de dia | dia útil | 11 800 | 181 | 348 | 348 (naive) | +48% |
| Tipo de dia | fim de semana | 4 796 | 177 | 303 | 303 (naive) | +41% |
| Tipo de dia | feriado | 620 | 219 | 676 | 676 (naive) | +68% |
| Tipo de dia | ponte | 240 | 242 | 440 | 300 (média sem.) | +19% |
| Temperatura prevista | < 10 °C | 1 834 | 227 | 384 | 384 (naive) | +41% |
| Temperatura prevista | 10–20 °C | 10 759 | 180 | 334 | 334 (naive) | +46% |
| Temperatura prevista | 20–28 °C | 4 329 | 161 | 342 | 342 (naive) | +53% |
| Temperatura prevista | ≥ 28 °C | 534 | 234 | 572 | 572 (naive) | +59% |

**eolica**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 323 | 1414 | 1023 (média sem.) | +68% |
| Estação | primavera | 4 400 | 274 | 1135 | 853 (média sem.) | +68% |
| Estação | verão | 4 416 | 199 | 690 | 557 (média sem.) | +64% |
| Estação | outono | 4 368 | 248 | 1146 | 900 (média sem.) | +72% |
| Tipo de dia | dia útil | 11 800 | 256 | 1082 | 815 (média sem.) | +69% |
| Tipo de dia | fim de semana | 4 796 | 282 | 1094 | 858 (média sem.) | +67% |
| Tipo de dia | feriado | 620 | 204 | 1203 | 769 (persist.) | +73% |
| Tipo de dia | ponte | 240 | 194 | 1345 | 1119 (persist.) | +83% |
| Vento previsto a 100 m | < 4 m/s | 8 974 | 194 | 946 | 704 (persist.) | +72% |
| Vento previsto a 100 m | 4–8 m/s | 6 431 | 315 | 1085 | 774 (média sem.) | +59% |
| Vento previsto a 100 m | 8–12 m/s | 1 590 | 386 | 1726 | 1434 (média sem.) | +73% |
| Vento previsto a 100 m | ≥ 12 m/s | 461 | 359 | 1902 | 1270 (persist.) | +72% |

**solar**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 72 | 187 | 137 (média sem.) | +47% |
| Estação | primavera | 4 400 | 123 | 222 | 177 (média sem.) | +30% |
| Estação | verão | 4 416 | 141 | 219 | 190 (média sem.) | +26% |
| Estação | outono | 4 368 | 114 | 225 | 175 (média sem.) | +34% |
| Tipo de dia | dia útil | 11 800 | 111 | 220 | 171 (média sem.) | +35% |
| Tipo de dia | fim de semana | 4 796 | 119 | 200 | 168 (média sem.) | +29% |
| Tipo de dia | feriado | 620 | 115 | 183 | 144 (média sem.) | +20% |
| Tipo de dia | ponte | 240 | 86 | 221 | 147 (persist.) | +42% |
| Nebulosidade prevista (horas de sol) | < 20 % | 2 332 | 239 | 398 | 328 (persist.) | +27% |
| Nebulosidade prevista (horas de sol) | 20–60 % | 2 348 | 239 | 401 | 337 (média sem.) | +29% |
| Nebulosidade prevista (horas de sol) | ≥ 60 % | 3 204 | 235 | 507 | 380 (média sem.) | +38% |
