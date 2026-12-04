MAE (MW) por segmento nas mesmas 52 semanas, horizontes D e D+1 agregados. *Melhor simples* é a melhor das três referências **dentro de cada segmento**, escolhida depois de ver o resultado (comparação deliberadamente exigente). A meteorologia é a prevista na emissão, por isso os segmentos são conhecidos de antemão.

**consumo**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 296 | 285 | 487 | 487 (naive) | +42% |
| Estação | primavera | 4 400 | 143 | 311 | 311 (naive) | +54% |
| Estação | verão | 4 416 | 156 | 327 | 327 (naive) | +52% |
| Estação | outono | 4 344 | 151 | 269 | 269 (naive) | +44% |
| Tipo de dia | dia útil | 11 896 | 183 | 350 | 350 (naive) | +48% |
| Tipo de dia | fim de semana | 4 796 | 177 | 295 | 295 (naive) | +40% |
| Tipo de dia | feriado | 596 | 221 | 679 | 679 (naive) | +68% |
| Tipo de dia | ponte | 168 | 243 | 498 | 315 (média sem.) | +23% |
| Temperatura prevista | < 10 °C | 1 535 | 241 | 390 | 390 (naive) | +38% |
| Temperatura prevista | 10–20 °C | 11 058 | 181 | 333 | 333 (naive) | +46% |
| Temperatura prevista | 20–28 °C | 4 329 | 161 | 342 | 342 (naive) | +53% |
| Temperatura prevista | ≥ 28 °C | 534 | 234 | 572 | 572 (naive) | +59% |

**eolica**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 296 | 345 | 1494 | 1095 (média sem.) | +68% |
| Estação | primavera | 4 400 | 274 | 1135 | 853 (média sem.) | +68% |
| Estação | verão | 4 416 | 199 | 690 | 557 (média sem.) | +64% |
| Estação | outono | 4 344 | 249 | 1150 | 899 (média sem.) | +72% |
| Tipo de dia | dia útil | 11 896 | 261 | 1117 | 844 (média sem.) | +69% |
| Tipo de dia | fim de semana | 4 796 | 285 | 1083 | 851 (média sem.) | +67% |
| Tipo de dia | feriado | 596 | 224 | 1226 | 826 (média sem.) | +73% |
| Tipo de dia | ponte | 168 | 227 | 1399 | 1244 (persist.) | +82% |
| Vento previsto a 100 m | < 4 m/s | 8 475 | 195 | 958 | 725 (persist.) | +73% |
| Vento previsto a 100 m | 4–8 m/s | 6 865 | 320 | 1099 | 779 (média sem.) | +59% |
| Vento previsto a 100 m | 8–12 m/s | 1 655 | 385 | 1759 | 1450 (média sem.) | +73% |
| Vento previsto a 100 m | ≥ 12 m/s | 461 | 359 | 1902 | 1270 (persist.) | +72% |

**solar**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 296 | 73 | 204 | 150 (média sem.) | +51% |
| Estação | primavera | 4 400 | 123 | 222 | 177 (média sem.) | +30% |
| Estação | verão | 4 416 | 141 | 219 | 190 (média sem.) | +26% |
| Estação | outono | 4 344 | 115 | 226 | 175 (média sem.) | +34% |
| Tipo de dia | dia útil | 11 896 | 111 | 223 | 173 (média sem.) | +36% |
| Tipo de dia | fim de semana | 4 796 | 119 | 205 | 175 (média sem.) | +32% |
| Tipo de dia | feriado | 596 | 113 | 194 | 143 (média sem.) | +21% |
| Tipo de dia | ponte | 168 | 97 | 246 | 182 (persist.) | +47% |
| Nebulosidade prevista (horas de sol) | < 20 % | 2 211 | 246 | 405 | 347 (persist.) | +29% |
| Nebulosidade prevista (horas de sol) | 20–60 % | 2 316 | 241 | 403 | 339 (média sem.) | +29% |
| Nebulosidade prevista (horas de sol) | ≥ 60 % | 3 331 | 232 | 518 | 386 (média sem.) | +40% |
