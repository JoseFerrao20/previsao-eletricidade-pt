Relatório do monitor (2026-12-30T02:04:08+00:00)

Emissão: a previsão de 2026-12-30 saiu 2.1 h depois da meia-noite; nas últimas 7 origens, mediana 2.9 h e máximo 3.9 h.

### ✅ consumo (modelo 20261227T1103-8440a39)
- MAE realizado (7 dias): 259 MW · naive sazonal: 1228 MW · referência do backtest: 168 MW
- erro face ao naive sazonal: 21 % (no backtest do campeão: 42 %)
- cobertura realizada do intervalo a 80 % (calibrado, 336 h): 51 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'populacao__temperature_2m' (PSI 0.59)

### ⚠️ eolica (modelo 20261227T1104-8440a39)
- MAE realizado (7 dias): 395 MW · naive sazonal: 1728 MW · referência do backtest: 252 MW
- erro face ao naive sazonal: 23 % (no backtest do campeão: 16 %)
- cobertura realizada do intervalo a 80 % (calibrado, 336 h): 69 %
- degradação: MAE 395 MW = 1.57× a referência (252) e o erro passou de 16 % para 23 % do naive sazonal

### ✅ solar (modelo 20261227T1104-8440a39)
- MAE realizado (7 dias): 95 MW · naive sazonal: 399 MW · referência do backtest: 76 MW
- erro face ao naive sazonal: 24 % (no backtest do campeão: 35 %)
- cobertura realizada do intervalo a 80 % (calibrado, 336 h): 73 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'sol__temperature_2m' (PSI 0.44)

O retreino foi pedido automaticamente.