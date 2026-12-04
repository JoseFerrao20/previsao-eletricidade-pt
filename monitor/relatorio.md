Relatório do monitor (2026-12-04T01:20:29+00:00)

Emissão: a previsão de 2026-12-04 saiu 1.3 h depois da meia-noite; nas últimas 7 origens, mediana 7.8 h e máximo 16.4 h.

### ✅ consumo (modelo 20261129T1249-0573709)
- MAE realizado (7 dias): 192 MW · naive sazonal: 280 MW · referência do backtest: 154 MW
- cobertura realizada do intervalo a 80 %: 74 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'populacao__temperature_2m' (PSI 0.56)
- aviso: meteorologia invulgar para a época: 'populacao__cloud_cover' (PSI 0.35)

### ✅ eolica (modelo 20261129T1250-0573709)
- MAE realizado (7 dias): 181 MW · naive sazonal: 1636 MW · referência do backtest: 317 MW
- cobertura realizada do intervalo a 80 %: 83 %
- sem sinais de degradação
- aviso: meteorologia invulgar para a época: 'vento__wind_speed_100m' (PSI 1.19)

### ⚠️ solar (modelo 20261129T1250-0573709)
- MAE realizado (7 dias): 152 MW · naive sazonal: 165 MW · referência do backtest: 102 MW
- cobertura realizada do intervalo a 80 %: 73 %
- degradação: MAE 152 MW = 1.49× a referência (102)
- aviso: meteorologia invulgar para a época: 'sol__cloud_cover' (PSI 0.39)
- aviso: meteorologia invulgar para a época: 'sol__temperature_2m' (PSI 0.54)

O retreino foi pedido automaticamente.