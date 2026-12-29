Relatório do monitor (2026-12-29T03:54:01+00:00)

Emissão: a previsão de 2026-12-29 saiu 3.9 h depois da meia-noite; nas últimas 7 origens, mediana 2.9 h e máximo 3.9 h.

### ✅ consumo (modelo 20261227T1103-8440a39)
- MAE realizado (7 dias): 267 MW · naive sazonal: 1205 MW · referência do backtest: 168 MW
- erro face ao naive sazonal: 22 % (no backtest do campeão: 42 %)
- cobertura realizada do intervalo a 80 % (calibrado, 336 h): 50 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'populacao__temperature_2m' (PSI 0.61)

### ⚠️ eolica (modelo 20261227T1104-8440a39)
- MAE realizado (7 dias): 409 MW · naive sazonal: 1701 MW · referência do backtest: 252 MW
- erro face ao naive sazonal: 24 % (no backtest do campeão: 16 %)
- cobertura realizada do intervalo a 80 % (calibrado, 336 h): 70 %
- degradação: MAE 409 MW = 1.62× a referência (252) e o erro passou de 16 % para 24 % do naive sazonal
- aviso: meteorologia invulgar para a época: 'vento__wind_speed_100m' (PSI 0.27)

### ✅ solar (modelo 20261227T1104-8440a39)
- MAE realizado (7 dias): 98 MW · naive sazonal: 391 MW · referência do backtest: 76 MW
- erro face ao naive sazonal: 25 % (no backtest do campeão: 35 %)
- cobertura realizada do intervalo a 80 % (calibrado, 336 h): 74 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'sol__temperature_2m' (PSI 0.41)

Retreino não pedido: último treino de eolica há 2 dia(s) (mínimo 3 dias entre retreinos por alerta).