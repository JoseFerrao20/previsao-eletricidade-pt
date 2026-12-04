Backtest semana a semana: 52 semanas de teste, de 2025-12-01 a 2026-11-29; horizontes D e D+1 agregados. MAPE e sMAPE do solar só nas horas com mais de 100 MW.

| Alvo | Modelo | MAE (MW) | MAPE | sMAPE | Skill vs. naive sazonal |
|------|--------|---------:|-----:|------:|------------------------:|
| consumo | **LightGBM** | 183 | 2.9% | 2.9% | +47.4% |
| consumo | Naive sazonal (7 dias) | 348 | 5.5% | 5.5% | +0.0% |
| consumo | Média da semana anterior | 468 | 7.7% | 7.5% | -34.6% |
| consumo | Persistência (D-1) | 559 | 9.1% | 9.1% | -60.7% |
| eolica | **LightGBM** | 266 | 31.5% | 25.6% | +76.1% |
| eolica | Naive sazonal (7 dias) | 1114 | 212.1% | 79.3% | +0.0% |
| eolica | Média da semana anterior | 849 | 193.8% | 63.8% | +23.8% |
| eolica | Persistência (D-1) | 916 | 182.1% | 67.8% | +17.8% |
| solar | **LightGBM** | 113 | 19.0% | 17.9% | +48.1% |
| solar | Naive sazonal (7 dias) | 218 | 45.7% | 36.9% | +0.0% |
| solar | Média da semana anterior | 173 | 35.6% | 27.6% | +20.5% |
| solar | Persistência (D-1) | 187 | 36.9% | 31.0% | +13.9% |
