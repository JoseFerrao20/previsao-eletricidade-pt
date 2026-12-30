Backtest semana a semana: 52 semanas de teste, de 2025-12-29 a 2026-12-27; horizontes D e D+1 agregados. MAPE e sMAPE do solar só nas horas com mais de 100 MW.

| Alvo | Modelo | MAE (MW) | MAPE | sMAPE | Skill vs. naive sazonal |
|------|--------|---------:|-----:|------:|------------------------:|
| consumo | **LightGBM** | 177 | 2.8% | 2.8% | +50.6% |
| consumo | Naive sazonal (7 dias) | 359 | 5.7% | 5.6% | +0.0% |
| consumo | Média da semana anterior | 473 | 7.7% | 7.6% | -32.0% |
| consumo | Persistência (D-1) | 559 | 9.1% | 9.0% | -56.0% |
| eolica | **LightGBM** | 259 | 30.8% | 25.7% | +77.0% |
| eolica | Naive sazonal (7 dias) | 1126 | 221.9% | 81.3% | +0.0% |
| eolica | Média da semana anterior | 849 | 195.0% | 65.1% | +24.6% |
| eolica | Persistência (D-1) | 890 | 167.7% | 68.2% | +21.0% |
| solar | **LightGBM** | 114 | 18.6% | 17.7% | +48.8% |
| solar | Naive sazonal (7 dias) | 222 | 45.3% | 36.6% | +0.0% |
| solar | Média da semana anterior | 176 | 35.0% | 27.2% | +21.0% |
| solar | Persistência (D-1) | 183 | 34.5% | 29.5% | +17.7% |
