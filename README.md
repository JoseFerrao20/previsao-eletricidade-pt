# Previsão da eletricidade em Portugal

Previsão do **consumo** e da **produção eólica e solar** de Portugal continental
para as próximas **24 a 48 horas**, com dados públicos do
[REN Data Hub](https://datahub.ren.pt/), previsões meteorológicas do
[Open-Meteo](https://open-meteo.com/) e o calendário de feriados portugueses.

O objetivo não é só treinar um modelo: é medir, com honestidade, **se ele bate
modelos simples**, e mantê-lo vivo em produção (treino agendado, registo de
modelos, vigilância de drift e da degradação do erro, retreino automático).

> **Painel ao vivo:** <https://joseferrao20.github.io/previsao-eletricidade-pt/>
> (atualizado todos os dias). Todos os números deste README vêm de dados reais
> da REN, processados pelos workflows; nenhum foi escrito à mão.

---

## 1. O problema

A REN, operador da rede de transporte, publica o diagrama de carga a cada 15
minutos: consumo e produção por fonte. Prever estas séries com um a dois dias de
antecedência é útil para quem planeia produção, armazenamento, compras no
mercado diário ou consumo flexível.

| Alvo            | Série REN (15 min, MW)   | Principais fatores               |
|-----------------|--------------------------|----------------------------------|
| `consumo`       | Consumo                  | hora, dia da semana, feriados, temperatura |
| `eolica`        | Eólica                   | vento a 100 m (previsto)         |
| `solar`         | Solar                    | radiação e nebulosidade (previstas), hora solar |

**Formulação.** Todos os dias, à meia-noite (hora de Lisboa), é emitida uma
previsão horária para o dia D e o dia D+1 (horizontes de 1 a 48 h), usando só a
informação disponível nesse momento: valores reais até ao fim de D-1 e
previsões meteorológicas já publicadas antes de D.

## 2. Fontes de dados (verificadas)

| Fonte | Endpoint | Notas |
|-------|----------|-------|
| REN Data Hub | `GET https://servicebus.ren.pt/datahubapi/electricity/ElectricityProductionBreakdownDaily?date=AAAA-MM-DD&culture=pt-PT` | Pública, sem autenticação. JSON tipo Highcharts: `xAxis.categories` (96 intervalos de 15 min) e `series[{name, data}]` em MW. Um pedido por dia. |
| Open-Meteo *Previous Runs* | `GET https://previous-runs-api.open-meteo.com/v1/forecast` com `<variável>_previous_dayN` | Previsões **tal como eram conhecidas N dias antes**. A mesma API serve o treino, o backtest e a produção, por isso o modelo nunca vê meteorologia melhor do que a que teria. Variáveis: temperatura, vento a 100 m, radiação, nebulosidade, em 24 pontos (população, serras com parques eólicos, zonas fotovoltaicas). |
| Feriados | biblioteca [`holidays`](https://pypi.org/project/holidays/) (`PT`) | Regras locais, sem dependência de rede. |

Os endpoints foram confirmados em código público de vários projetos
independentes que usam a mesma API. O formato exato das séries (nomes em
`pt-PT`, mudanças de hora) é validado na ingestão, que falha explicitamente
quando algo não bate certo, em vez de adivinhar (ver `docs/PLANO.md`).

## 3. Arquitetura

```mermaid
flowchart LR
    subgraph Fontes
        REN[REN Data Hub<br/>15 min, MW]
        OM[Open-Meteo<br/>previsões]
        FER[Feriados PT<br/>holidays]
    end

    subgraph Pipeline["Pipeline (GitHub Actions, diário)"]
        ING[Ingestão incremental<br/>JSON bruto + Parquet]
        FEAT[Features<br/>calendário, lags, meteo]
        PRED[Previsão 48 h<br/>modelo campeão]
    end

    subgraph MLOps["MLOps"]
        TRAIN[Treino + backtest<br/>semana a semana]
        REG[(Registo de modelos<br/>campeão / candidatos)]
        MON[Vigilância<br/>erro realizado + drift]
        ALERT[Alerta<br/>issue no GitHub]
    end

    DASH[Painel estático<br/>GitHub Pages]

    REN --> ING
    OM --> ING
    ING --> FEAT
    FER --> FEAT
    FEAT --> PRED
    FEAT --> TRAIN
    TRAIN -->|promove se bater o campeão| REG
    REG --> PRED
    PRED --> MON
    ING --> MON
    MON -->|degradação ou drift| ALERT
    MON -->|dispara| TRAIN
    PRED --> DASH
    MON --> DASH
```

## 4. Avaliação honesta

- **Backtest semana a semana** (*rolling origin*): para cada semana de teste, o
  modelo é treinado só com dados anteriores e prevê cada dia dessa semana com a
  mesma regra de emissão usada em produção.
- **Modelos de referência**, avaliados nas mesmas origens e horizontes:
  - *naive sazonal*: o valor à mesma hora, 7 dias antes;
  - *média da semana anterior*: média da mesma hora nos 7 dias antes da emissão;
  - *persistência diária*: o valor à mesma hora no último dia conhecido.
- **Métricas:** MAE (MW), MAPE e sMAPE (%), por alvo e por horizonte
  (D vs. D+1). No solar, o MAPE e o sMAPE são calculados só nas horas com
  produção acima de 100 MW: perto de zero, ambos explodem (no sMAPE, cada hora
  noturna com 1 MW previsto vale 200 %). A tabela indica-o.
- **Skill** face ao naive sazonal: `1 - MAE_modelo / MAE_naive_sazonal`. Como o
  naive nem sempre é a referência mais forte, a leitura abaixo compara também
  com o melhor modelo simples de cada alvo.

### Resultados

A tabela entre os marcadores é escrita por
`eletricidade backtest --atualizar-readme` (workflow `retreino`, todos os
domingos), por isso pode ter números mais recentes do que a análise que se lhe
segue.

<!-- RESULTADOS:INICIO -->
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
<!-- RESULTADOS:FIM -->

**Leitura** (backtest de 2026-11-09, já com as melhorias da secção seguinte:
52 semanas, de novembro de 2025 a novembro de 2026, 8728 previsões por alvo e
horizonte):

| Alvo | MAE LightGBM, D / D+1 | Melhor modelo simples (MAE) | Skill vs. melhor simples |
|------|----------------------:|-----------------------------|-------------------------:|
| consumo | 194 / 220 MW | naive sazonal (351) | +41 % |
| eolica | 325 / 386 MW | média da semana anterior (854) | +58 % |
| solar | 113 / 127 MW | média da semana anterior (175) | +31 % |

Evolução do MAE total (mesmas 52 semanas): consumo 230 → 207 MW, eólica 542 →
355 MW, solar 132 → 120 MW. As experiências que explicam cada salto estão mais
abaixo.

- **Consumo:** MAPE de 3,3 % num ano inteiro. O naive sazonal é a referência
  mais forte, porque já capta o padrão semanal; a persistência (D-1) é a pior,
  sobretudo em D+1 (679 MW), porque ignora o fim de semana.
- **Eólica:** o vento previsto é informação que nenhum modelo simples tem, e é
  onde o modelo mais ganha. O MAPE (~55 %) é enganador: há muitas horas com
  pouca produção, onde o erro relativo explode. Para a eólica, o MAE é a
  métrica que conta.
- **Solar:** MAPE de 21 % com o inverno incluído: os dias de inverno produzem
  pouco, e o erro relativo pesa mais.
- De D para D+1 o erro sobe 12 a 19 %, coerente com a meteorologia mais antiga
  (previsão feita 3 dias antes em vez de 2).

### Onde o modelo ganha

<!-- ANALISE:INICIO -->
MAE (MW) por segmento nas mesmas 52 semanas, horizontes D e D+1 agregados. *Melhor simples* é a melhor das três referências **dentro de cada segmento**, escolhida depois de ver o resultado (comparação deliberadamente exigente). A meteorologia é a prevista na emissão, por isso os segmentos são conhecidos de antemão.

**consumo**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 260 | 533 | 533 (naive) | +51% |
| Estação | primavera | 4 400 | 142 | 311 | 311 (naive) | +54% |
| Estação | verão | 4 416 | 158 | 327 | 327 (naive) | +52% |
| Estação | outono | 4 368 | 151 | 268 | 268 (naive) | +44% |
| Tipo de dia | dia útil | 11 848 | 176 | 359 | 359 (naive) | +51% |
| Tipo de dia | fim de semana | 4 796 | 175 | 307 | 307 (naive) | +43% |
| Tipo de dia | feriado | 620 | 206 | 730 | 727 (persist.) | +72% |
| Tipo de dia | ponte | 192 | 221 | 381 | 274 (média sem.) | +19% |
| Temperatura prevista | < 10 °C | 1 690 | 201 | 414 | 414 (naive) | +51% |
| Temperatura prevista | 10–20 °C | 10 903 | 175 | 346 | 346 (naive) | +49% |
| Temperatura prevista | 20–28 °C | 4 329 | 165 | 342 | 342 (naive) | +52% |
| Temperatura prevista | ≥ 28 °C | 534 | 239 | 572 | 572 (naive) | +58% |
| Dias dos lags | normal | 14 941 | 165 | 306 | 306 (naive) | +46% |
| Dias dos lags | depois de dia baixo | 1 415 | 281 | 657 | 657 (naive) | +57% |
| Dias dos lags | o próprio dia é baixo | 1 100 | 208 | 688 | 631 (média sem.) | +67% |

**eolica**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 317 | 1549 | 1094 (média sem.) | +71% |
| Estação | primavera | 4 400 | 274 | 1135 | 853 (média sem.) | +68% |
| Estação | verão | 4 416 | 199 | 690 | 557 (média sem.) | +64% |
| Estação | outono | 4 368 | 248 | 1146 | 900 (média sem.) | +72% |
| Tipo de dia | dia útil | 11 848 | 256 | 1094 | 823 (média sem.) | +69% |
| Tipo de dia | fim de semana | 4 796 | 278 | 1183 | 888 (persist.) | +69% |
| Tipo de dia | feriado | 620 | 209 | 1176 | 752 (persist.) | +72% |
| Tipo de dia | ponte | 192 | 130 | 1542 | 1105 (persist.) | +88% |
| Vento previsto a 100 m | < 4 m/s | 8 924 | 193 | 956 | 697 (persist.) | +72% |
| Vento previsto a 100 m | 4–8 m/s | 6 423 | 312 | 1112 | 787 (média sem.) | +60% |
| Vento previsto a 100 m | 8–12 m/s | 1 589 | 385 | 1784 | 1425 (média sem.) | +73% |
| Vento previsto a 100 m | ≥ 12 m/s | 520 | 335 | 2226 | 1273 (persist.) | +74% |
| Dias dos lags | normal | 14 941 | 260 | 1103 | 833 (média sem.) | +69% |
| Dias dos lags | depois de dia baixo | 1 415 | 278 | 1180 | 895 (média sem.) | +69% |
| Dias dos lags | o próprio dia é baixo | 1 100 | 215 | 1374 | 932 (persist.) | +77% |

**solar**

| Segmento | | Previsões | LightGBM | Naive sazonal | Melhor simples | Skill vs. melhor |
|---|---|---:|---:|---:|---:|---:|
| Estação | inverno | 4 272 | 76 | 224 | 150 (persist.) | +49% |
| Estação | primavera | 4 400 | 123 | 222 | 177 (média sem.) | +30% |
| Estação | verão | 4 416 | 141 | 219 | 190 (média sem.) | +26% |
| Estação | outono | 4 368 | 114 | 225 | 175 (média sem.) | +34% |
| Tipo de dia | dia útil | 11 848 | 112 | 229 | 177 (média sem.) | +37% |
| Tipo de dia | fim de semana | 4 796 | 120 | 209 | 173 (média sem.) | +30% |
| Tipo de dia | feriado | 620 | 118 | 213 | 165 (média sem.) | +28% |
| Tipo de dia | ponte | 192 | 75 | 198 | 157 (persist.) | +52% |
| Nebulosidade prevista (horas de sol) | < 20 % | 2 400 | 239 | 419 | 325 (persist.) | +26% |
| Nebulosidade prevista (horas de sol) | 20–60 % | 2 366 | 241 | 409 | 337 (média sem.) | +29% |
| Nebulosidade prevista (horas de sol) | ≥ 60 % | 3 117 | 237 | 530 | 400 (média sem.) | +41% |
| Dias dos lags | normal | 14 941 | 115 | 226 | 177 (média sem.) | +35% |
| Dias dos lags | depois de dia baixo | 1 415 | 107 | 177 | 161 (média sem.) | +34% |
| Dias dos lags | o próprio dia é baixo | 1 100 | 107 | 228 | 157 (persist.) | +32% |
<!-- ANALISE:FIM -->

**O que a primeira análise mostrou** (backtest de 2026-11-05, antes das experiências seguintes; a tabela acima já é a atual):

- **Feriados:** é onde o consumo mais ganha (+69 %: 217 vs. 689 MW). O naive
  usa o mesmo dia da semana anterior, que foi dia útil; o modelo sabe que é
  feriado. As pontes são poucas (144 previsões, cerca de 3 dias), por isso o
  +17 % aí vale pouco como evidência.
- **Inverno e frio:** é a época mais difícil para o consumo (MAE 355 MW, contra
  180 a 205 MW nas outras estações). Abaixo de 10 °C previstos o ganho cai
  para +25 %, e acima de 28 °C sobe para +45 %. O aquecimento parece mais
  difícil de prever do que o arrefecimento. É o primeiro sítio onde procurar
  melhorias.
- **Eólica:** ganha entre +31 % e +42 % em todas as estações, e mais (+60 % a
  +68 %) quando o vento previsto é forte, onde as referências falham mais. Nos
  feriados o ganho é só de +12 %, com uma amostra curta (cerca de 13 dias).
- **Solar:** a hipótese anterior (o modelo só ajudaria com nuvens) **não se
  confirma**. O ganho é parecido com céu limpo (+27 %) e muito nublado
  (+25 %), e é menor com nuvens parciais (+18 %), que são o caso mais difícil.
  Por estação, ganha mais no inverno (+31 %) do que na primavera e no verão
  (+19 a 21 %).
- **Vento fraco nos pontos (resolvido):** em 60 % das horas, o vento previsto
  nos 3 pontos iniciais ficava abaixo de 4 m/s a 100 m. Isto apontava para
  pontos mal escolhidos. A experiência seguinte confirmou-o.

#### Experiência: pontos meteorológicos onde está a produção

Antes havia 3 pontos de vento e 3 de sol, e o modelo via só a média de cada
grupo. Agora há 12 pontos nas serras onde se concentram os parques eólicos
(Caramulo, Freita, Montemuro, Alvão, Barroso, Arga, Guarda, Gardunha, Lousã,
Candeeiros, Oeste, Monchique) e 10 nas zonas fotovoltaicas (incluindo Lisboa e
Porto, pela produção em telhados). O LightGBM recebe a série de cada ponto e
aprende o peso de cada um com os dados de treino de cada semana do backtest:
nenhum valor de potência instalada é imposto. A eólica recebe também um proxy de
potência, a média por ponto de min(v, 13 m/s)³: a curva de potência não é
linear, e a média dos cubos não é o cubo da média.

Mesmas 52 semanas, mesmas horas (workflow `avaliar`, `main` contra o branch):

| Alvo | MAE antes | MAE depois | Variação |
|---|---:|---:|---:|
| eolica | 542 MW | 355 MW | **−34 %** |
| solar | 132 MW | 120 MW | −9 % |
| consumo | 230 MW | 230 MW | 0 % (não mudou nada para o consumo) |

Porque é que o vento previsto é tão fraco mesmo nas serras (mediana de 3 a 4 m/s
no Caramulo, na Freita e no Alvão)? A explicação mais provável é a resolução do
modelo meteorológico: cada célula da grelha mistura vales e cumeadas, e as
cumeadas, onde estão os aerogeradores, ficam suavizadas. O nível absoluto sai
baixo, mas as variações continuam informativas, e o modelo aprende a escala. É
coerente com o ganho de 34 %.

#### Experiência: frio e inércia térmica no consumo

A análise por segmento apontava o inverno e o frio como o ponto fraco do
consumo. Juntaram-se features de temperatura ao nível do dia, todas conhecidas na
emissão:
- mínima, máxima e média previstas do dia alvo;
- graus-dia de aquecimento (base 16 °C) e de arrefecimento (base 22 °C);
- inércia térmica: média e graus-dia de aquecimento dos 3 dias anteriores, da
  corrida mais antiga do arquivo para esses dias. Um teste garante que a inércia não usa a previsão do
  próprio dia alvo.

Mesmas 52 semanas e mesmas horas:

| Consumo | MAE antes | MAE depois | Variação |
|---|---:|---:|---:|
| Total | 230 MW | 207 MW | **−10 %** |
| Inverno | 355 MW | 324 MW | −9 % |
| Abaixo de 10 °C | 299 MW | 274 MW | −8 % |
| Acima de 28 °C | 314 MW | 276 MW | −12 % |
| Fim de semana | 240 MW | 202 MW | −16 % |
| Feriados (620 previsões) | 217 MW | 226 MW | +4 % |

Melhora em todas as estações e faixas de temperatura. O inverno continua a ser a
época mais difícil. Nos feriados e nas pontes piora ligeiramente, mas as
amostras são pequenas.

#### Experiência: meteorologia mais fresca

A regra inicial era deliberadamente conservadora: D usava a previsão feita 2
dias antes e D+1 a de 3 dias antes, em todas as horas. A documentação do
Open-Meteo diz que `previous_dayN` é o valor previsto N × 24 h antes da hora
válida. Isso permite saber, hora a hora, que corridas já estavam publicadas à
meia-noite de emissão T0. A regra nova usa, para cada hora t, o menor N com
t − 24·N h + 8 h ≤ T0. As horas 0 a 16 de D passam a usar a previsão de 1 dia
antes, e as de D+1 a de 2 dias antes; as restantes ficam como estavam.

Um teste percorre todas as horas, incluindo os dias de mudança de hora, e
verifica que nenhuma usa uma corrida publicada depois da emissão. Como
verificação, a regra antiga correu no mesmo branch e reproduziu exatamente os
números do `main` (207 / 355 / 120 MW): a nova descarga não mudou mais nada.

Mesmas 52 semanas e mesmas horas:

| Alvo | MAE antes | MAE depois | Variação |
|---|---:|---:|---:|
| eolica | 355 MW | 310 MW | **−13 %** |
| solar | 120 MW | 112 MW | −7 % |
| consumo | 207 MW | 201 MW | −3 % |

A eólica é a que mais ganha, porque depende quase só do vento previsto.

#### Experiência: hiperparâmetros afinados sem ver o teste

Procura aleatória (16 configurações por alvo; a configuração atual é sempre uma
delas). Os parâmetros foram escolhidos só com 8 semanas de validação
anteriores às 52 de teste (maio a outubro de 2025), cada uma treinada só com o
seu passado (`eletricidade afinar`). Regra fixada antes de ver o teste: só se
adota uma alteração com ganho de pelo menos 1 % na validação.

| Alvo | Validação | Teste (52 semanas) |
|---|---:|---:|
| consumo | −2,7 % | 201 → 195 MW (**−3 %**) |
| eolica | −2,0 % | 310 → 301 MW (**−3 %**) |
| solar | −0,6 % (não adotado) | 112 MW (igual) |

Os ganhos de teste confirmam os de validação. Custo: na eólica, os modelos de
quantis ficaram com menos árvores, e o intervalo calibrado alargou de 887 para
958 MW (D), com cobertura parecida. Os parâmetros estão versionados em
`src/eletricidade/hiperparametros.json`.

#### Experiência: vários modelos meteorológicos

Além do modelo de omissão do Open-Meteo, a meteorologia passa a vir também do
ECMWF (IFS 0,25°), do GFS e do ICON:
- cada modelo só é pedido para a variável que interessa a cada grupo de pontos
  (vento a 100 m, radiação, temperatura), para não multiplicar a carga sobre a
  API;
- o modelo recebe a média do grupo por modelo e a **dispersão entre modelos**,
  uma medida direta da incerteza meteorológica;
- antes de escrever código, confirmou-se num runner (workflow
  `diagnostico-rede`) o formato da resposta e o início do arquivo de cada
  modelo: completo desde março de 2024. A Météo-France ficou de fora, porque
  não tem previsão a 2 dias.

Mesmas 52 semanas e mesmas horas:

| Alvo | MAE antes | MAE depois | Variação |
|---|---:|---:|---:|
| eolica | 301 MW | 262 MW | **−13 %** |
| solar | 112 MW | 111 MW | −1 % |
| consumo | 195 MW | 195 MW | 0 % |

Os intervalos da eólica também ficaram mais estreitos (958 → 888 MW em D), com a
mesma cobertura. A primeira ingestão dos três modelos demora cerca de 1 h.

#### Experiência: calendário alargado no consumo

Até aqui, o modelo de consumo só sabia se o dia era feriado, ponte ou fim de
semana. Passou a receber também (`src/eletricidade/calendario.py`, só no
consumo):
- dias até ao próximo feriado e desde o último (limitados a 7), porque a
  semana à volta de um feriado já consome de forma diferente;
- período de Natal (24/12 a 1/1) e as vésperas de Natal e de Ano Novo;
- Santo António (13/6) e São João (24/6), feriados municipais de Lisboa e do
  Porto, com peso nacional;
- Carnaval (terça-feira, 47 dias antes da Páscoa): não é feriado nacional, mas
  é tolerância em muitos sítios.

As férias escolares ficaram de fora, porque não foi possível confirmar aqui o
calendário oficial de cada ano.

Mesmas 52 semanas e mesmas horas (a eólica e o solar não mudam: 262 e 111 MW):

| Consumo, segmento | n | MAE antes | MAE depois | Variação |
|---|---:|---:|---:|---:|
| **Total** | 17456 | 195 MW | 184 MW | **−5,6 %** |
| dia útil | 11896 | 197 | 184 | −6,6 % |
| fim de semana | 4796 | 182 | 177 | −2,7 % |
| feriado | 620 | 232 | 220 | −4,9 % |
| ponte | 144 | 279 | 267 | −4,2 % |
| inverno | 4320 | 309 | 284 | −8,1 % |
| primavera | 4400 | 154 | 143 | −7,1 % |
| verão | 4416 | 162 | 156 | −3,3 % |
| outono | 4320 | 156 | 154 | −0,9 % |
| < 10 °C | 1712 | 262 | 230 | −12,0 % |
| ≥ 28 °C | 534 | 233 | 234 | +0,5 % |

O ganho não vem só dos dias especiais: os dias úteis melhoram tanto como os
feriados, sobretudo no inverno, onde estão o Natal e as semanas à volta dos
feriados de dezembro. Os segmentos de feriado e ponte continuam pequenos (só
um ano), por isso a variação neles deve ser lida com cautela; o critério de
adoção foi o MAE total.

#### Experiência: tipo de dia dos lags no consumo

Em dezembro de 2026 o consumo saiu do intervalo a 80 % em 30 % das horas, quase
sempre acima do P90. Com um backtest de 106 semanas (de dezembro de 2024 a
dezembro de 2026, três Dezembros), o viés mensal não mostra um problema estável
de dezembro: −97, +7 e +146 MW, conforme o ano. O que se repete são dois
padrões de calendário, vistos dia a dia:
- o modelo prevê **a mais** na véspera e no dia de Natal (24/12: −1213 MW em
  2024 e −615 MW em 2025);
- prevê **a menos** nos dias normais a seguir a feriados (15/12/2025, uma
  semana depois do 8/12: +489 MW; 2 e 3/1/2025: +728 e +833 MW; 5 a 7/1/2026:
  +281 a +623 MW).

O segundo é contaminação dos lags. A previsão parte do consumo de D-1, de D-7
e da média da semana anterior, e quando esses dias foram feriados os valores
vêm baixos sem o modelo saber porquê. A feature `dias_desde_feriado` não
chegava, porque está limitada a 7: "feriado há exatamente 7 dias" era igual a
"nenhum feriado". O consumo passou a receber o **tipo de dia de onde vem cada
lag** (`calendario.features_lags_consumo`, só datas):
- tipo do dia D-7 e do último dia conhecido: útil, fim de semana, feriado ou
  ponte, ou período de Natal (24/12 a 1/1);
- número de feriados, pontes e dias de Natal na semana da média.

O critério foi fixado no *commit* antes da avaliação: mesmo código com a opção
desligada e ligada (`ELETRICIDADE_LAGS_CALENDARIO`), 106 semanas, D e D+1. A
eólica e o solar não mudam.

| Consumo | Horas | MAE antes | MAE depois | Variação |
|---|---:|---:|---:|---:|
| **Total** | 35584 | 183 MW | 180 MW | **−1,6 %** |
| depois de dia baixo (D-7 ou D-1 feriado, ponte ou Natal) | 2903 | 289 | 276 | −4,5 % |
| normal | 30381 | 167 | 164 | −1,4 % |
| o próprio dia é feriado, ponte ou Natal | 2300 | 269 | 271 | +0,7 % |
| dezembro de 2026 (1 a 13, D) | 312 | 178 | 166 | −7,1 % |
| janeiro de 2026 (D) | 744 | 349 | 333 | −4,6 % |
| dezembro de 2025 (D) | 744 | 232 | 238 | +2,9 % |

Os três critérios passaram (total, dias depois de dia baixo e dias normais).
O Natal em si não melhora: a véspera e o dia de Natal continuam a ser
previstos a mais e até pioram um pouco. Com dois Natais no treino, há pouco de
onde aprender, e estas features não falam do próprio dia. O backtest passou a
escrever o viés mensal e o viés dia a dia de dezembro e janeiro
(`backtest_vies_mensal.csv`, `backtest_vies_dez_jan.csv`) e a separar os dias
"depois de dia baixo" na análise por segmento.

#### Experiência: peso do Natal no treino do consumo

Mesmo depois do passo anterior, o modelo continuava a prever a mais na véspera
e no dia de Natal (24/12/2025: −639 MW em D; 25/12/2025: −683 MW em D+1). Havia
duas razões:
- as features de Natal juntavam dias diferentes: a "véspera" juntava o 24/12,
  que tem consumo baixo, ao 31/12, que não tem, e o 25/12 é "feriado" como o
  1/1 e os outros feriados;
- as 72 horas de 24 a 26/12 são poucas entre milhares de linhas e quase não
  mexiam nas árvores.

Testaram-se duas variantes (`ELETRICIDADE_NATAL`):
- `dias`: uma feature nova, `dias_para_natal`, a distância em dias ao 25/12
  (de −10 a 10, ou seja de 15/12 a 4/1; fora disso, 99);
- `peso`: a mesma feature, mais peso 5 nas horas de 24, 25 e 26/12 no treino
  (no modelo central e nos quantis).

O critério foi fixado no *commit* antes da avaliação: mesmo código com
`ELETRICIDADE_NATAL=0`, `dias` e `peso`, 106 semanas até à semana de
7/12/2026, consumo em D e D+1. Para passar, uma variante tinha de:
1. descer o MAE em 24 a 26/12/2025 pelo menos 15 %;
2. não piorar o período de 15/12/2025 a 4/1/2026;
3. não piorar o MAE total mais de 0,5 %.

| Consumo | Antes | `dias` | `peso` |
|---|---:|---:|---:|
| **24 a 26/12/2025** (144 h) | 534 MW | 493 MW (−7,8 %) | **386 MW (−27,7 %)** |
| 15/12/2025 a 4/1/2026 | 292 | 277 (−5,2 %) | 267 (−8,8 %) |
| total, 106 semanas | 180,2 | 180,1 (−0,1 %) | 180,4 (+0,1 %) |
| viés em 24/12/2025 (D / D+1) | −639 / −736 | −564 / −662 | −392 / −446 |
| viés em 25/12/2025 (D / D+1) | −427 / −683 | −324 / −635 | −235 / −458 |
| viés em 31/12/2025 (D / D+1) | −110 / −83 | −116 / −110 | +12 / +21 |

Só a variante `peso` passou os três critérios, por isso é a adotada. A
feature sozinha ajuda pouco, porque com peso 1 as árvores quase não a usam.
Com peso, o 24 e o 25/12 continuam a ser previstos a mais, mas cerca de
40 % menos. A eólica e o solar não mudam, e a cobertura dos intervalos do
consumo fica igual (78,6 % / 78,4 %, antes 78,7 % / 78,8 %).

Este resultado tem três limites:
- assenta num único Natal: o histórico começa em 2024, por isso o modelo do
  Natal de 2024 não tinha nenhum Natal no treino (a feature é constante e os
  pesos não se aplicam). A pequena diferença que aparece nesse ano
  (1097 → 1049 MW) é ruído da amostragem de colunas do LightGBM, e dá uma
  ideia da variação que uma coluna nova provoca por si só;
- o modelo de produção para o Natal de 2026 treina com dois Natais, o que a
  avaliação não consegue reproduzir;
- o 2/1/2026 (ponte do Ano Novo) continua previsto a mais, cerca de −400 MW,
  porque esta alteração não lhe toca.

**Resultado real no Natal de 2026.** As previsões de 24 a 26/12/2026 foram
emitidas pelo modelo `20261220T1001-8440a39`, o primeiro treinado com esta
alteração e com dois Natais. O valor real de cada hora é a persistência da
emissão do dia seguinte (o consumo do dia anterior, à mesma hora), e os MAE
batem certo com os do monitor.

| Consumo (D / D+1) | Real (média) | Viés real 2026 | Viés no backtest de 2025, com peso | MAE real | MAE do naive sazonal |
|---|---:|---:|---:|---:|---:|
| 24/12 | 5981 MW | −384 / −452 | −392 / −446 | 409 / 476 | 1985 |
| 25/12 | 5264 MW | −301 / −478 | −235 / −458 | 336 / 489 | 2410 |
| 26/12 | 5856 MW | −136 / −218 | −1 / −147 | 164 / 253 | 966 |

Em produção, o erro ficou muito perto do que o backtest indicava: 6 a 9 %
do consumo, contra 4 a 5 vezes mais no naive sazonal. Não há contrafactual,
porque ninguém correu o modelo antigo em paralelo. Ficaram dois problemas à
volta do Natal:
- os dias vizinhos: 22 e 23/12 previstos a mais (−230 a −275 MW) e 28 a
  30/12 previstos a menos (+120 a +210 MW);
- os intervalos estreitos de mais: de 22 a 26/12 só 20 a 60 % das horas
  ficaram dentro do intervalo a 80 %.

O passo seguinte trata destes dois problemas.

#### Experiência: intervalos do consumo nos dias especiais

A calibração dos intervalos é feita por hora do dia, com as 12 semanas
anteriores, e trata um feriado como qualquer outro dia. Os feriados, as
pontes e o Natal erram mais do que os dias normais, por isso o intervalo
fica estreito nesses dias e largo de mais nos restantes.

Com `ELETRICIDADE_CALIBRACAO_ESPECIAIS=1`, os dias especiais do consumo passam
a ter um deslocamento próprio (`intervalos.py`). São dias especiais os
feriados nacionais, as pontes e a janela do Natal, de 15/12 a 4/1. São poucos
para terem um deslocamento por hora, por isso juntam-se todas as horas e
todas as semanas anteriores. Numa janela de 12 semanas quase não há feriados.
Os deslocamentos por hora passam a vir só dos dias normais. Enquanto não
houver pelo menos 200 horas especiais no passado, esses dias usam a hora,
como antes.

O critério foi fixado no *commit* antes da avaliação: 108 semanas até à
semana de 21/12/2026, consumo, D e D+1. Para passar, era preciso que:
1. a cobertura nos dias especiais fosse pelo menos 75 %;
2. a cobertura nos dias normais ficasse entre 77 % e 83 %;
3. a cobertura total não descesse.

| Consumo, intervalo calibrado (D / D+1) | Horas | Antes | Depois | Largura antes → depois |
|---|---:|---:|---:|---:|
| **dias especiais** | 1632 | 71,9 % / 71,9 % | **88,5 % / 88,4 %** | 766 / 824 → 1164 / 1285 MW |
| Natal de 2025 (15/12 a 4/1) | 504 | 71,4 % / 73,0 % | 93,5 % / 93,7 % | 762 / 832 → 1210 / 1342 MW |
| Natal de 2026 (15 a 28/12) | 312 / 336 | 62,8 % / 61,9 % | 84,9 % / 81,0 % | 708 / 759 → 994 / 1096 MW |
| dias normais | 15838 | 78,9 % / 78,7 % | 77,5 % / 77,6 % | 580 / 656 → 557 / 628 MW |
| total | — | 78,3 % / 78,1 % | 78,5 % / 78,6 % | — |

Os três critérios passaram e a calibração dos dias especiais fica ligada. A
previsão central não muda (o MAE é o mesmo). Há dois limites:
- **Os dias especiais passaram do alvo.** Ficaram com 88 % de cobertura, em
  vez de 80 %, porque a janela do Natal de 2024 (com erros de mais de 1000 MW,
  de um modelo sem nenhum Natal no treino) pesa no histórico. O critério não
  tinha limite superior. Em produção, a tabela vem do backtest de 52 semanas
  do retreino, que já não inclui o Natal de 2024, por isso o deslocamento
  deve ser mais estreito. O monitor mede a cobertura realizada; se os dias
  especiais continuarem muito acima dos 80 %, separar o Natal dos restantes
  feriados é o passo seguinte.
- **O Natal de 2024 piorou** (55 % → 47 % em D) porque ainda não havia
  passado especial suficiente para calibrar. Isto só acontece no arranque
  do backtest e não se repete em produção.

#### Experiência sem ganho: peso do Natal alargado aos dias vizinhos

O peso do passo 13 (5 vezes, só em 24 a 26/12) não corrige os dias à volta:
em 2026, o 22 e o 23/12 foram previstos a mais e o 28 a 30/12 a menos. Na
mesma avaliação, com o critério fixado antes, testou-se o peso em 22/12 a
2/1 (`janela`) e em 15/12 a 4/1 (`larga`). Para passar, era preciso que o
MAE de 22/12 a 2/1 descesse pelo menos 5 %, que o MAE de 24 a 26/12 não
piorasse mais de 5 % e que o MAE total não piorasse mais de 0,5 %.

| Consumo | Peso em 24 a 26/12 (atual) | `janela` | `larga` |
|---|---:|---:|---:|
| 22/12 a 2/1 (2025/26 e 2026 até 28/12) | 258 MW | 269 (+4,3 %) | 266 (+3,3 %) |
| 24 a 26/12 (2025 e 2026) | 383 | 424 (+10,9 %) | 407 (+6,4 %) |
| total, 108 semanas | 181,5 | 184,4 (+1,6 %) | 184,8 (+1,8 %) |
| 22 e 23/12 (2025 e 2026) | 246 | 219 | 220 |

As duas variantes falharam os três critérios. Só o 22 e o 23/12 melhoram;
todo o resto piora, incluindo o MAE total, porque doze dias com peso 5 por
ano puxam o modelo para o Natal à custa do resto do ano. O código ficou no
branch `passo14-janela-natal`.

#### Experiência sem ganho: prever em fração da potência instalada

Hipótese: a potência solar e eólica cresce, por isso um modelo treinado no
passado subestima o futuro. Era também a explicação provável para os ~40 % de
horas de solar acima do P90 antes da calibração. Experiência: a eólica e o solar
passaram a ser previstos como fração de um proxy da potência instalada (o
máximo horário dos 90 dias anteriores), com peso igual a esse proxy para a perda
continuar a ser o MAE em MW.

| Alvo | MAE antes | MAE depois | Solar acima do P90 (sem calibrar) |
|---|---:|---:|---:|
| eolica | 310 MW | 309 MW | — |
| solar | 112 MW | 113 MW | 41 % → 40 % |

Sem ganho, e o desvio dos quantis ficou igual: a hipótese não explica o
problema. A explicação mais provável passa a ser as horas noturnas e de
alvorada, em que a produção real é de poucos MW e o P90 é 0. A calibração por
hora já corrige isso. O código não entrou no `main` (ficou no branch
`passo6-alvo-normalizado`): acrescentava complexidade sem benefício.

### Intervalos de previsão

Além do valor central, cada previsão traz um intervalo a 80 % (P10–P90): um
LightGBM com perda quantílica para cada limite. Os quantis sozinhos ficaram
**estreitos de mais** no backtest real: o valor real caía dentro em 63–70 % das
horas, e no solar em ~53 %, com 40 % das horas acima do P90, porque a potência
instalada cresce e o passado subestima o futuro. A correção é uma calibração
conformal (CQR assimétrico):
- cada limite é deslocado pelo quantil 90 % dos erros fora da amostra das 12
  semanas anteriores;
- o deslocamento é calculado por alvo, horizonte e hora do dia;
- no backtest, cada semana é calibrada só com as semanas anteriores; em
  produção, com as 12 mais recentes do último backtest
  (`backtest_calibracao_intervalos.csv` no branch `estado`).

Até 16 de dezembro de 2026, a calibração só era aplicada no backtest: a função
de produção existia e tinha testes, mas o `prever` nunca a chamava. As
previsões emitidas levavam os quantis crus, e o monitor mostrava 55 % de
cobertura no consumo. Aplicada às previsões já emitidas entre 10 de novembro e
10 de dezembro, a calibração subia a cobertura do consumo de 64 % para 77 %
(eólica de 74 % para 77 %, solar de 77 % para 80 %). As previsões
passaram a ser calibradas na emissão e o monitor conta só as que foram
(coluna `intervalo_calibrado`).

Resultado na avaliação de 2026-11-09 (52 semanas, menos as 4 primeiras):

| Alvo | Cobertura sem calibrar | Cobertura calibrada | Largura (MW) | Largura do naive ± erros (cobertura) |
|---|---:|---:|---:|---:|
| consumo (D) | 66 % | 77 % | 645 | 1228 (81 %) |
| eolica (D) | 70 % | 78 % | 1007 | 4524 (87 %) |
| solar (D) | 54 % | 81 % | 370 | 783 (79 %) |

Com cobertura parecida, os intervalos do modelo têm entre um quarto e metade
da largura dos do naive. No consumo ficam ainda um pouco abaixo dos 80 %
nominais.

**Experiência sem ganho: calibração adaptativa (ACI).** A calibração estática
deixa o consumo em ~77 % de cobertura, abaixo dos 80 %. Testou-se a calibração
conformal adaptativa (Gibbs & Candès, 2021): o nível do quantil de cada lado é
corrigido semana a semana pela taxa de falhas da semana anterior, com o passo
(0,5) fixado à partida. Resultado (D, mesmas 52 semanas):

| Alvo | Cobertura estática → adaptativa | Pinball P10/P90 estática → adaptativa |
|---|---:|---:|
| consumo | 77,0 % → 75,2 % | 52/47 → 59/53 |
| eolica | 77,2 % → 79,9 % | 60/75 → 61/77 |
| solar | 81,4 % → 79,8 % | 29/25 → 31/25 |

Na eólica e no solar, a cobertura fica quase exatamente nos 80 %. No consumo,
que era o objetivo, piora, mesmo com intervalos mais largos. A explicação mais
provável é que os erros do consumo vêm em choques (vagas de frio, semanas com
feriados) que a semana anterior não antecipa, e a correção chega atrasada. A
pinball loss, a métrica que equilibra acertar e ser estreito, piora nos três
alvos. Ficou a calibração estática. Escolher a adaptativa só para a eólica e o
solar, depois de ver estes números, seria escolher pelo teste; o código ficou no
branch `passo9-calibracao-adaptativa`.

**Experiência sem ganho: calibração escalada, quantil exato e por tipo de dia
(dezembro de 2026).** O consumo ficava abaixo dos 80 % em produção. O backtest
passou a medir a cobertura por segmento, e testaram-se três variantes contra a
calibração atual. O critério de adoção foi fixado no *commit* antes de cada
avaliação (mesmas 52 semanas):
- **escalada** (CQR normalizado): o deslocamento é proporcional à largura crua
  do intervalo, que alarga nas horas que o modelo sabe serem difíceis;
- **quantil exato**: nível ⌈(n+1)·0,9⌉/n em vez de 0,9, a correção de amostra
  finita do conformal (com 84 erros por hora, o quantil 0,9 empírico dá ~78 %
  de cobertura esperada);
- **exato por tipo de dia** (conformal Mondrian): deslocamentos em separado
  para dias úteis e não úteis.

| Variante | Consumo D / D+1 | Eólica D | Solar D | Pinball média do consumo (MW) |
|---|---:|---:|---:|---:|
| Atual | 79,4 % / 78,8 % | 77,1 % | 80,6 % | 45,3 |
| Escalada | 79,2 % / 78,4 % | 77,5 % | 81,4 % | 45,6 |
| Quantil exato | 85,1 % / 84,9 % | 83,4 % | 84,9 % | 46,6 |
| Exato por tipo de dia | 88,4 % / 88,1 % | 87,2 % | 87,8 % | 49,6 |

Nenhuma passou. A escalada não mexe no consumo. As outras duas passam muito
além dos 80 %: os erros não são permutáveis entre semanas, e a correção de
amostra finita pesa mais do que a teoria previa.

O diagnóstico por segmento (calibração atual, consumo D / D+1) mostra que a
média de ~79 % esconde dois problemas que se compensam:

| Segmento | Cobertura | Observação |
|---|---:|---|
| dia útil | 82,5 % / 80,5 % | |
| fim de semana | 73,2 % / 76,3 % | |
| feriado | 69,7 % / 70,5 % | |
| ponte | 68,1 % / 52,8 % | só 72 horas |
| dezembro | 70,2 % / 67,9 % | 30 % das horas acima do P90 |
| janeiro | 66,9 % / 65,1 % | 31 % abaixo do P10 |
| junho | 65,7 % / 65,8 % | |
| março | 90,8 % / 91,3 % | |

- O tipo de dia é conhecido na emissão. A separação por tipo de dia equilibrou
  os dois grupos (dias úteis 87 %, fins de semana 91 %), mas com o quantil
  exato alarga tudo.
- O mês não: os desvios são de um lado só e vêm da previsão central (em
  dezembro o consumo real fica acima do previsto, em janeiro abaixo). Uma
  calibração que só vê as 12 semanas anteriores não os antecipa. O
  próximo passo é a previsão central nesses meses, medida pelo MAE, não os
  intervalos.

O código das três variantes e a tabela de cobertura por segmento ficaram no
branch `passo11-cobertura-consumo`.

<!-- INTERVALOS:INICIO -->
Intervalo de previsão a 80 % (quantis 10 % e 90 %) nas mesmas 52 semanas, menos as 4 primeiras (precisam de erros passados para calibrar). Um intervalo bem calibrado contém o valor real em ~80 % das horas, com ~10 % de cada lado; entre intervalos calibrados, o mais estreito é melhor (menor pinball). *Calibrado*: cada limite deslocado pelo quantil 90 % dos erros das 12 semanas anteriores, por alvo, horizonte e hora (calibração conformal).

| Alvo | Horizonte | Intervalo | Cobertura (nominal 80 %) | Abaixo / acima | Largura média (MW) | Pinball P10 / P90 (MW) |
|---|---|---|---:|---:|---:|---:|
| consumo | D | LightGBM (quantis, sem calibrar) | 65.6% | 15.1% / 19.3% | 427 | 44 / 42 |
| consumo | D | Naive ± erros passados | 83.8% | 8.5% / 7.7% | 1287 | 104 / 94 |
| consumo | D | **LightGBM calibrado** | 78.5% | 11.0% / 10.5% | 576 | 45 / 41 |
| consumo | D+1 | LightGBM (quantis, sem calibrar) | 62.8% | 16.8% / 20.3% | 455 | 50 / 49 |
| consumo | D+1 | Naive ± erros passados | 83.2% | 9.1% / 7.8% | 1280 | 106 / 95 |
| consumo | D+1 | **LightGBM calibrado** | 78.4% | 10.7% / 10.9% | 657 | 51 / 47 |
| eolica | D | LightGBM (quantis, sem calibrar) | 81.8% | 9.0% / 9.3% | 984 | 54 / 72 |
| eolica | D | Naive ± erros passados | 83.0% | 9.1% / 8.0% | 4171 | 279 / 281 |
| eolica | D | **LightGBM calibrado** | 76.9% | 11.0% / 12.1% | 878 | 54 / 71 |
| eolica | D+1 | LightGBM (quantis, sem calibrar) | 79.2% | 10.5% / 10.4% | 1001 | 59 / 80 |
| eolica | D+1 | Naive ± erros passados | 83.2% | 9.1% / 7.7% | 4180 | 278 / 282 |
| eolica | D+1 | **LightGBM calibrado** | 76.8% | 11.0% / 12.3% | 952 | 60 / 79 |
| solar | D | LightGBM (quantis, sem calibrar) | 57.2% | 6.6% / 36.2% | 341 | 28 / 26 |
| solar | D | Naive ± erros passados | 78.7% | 11.0% / 10.3% | 785 | 89 / 84 |
| solar | D | **LightGBM calibrado** | 79.9% | 8.4% / 11.7% | 371 | 29 / 25 |
| solar | D+1 | LightGBM (quantis, sem calibrar) | 55.5% | 7.4% / 37.1% | 346 | 30 / 29 |
| solar | D+1 | Naive ± erros passados | 78.7% | 10.8% / 10.5% | 784 | 88 / 85 |
| solar | D+1 | **LightGBM calibrado** | 79.9% | 8.6% / 11.5% | 399 | 31 / 27 |
<!-- INTERVALOS:FIM -->

## 5. MLOps

| Workflow | Quando | O que faz |
|----------|--------|-----------|
| `ci` | cada *push* / PR | `ruff` + `pytest` no ambiente do `uv.lock`. |
| `diario` | cron de hora a hora (minuto 17); só a primeira execução depois da meia-noite de Lisboa faz o trabalho, as outras terminam em segundos | Ingestão incremental (REN + Open-Meteo), previsão a 48 h com o campeão, monitor, painel no GitHub Pages. Se o monitor der alerta, abre/atualiza uma *issue* `alerta-modelo` e dispara o `retreino` (só se o último treino do alvo tiver pelo menos 3 dias e não houver outro retreino em fila). |
| `retreino` | domingos + a pedido do monitor | Backtest de 52 semanas (atualiza as tabelas de resultados e de análise deste README), treina candidatos e aplica a regra de promoção. |

**Registo de modelos** (`src/eletricidade/registo.py`): cada versão guarda o
modelo e um `meta.json` com o período de treino, hiperparâmetros, *seed*,
*commit*, versões das bibliotecas, métricas do backtest e o perfil (decis) das
features usado no cálculo do drift. `campeoes.json` aponta para a versão em
produção e `historico.jsonl` regista cada decisão. Se o campeão já foi treinado
com os mesmos dados, o mesmo *commit* e os mesmos parâmetros, o retreino não
treina nada: regista `mantido` e não grava uma versão nova (com a *seed* fixa,
seria o mesmo modelo com outro nome).

**Regra de promoção.** Um candidato só passa a campeão se, num backtest semana
a semana das últimas 4 semanas, (1) bater o naive sazonal e (2) não for mais de
2 % pior do que o erro **realizado** do campeão nas mesmas horas. Nenhum dos dois
viu esses dados no treino.

**Monitor** (`src/eletricidade/monitor.py`). O erro decide; o drift explica.
- **Alertas** (abrem *issue* e disparam o retreino), em janelas de 7 dias:
  - degradação: o erro sobe **e** o modelo perde vantagem sobre o naive, isto é,
    MAE realizado > 1,3 × MAE do backtest do campeão **e** (MAE realizado / MAE
    do naive sazonal nas mesmas horas) > 1,3 × o mesmo rácio no backtest;
  - pior do que o naive sazonal nas mesmas horas.
- **Retreino por alerta**: no máximo um a cada 3 dias por alvo. O alerta
  repete-se em todas as execuções do `diario` até a semana má sair da janela,
  e um retreino com os mesmos dados dá o mesmo modelo.
- **Avisos de drift** (aparecem no relatório e no painel, sem retreino): PSI >
  0,25 na meteorologia prevista dos últimos 14 dias face ao **mesmo intervalo
  do calendário** (±7 dias) nos dados anteriores.

A primeira versão comparava a semana recente com todo o treino e em todas as
features. Na primeira execução real deu "drift" em tudo: no mês, no dia do ano,
na temperatura de novembro. Seria um alerta e um retreino por dia. Por isso, o
calendário e os lags do próprio alvo ficaram de fora (a mudança do alvo já se
mede no erro), e a referência passou a ser sazonal.

A regra de degradação teve uma história parecida. Na primeira versão bastava o
MAE realizado passar 1,3 × o do backtest. Na semana de 7 e 8 de dezembro de
2026 (ponte e feriado, com temperatura e nebulosidade fora do normal), o
consumo chegou a 1,49 × o backtest, mas o naive piorou na mesma proporção: o
modelo continuava a errar 57 % do que erra o naive, contra 51 % no backtest. O
alerta repetiu-se em cada execução do `diario` e, entre 12 e 14 de dezembro,
pediu 12 retreinos (mais o semanal). Todos deram o mesmo candidato (MAE de
backtest 144 MW, mesmo *commit*, no máximo um dia de dados a mais), e cada um
foi gravado (8 MB por alvo) e promovido. Só o rácio face ao naive
também não serve: na eólica, na mesma altura, o naive teve uma semana boa e o
rácio subiu 1,48 × com o MAE abaixo do backtest. Daí as duas condições juntas,
o intervalo mínimo entre retreinos e o `mantido`.

**Agendamento e emissão.** O agendamento do GitHub Actions não é pontual: entre
5 e 9 de novembro, o cron das 01:10 UTC arrancou sempre entre as 07:06 e as
07:56, com cerca de 6 h de atraso. A primeira resposta foram quatro tentativas
por noite (00:23, 01:47, 03:13 e 05:41 UTC), mas em dezembro os atrasos
chegaram a 8–20 h: os quatro crons corriam entre o fim da manhã e a noite, e
de 9 a 15 de dezembro a previsão saiu, em mediana, 14,7 h depois da
meia-noite (a 15, às 19:44). Os dados do dia anterior estavam completos em
todas essas emissões: o atraso era todo do agendador. Por isso:
- há um cron **por hora**. Como crons seguidos sofrem atrasos parecidos, há uma
  execução mais ou menos de hora a hora, seja qual for o atraso, e a primeira
  depois da meia-noite emite. Um job de verificação (segundos, sem instalar
  nada) termina logo se a previsão do dia já está no branch `estado`;
- **a primeira emissão é a que conta:** uma origem já emitida nunca é reemitida
  (salvo `--forcar`). Uma reemissão mais tarde poderia usar um modelo
  retreinado com valores do próprio dia e contaminar a avaliação do erro
  realizado;
- se o dia anterior ainda estiver incompleto na REN, a emissão é adiada para a
  execução seguinte até às 06:00 de Lisboa (`HORA_LIMITE_EMISSAO`); a partir
  daí, ou numa execução manual, emite mesmo assim, com aviso. A 7 de novembro, um 404 da REN para o dia anterior tinha
  parado o workflow inteiro, e esse dia ficou sem previsão;
- cada previsão guarda `emitida_em`; o monitor e o painel mostram o atraso
  face à meia-noite de Lisboa. A informação usada é sempre a disponível à
  meia-noite; o atraso só afeta quando a previsão fica disponível.

**Onde fica cada coisa.** O código fica em `main`. O estado de produção
(registo, previsões emitidas, relatórios do monitor, resultados do backtest)
fica no branch `estado`, escrito só pelos workflows. Os JSON brutos da REN e do
Open-Meteo ficam na *cache* do Actions e são reconstruíveis.

## 6. Reprodutibilidade

- Ambiente fixado com [`uv`](https://docs.astral.sh/uv/) (`uv.lock`, `uv sync --frozen`)
  e Python 3.13 (`.python-version`).
- `SEED = 42`, LightGBM com `deterministic=True` e número de *threads* fixo; há
  um teste que corre o backtest duas vezes e exige previsões idênticas.
- Os dados brutos são guardados tal como chegam; o processamento reconstrói-se
  a partir deles (`ren.construir_horario`, `meteo.construir_horario`).
- A meteorologia usa a mesma regra no treino, no backtest e em produção.

## 7. Limitações

Observadas nas primeiras execuções reais:

- Há só um inverno no backtest (2025/26) e só dois anos de histórico. As
  métricas por segmento pequeno (pontes, feriados, vento ≥ 12 m/s) têm
  poucas centenas de previsões e devem ser lidas com cautela.
- O gateway da REN não responde se o pedido tiver `Accept: application/json`
  (fica pendurado até ao timeout). É um comportamento sem documentação, que
  pode mudar. O workflow `diagnostico-rede` serve para o voltar a verificar.
- Alguns dias devolvem 404 de forma intermitente (por exemplo 2024-10-17 na
  primeira tentativa); o *retry* resolve. O dia corrente devolve 404 até a
  REN o publicar.
- O Open-Meteo *Previous Runs* teve vários timeouts nos pedidos mensais; o
  *retry* resolveu todos.

Conhecidas à partida:

- A API da REN não tem documentação formal de contrato: os nomes das séries e o
  formato podem mudar. A ingestão falha de forma explícita em vez de adivinhar.
- Os dias de mudança de hora têm 92 ou 100 intervalos; são tratados em UTC.
- A meteorologia é amostrada em 24 pontos escolhidos geograficamente. O peso de
  cada um é aprendido pelo modelo, não vem de dados de potência instalada por
  concelho.
- Para garantir que nenhuma corrida meteorológica usada é posterior à emissão,
  cada hora usa a corrida mais recente que já estava publicada à meia-noite de
  D, com 8 h de margem para a publicação. É uma estimativa: se o Open-Meteo
  publicar mais depressa, as horas da tarde também podiam usar uma corrida mais
  recente. Nos dias de mudança de hora, a regra pode ficar 1 h mais
  conservadora.
- O arquivo de previsões do Open-Meteo só cobre bem 2024 em diante: o histórico
  de treino é curto (pouco mais de dois anos), sobretudo para eventos raros.
- O calendário do consumo não inclui férias escolares: o calendário oficial
  não foi verificado e não se inventam datas.
- A potência instalada solar cresce depressa: modelos treinados no passado
  subestimam o futuro. É uma das razões para o retreino frequente.
- Termos de utilização: o REN Data Hub não publica licença de reutilização.
  Por isso os dados brutos **não** são versionados; o painel mostra só agregados
  horários recentes, com atribuição.

## 8. Como correr

```bash
uv sync --frozen             # ambiente exatamente igual ao do lock
uv run pytest                # testes (fixtures sintéticas, sem rede)
uv run eletricidade ingest   # download incremental desde 2024-01-01
uv run eletricidade backtest --semanas 52
uv run eletricidade treinar
uv run eletricidade prever
uv run eletricidade monitorizar
uv run eletricidade painel   # gera site/index.html
```

Para ativar no GitHub: *Settings → Pages → Source: GitHub Actions*; depois
correr o workflow `diario` à mão uma vez (o primeiro treino é feito
automaticamente se não houver campeão).

Ver o plano detalhado e a investigação dos dados em [`docs/PLANO.md`](docs/PLANO.md).
