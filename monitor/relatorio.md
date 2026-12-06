Relatório do monitor (2026-12-06T07:53:28+00:00)

Emissão: a previsão de 2026-12-06 saiu 7.9 h depois da meia-noite; nas últimas 7 origens, mediana 7.9 h e máximo 16.4 h.

### ⚠️ consumo (modelo 20261205T1508-4652399)
- MAE realizado (7 dias): 189 MW · naive sazonal: 310 MW · referência do backtest: 134 MW
- cobertura realizada do intervalo a 80 %: 70 %
- degradação: MAE 189 MW = 1.41× a referência (134)
- aviso: meteorologia invulgar para a época: 'populacao__temperature_2m' (PSI 0.96)

### ✅ eolica (modelo 20261205T1509-4652399)
- MAE realizado (7 dias): 141 MW · naive sazonal: 1088 MW · referência do backtest: 358 MW
- cobertura realizada do intervalo a 80 %: 88 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'vento__wind_speed_100m' (PSI 1.16)

### ⚠️ solar (modelo 20261205T1509-4652399)
- MAE realizado (7 dias): 142 MW · naive sazonal: 172 MW · referência do backtest: 91 MW
- cobertura realizada do intervalo a 80 %: 71 %
- degradação: MAE 142 MW = 1.55× a referência (91)
- aviso: meteorologia invulgar para a época: 'sol__cloud_cover' (PSI 0.27)
- aviso: meteorologia invulgar para a época: 'sol__temperature_2m' (PSI 0.73)

O retreino foi pedido automaticamente.