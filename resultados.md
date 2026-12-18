Backtest semana a semana: 52 semanas de teste, de 2025-12-15 a 2026-12-13; horizontes D e D+1 agregados. MAPE e sMAPE do solar só nas horas com mais de 100 MW.

| Alvo | Modelo | MAE (MW) | MAPE | sMAPE | Skill vs. naive sazonal |
|------|--------|---------:|-----:|------:|------------------------:|
| consumo | **LightGBM** | 178 | 2.8% | 2.8% | +48.8% |
| consumo | Naive sazonal (7 dias) | 349 | 5.5% | 5.5% | +0.0% |
| consumo | Média da semana anterior | 464 | 7.6% | 7.4% | -33.1% |
| consumo | Persistência (D-1) | 555 | 9.0% | 9.0% | -59.2% |
| eolica | **LightGBM** | 260 | 32.1% | 26.1% | +76.2% |
| eolica | Naive sazonal (7 dias) | 1094 | 223.4% | 80.0% | +0.0% |
| eolica | Média da semana anterior | 831 | 199.2% | 64.7% | +24.0% |
| eolica | Persistência (D-1) | 894 | 184.1% | 68.3% | +18.3% |
| solar | **LightGBM** | 113 | 18.3% | 17.5% | +47.1% |
| solar | Naive sazonal (7 dias) | 213 | 42.7% | 35.6% | +0.0% |
| solar | Média da semana anterior | 170 | 33.3% | 26.4% | +20.5% |
| solar | Persistência (D-1) | 183 | 34.6% | 29.6% | +14.3% |
