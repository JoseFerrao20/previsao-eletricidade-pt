Backtest semana a semana: 52 semanas de teste, de 2025-12-22 a 2026-12-20; horizontes D e D+1 agregados. MAPE e sMAPE do solar só nas horas com mais de 100 MW.

| Alvo | Modelo | MAE (MW) | MAPE | sMAPE | Skill vs. naive sazonal |
|------|--------|---------:|-----:|------:|------------------------:|
| consumo | **LightGBM** | 177 | 2.8% | 2.8% | +49.3% |
| consumo | Naive sazonal (7 dias) | 350 | 5.5% | 5.5% | +0.0% |
| consumo | Média da semana anterior | 468 | 7.6% | 7.5% | -33.7% |
| consumo | Persistência (D-1) | 558 | 9.1% | 9.0% | -59.4% |
| eolica | **LightGBM** | 257 | 31.8% | 25.8% | +76.9% |
| eolica | Naive sazonal (7 dias) | 1115 | 225.4% | 81.1% | +0.0% |
| eolica | Média da semana anterior | 845 | 199.7% | 65.3% | +24.2% |
| eolica | Persistência (D-1) | 892 | 183.0% | 68.5% | +20.0% |
| solar | **LightGBM** | 114 | 18.5% | 17.6% | +47.8% |
| solar | Naive sazonal (7 dias) | 218 | 44.6% | 35.8% | +0.0% |
| solar | Média da semana anterior | 173 | 34.7% | 26.8% | +20.4% |
| solar | Persistência (D-1) | 183 | 34.6% | 29.4% | +16.1% |
