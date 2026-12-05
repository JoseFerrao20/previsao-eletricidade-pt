Relatório do monitor (2026-12-05T08:09:54+00:00)

Emissão: a previsão de 2026-12-05 saiu 8.2 h depois da meia-noite; nas últimas 7 origens, mediana 7.8 h e máximo 16.4 h.

### ⚠️ consumo (modelo 20261204T0645-4652399)
- MAE realizado (7 dias): 188 MW · naive sazonal: 289 MW · referência do backtest: 134 MW
- cobertura realizada do intervalo a 80 %: 74 %
- degradação: MAE 188 MW = 1.40× a referência (134)
- aviso: meteorologia invulgar para a época: 'populacao__temperature_2m' (PSI 0.95)
- aviso: meteorologia invulgar para a época: 'populacao__cloud_cover' (PSI 0.27)

### ✅ eolica (modelo 20261204T0646-4652399)
- MAE realizado (7 dias): 161 MW · naive sazonal: 1476 MW · referência do backtest: 358 MW
- cobertura realizada do intervalo a 80 %: 88 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'vento__wind_speed_100m' (PSI 1.32)

### ⚠️ solar (modelo 20261204T0646-4652399)
- MAE realizado (7 dias): 149 MW · naive sazonal: 181 MW · referência do backtest: 91 MW
- cobertura realizada do intervalo a 80 %: 73 %
- degradação: MAE 149 MW = 1.63× a referência (91)
- aviso: meteorologia invulgar para a época: 'sol__cloud_cover' (PSI 0.33)
- aviso: meteorologia invulgar para a época: 'sol__temperature_2m' (PSI 0.98)

O retreino foi pedido automaticamente.