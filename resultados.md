Backtest semana a semana: 52 semanas de teste, de 2025-12-08 a 2026-12-06; horizontes D e D+1 agregados. MAPE e sMAPE do solar só nas horas com mais de 100 MW.

| Alvo | Modelo | MAE (MW) | MAPE | sMAPE | Skill vs. naive sazonal |
|------|--------|---------:|-----:|------:|------------------------:|
| consumo | **LightGBM** | 183 | 2.9% | 2.9% | +47.7% |
| consumo | Naive sazonal (7 dias) | 349 | 5.5% | 5.5% | +0.0% |
| consumo | Média da semana anterior | 464 | 7.6% | 7.4% | -32.9% |
| consumo | Persistência (D-1) | 557 | 9.1% | 9.0% | -59.6% |
| eolica | **LightGBM** | 263 | 31.9% | 25.9% | +76.2% |
| eolica | Naive sazonal (7 dias) | 1104 | 217.7% | 79.5% | +0.0% |
| eolica | Média da semana anterior | 842 | 197.0% | 64.5% | +23.8% |
| eolica | Persistência (D-1) | 905 | 182.4% | 68.3% | +18.0% |
| solar | **LightGBM** | 113 | 18.7% | 17.7% | +47.6% |
| solar | Naive sazonal (7 dias) | 216 | 44.5% | 36.4% | +0.0% |
| solar | Média da semana anterior | 172 | 34.8% | 27.2% | +20.2% |
| solar | Persistência (D-1) | 187 | 36.6% | 30.8% | +13.4% |
