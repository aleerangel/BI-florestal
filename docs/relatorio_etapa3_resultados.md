# Relatório Técnico-Gerencial de Resultados — Etapa 3 (BI Florestal & Prognose com Machine Learning)

**Disciplina:** COM11075 – Tópicos Especiais em BD II (UFES • CCENS • Departamento de Computação)  
**Docente:** Prof. Antonio Almeida de Barros Junior  
**Projeto:** Business Intelligence aplicado ao Planejamento de Colheita Florestal e Prognose de Volume Comercial de Eucalipto Integrada a Variáveis Climáticas  

---

## 1. Resumo Executivo

A **Etapa 3** consolida o ciclo completo da arquitetura de **Business Intelligence (BI)** e **Machine Learning (ML)** proposta na Etapa 1 e estruturada no Data Warehouse da Etapa 2. A solução integra dados de **Inventário Florestal Contínuo (IFC, 2006–2012)** da região de Virginópolis/MG à série meteorológica pública **BR-DWGD** (UFES / Google Earth Engine), entregando:

- **Data Warehouse DuckDB evoluído (Constelação de Fatos):** `6` dimensões conformadas, `5` tabelas fato (`180.278` fustes, `5.135` parcelas expandidas, `3.262` transições `t1 → t2`, `7.980` registros climáticos mensais e camada preditiva `Fato_Prognose` com `[AGUARDANDO FASE 3/4]` registros), `15` índices analíticos e `2` views de BI, com **0 chaves órfãs** nas 16 verificações de integridade referencial e **100% de cobertura geográfica** (`Latitude`/`Longitude`) em `Dim_Localizacao`.
- **Pipeline de Prognose Florestal (ML):** benchmark sistemático de **7 cenários de atributos × 9 algoritmos** (`63` configurações) sob validação cruzada espacial `5-fold GroupKFold` agrupada por `TALHAO` (`715` grupos), utilizando o [`experimental-ml-framework`](https://github.com/aleerangel/experimental-ml-framework).
  - **Modelo e cenário vencedor:** `[AGUARDANDO FASE 3/4]`
  - **Métricas fora da amostra (`GroupKFold`):** `RMSE% = [AGUARDANDO FASE 3/4]`, `R² = [AGUARDANDO FASE 3/4]`, `MAE = [AGUARDANDO FASE 3/4] m³/ha`, `MBE = [AGUARDANDO FASE 3/4] m³/ha`.
- **Camada de BI Interativo (`Streamlit + Plotly`):** `[AGUARDANDO FASE 3/4]` dashboards interativos conectados diretamente ao DuckDB (atendendo ao mínimo de 5 painéis exigido no edital), respondendo às 5 perguntas analíticas e aos 5 KPIs da Etapa 1 com filtros transversais, análise geográfica, séries temporais e simulação preditiva.

---

## 2. Evolução da Arquitetura Final (Etapa 1 → Etapa 3)

Durante o desenvolvimento incremental do projeto, a arquitetura originalmente esboçada na Etapa 1 (`docs/Proposta_BI.pdf`) foi modernizada para maximizar **reprodutibilidade local**, **desempenho analítico OLAP**, **integração nativa com Python/ML** e **portabilidade em ambiente Linux/open-source**:

| Componente | Proposta Inicial (Etapa 1) | Arquitetura Final (Etapa 3) | Justificativa Técnica da Mudança |
|---|---|---|---|
| **SGBD do Data Warehouse** | PostgreSQL (servidor dedicado) | **DuckDB** (`dw/bi_florestal.duckdb`) | Motor OLAP colunar *in-process*, zero configuração de servidor, leitura nativa por Python/Pandas/Streamlit e execução SQL analítica em milissegundos. |
| **Modelo Dimensional** | 5 Dimensões + 2 Fatos (`Fato_Inventario_Fuste`, `Fato_Clima`) | **6 Dimensões + 5 Fatos + 2 Views** (inclusão da camada de parcela e preditiva) | Corrige o viés de cubagem 2006–2010 via `Fato_Inventario_Parcela`, materializa transições `t1 → t2` em `Fato_Crescimento_Parcela` e integra predições de ML via `Dim_Cenario_Prognose` e `Fato_Prognose`. |
| **Atributos Geográficos e Safra** | Coordenadas externas não integradas ao DW | `Latitude`, `Longitude` e `Ano_Plantio` em `Dim_Localizacao` | Habilita mapas interativos por projeto/talhão e comparação direta de produtividade e sobrevivência entre safras de plantio. |
| **Camada de Machine Learning** | Menção conceitual a modelos de regressão | **`experimental-ml-framework`** (7 cenários × 9 modelos, `GroupKFold`) | Protocolo científico anti-*leakage* (pré-processamento e seleção estritamente intra-fold) e gravação das projeções diretamente no DW (`ML → BI`). |
| **Ferramenta de BI e Dashboards** | Power BI Desktop (3 dashboards previstos) | **Streamlit + Plotly** (`≥ 5` dashboards interativos) | 100% reproduzível em Linux/Windows/macOS via `requirements.txt`, conexão direta ao DuckDB sem driver proprietário e suporte a simulações climáticas interativas em tempo real. |

### Fluxo Ponta a Ponta da Arquitetura Final

```text
[Fontes: Planilhas IFC (.xlsx) + BR-DWGD Mensal via GEE (.csv) + Coordenadas (.csv)]
                                       │
                                       ▼
        [ETL Reexecutável em Python: extract.py → transform.py → load.py]
              ├──► [Camada BI: dw/bi_florestal.duckdb (Constelação de Fatos)]
              └──► [Camada ML: dados/processados/dataset_ml_prognose.csv (3.262 × 100)]
                                       │
                                       ▼
   [Benchmark ML: ml/ (experimental-ml-framework • 7 cenários × 9 modelos • GroupKFold)]
                                       │
                                       ▼
          [Integração ML → BI: carga em Dim_Cenario_Prognose e Fato_Prognose]
                                       │
                                       ▼
      [Dashboards Interativos: dashboards/ (Streamlit + Plotly conectados ao DuckDB)]
```

---

## 3. Evolução do Data Warehouse e Auditoria Pós-Carga

O esquema final definido em `dw/schema.sql` expande a constelação de fatos original em três camadas complementares:

1. **Camada Descritiva de Fuste e Clima (Etapa 2):** `Fato_Inventario_Fuste` (`180.278` registros) e `Fato_Clima` (`7.980` registros mensais), conectados às dimensões conformadas `Dim_Tempo`, `Dim_Idade`, `Dim_Localizacao`, `Dim_Silvicultura` e `Dim_Fuste`.
2. **Camada Analítica de Parcela e Crescimento (Etapa 3):**
   - `Fato_Inventario_Parcela` (`5.135` registros): consolida volume expandido por área basal (`volumeha`), `IMA`, área basal (`ba_ha`), densidade (`nha`), altura dominante (`hd`) e contagens por código de fuste (`n_normal`, `n_falha`, `n_morta`, `n_dominante`, `n_bifurcada`, `n_quebrada`) com `sobrevivencia_cova_pct`.
   - `Fato_Crescimento_Parcela` (`3.262` registros): materializa pares consecutivos válidos (`t1 → t2`, intervalo entre `6` e `24` meses) com `ICA`, `IMA1`, `IMA2`, `sobrevivencia_pct` e variáveis agroclimáticas acumuladas no intervalo exato (`pr_acum`, `et_acum`, `balanco_hidrico`, `indice_umidade`, `vpd_media`, temperaturas).
3. **Camada Preditiva `ML → BI` (Etapa 3):**
   - `Dim_Cenario_Prognose`: identifica tipo de registro (validação *out-of-fold* vs. projeção futura), cenário climático, `scenario_id`, `model_id` e `horizonte_meses`.
   - `Fato_Prognose`: armazena `volumeha_atual`, `volumeha_real`, `volumeha_previsto`, `erro_m3ha`, `erro_pct`, `ima_previsto`, `ica_previsto` e classificação de `prioridade_colheita`.
4. **Views Analíticas:** `vw_clima_anual_projeto` (balanço hídrico e médias térmicas anuais por projeto com coordenadas) e `vw_curvas_ica_ima` (curvas agregadas por rotação, ciclo, clone, espaçamento e classe de idade em anos).

### Auditoria de Carga (`dw/validate_dw.py`)

| Tabela | Camada | Registros Auditados | Integridade Referencial |
|---|---|---:|---|
| `Dim_Tempo` | Dimensão Conformada | 457 | PK íntegra |
| `Dim_Idade` | Dimensão Conformada | 1.438 | PK íntegra |
| `Dim_Localizacao` | Dimensão Conformada (com `Lat/Lon` e `Ano_Plantio`) | 1.908 | 0 sem coordenadas |
| `Dim_Silvicultura` | Dimensão Conformada | 267 | PK íntegra |
| `Dim_Fuste` | Dimensão Conformada | 1.909 | PK íntegra |
| `Dim_Cenario_Prognose` | Dimensão Preditiva | `[AGUARDANDO FASE 3/4]` | PK íntegra |
| `Fato_Inventario_Fuste` | Fato Descritivo (Fuste) | 180.278 | 0 chaves órfãs (5 FKs) |
| `Fato_Clima` | Fato Climático (Mensal/Projeto) | 7.980 | 0 chaves órfãs (2 FKs) |
| `Fato_Inventario_Parcela` | Fato Analítico (Parcela Expandida) | 5.135 | 0 chaves órfãs (4 FKs) |
| `Fato_Crescimento_Parcela` | Fato Analítico (Transição `t1 → t2`) | 3.262 | 0 chaves órfãs (3 FKs) |
| `Fato_Prognose` | Fato Preditivo (`ML → BI`) | `[AGUARDANDO FASE 3/4]` | 0 chaves órfãs (2 FKs) |

---

## 4. Experimentos de Machine Learning e Prognose de Volume

### 4.1 Fundamentação e Protocolo Experimental

Conforme detalhado em `referencias/fundamentacao_modelos_prognose.md` e nos relatórios de EDA (`dados/processados/eda/`), o desenho experimental foi guiado por cinco características empíricas da base `dataset_ml_prognose.csv` (`3.262` pares × `100` colunas, SHA-256 `48c55bdb9083`):

1. **Alometria não-linear:** `Spearman > Pearson` para preditores biométricos transformados (`ln_volumeha1`: `+0,9791` vs `+0,8990`; `invid2`: `-0,8857` vs `-0,8229`).
2. **Multicolinearidade severa:** `233` pares com `|r| ≥ 0,85` nos blocos dendrométrico e agroclimático.
3. **Efeito climático condicional:** variáveis climáticas explicam o incremento periódico (`ΔV`) em interação com idade, projeto (`PROJETO × media_Tmax`, `η = 0,9858`) e clone (`MG × delta_dtr`, `η = 0,8680`).
4. **Disparidade de escalas (`1,3e+05`) e alta cardinalidade categórica** (`MG`: 90; `PROJETO`: 88; `ESPACAMENTO`: 9): exige `one_hot` e `StandardScaler` ajustados **estritamente intra-fold** para modelos lineares, kernels e redes neurais.
5. **Dependência espacial por talhão (`715` grupos):** avaliação obrigatória via `5-fold GroupKFold` agrupado por `TALHAO`, impedindo vazamento entre medições do mesmo talhão.

Foram cruzados **7 cenários** (`scenarios.json`: 5 `FIXED` + 2 `DYNAMIC` via `TOP_K_RELEVANCE` intra-fold) contra **9 especificações de modelos** (`dummy_mean`, `clutter_log_ridge`, `ridge_linear`, `elasticnet_linear`, `svr_rbf`, `mlp_ann`, `random_forest`, `extra_trees`, `hist_gradient_boosting`), totalizando **63 configurações** avaliadas pelas métricas clássicas da mensuração florestal brasileira (Campos & Leite, 2017): `RMSE%`, `MBE`, `MAE` e `R²`.

### 4.2 Síntese dos Resultados (7 Cenários × 9 Modelos)

> **[AGUARDANDO FASE 3/4]:** Tabela de resultados consolidados a ser preenchida após a conclusão dos experimentos em `dados/processados/ml/`.

| Ranking | Modelo (`model_id`) | Cenário (`scenario_id`) | `RMSE` (m³/ha) | `RMSE%` | `MAE` (m³/ha) | `R²` | `MBE` (m³/ha) |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` |
| 2 | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` |
| 3 | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` |
| Ref. Clutter | `clutter_log_ridge` | `florestal_classico_originais` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` |
| Baseline | `dummy_mean` | `florestal_classico_originais` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` | `[AGUARDANDO FASE 3/4]` |

### 4.3 Modelo Vencedor, Análise de Ganho Climático e Integração `ML → BI`

- **Modelo e cenário vencedor:** `[AGUARDANDO FASE 3/4]`
- **Comparação com o paradigma clássico de Clutter (`clutter_log_ridge`):** `[AGUARDANDO FASE 3/4]`
- **Análise de ganho climático** (`florestal_classico_originais` [18 features] vs. `florestal_climatico_originais` [25 features] vs. `florestal_climatico_calculadas` [91 features]): `[AGUARDANDO FASE 3/4]`
- **Comparação seleção `FIXED` vs. `DYNAMIC` (`TOP_K_RELEVANCE` intra-fold):** `[AGUARDANDO FASE 3/4]`
- **Carga preditiva no DuckDB (`Fato_Prognose`):** `[AGUARDANDO FASE 3/4]` registros carregados cobrindo validação *out-of-fold* (`Realizado × Previsto`), projeção de estoque futuro e cenários de sensibilidade climática (Normal vs. Seca Severa).

---

## 5. Dashboards Interativos Implementados (`Streamlit + Plotly`)

> **[AGUARDANDO FASE 3/4]:** Nomes definitivos das páginas, componentes visuais e capturas de tela serão confirmados após a conclusão da pasta `dashboards/`.

A camada de BI foi construída em **Streamlit + Plotly**, consultando diretamente `dw/bi_florestal.duckdb` em modo somente leitura, estruturada para atender integralmente às exigências da Etapa 3 (mínimo de 5 dashboards, análise temporal, comparação entre categorias, tendências, análise geográfica, indicadores, filtros/segmentações e múltiplos níveis de agregação):

| # | Dashboard / Página (`dashboards/`) | Pergunta Analítica / KPIs Atendidos | Recursos Interativos e Visualizações |
|---:|---|---|---|
| 1 | `[AGUARDANDO FASE 3/4]` — Estoque & Mapa Geográfico | Pergunta 1 • Volume/ha, Área Basal, Distribuição Diamétrica | `[AGUARDANDO FASE 3/4]` (filtros por Ano IFC, Projeto, Rotação, Ciclo, MG; mapa geográfico via `Lat/Lon`) |
| 2 | `[AGUARDANDO FASE 3/4]` — Crescimento (ICA × IMA) | Pergunta 2 • Curvas ICA × IMA, Ponto Técnico de Corte | `[AGUARDANDO FASE 3/4]` (comparação por clone `MG`, espaçamento, rotação e talhão) |
| 3 | `[AGUARDANDO FASE 3/4]` — Clima & Estresse Hídrico | Pergunta 3 • Balanço Hídrico (`pr - ET`), VPD, Secas 2007/2010/2012 × ICA | `[AGUARDANDO FASE 3/4]` (séries temporais climáticas e correlação déficit hídrico × incremento) |
| 4 | `[AGUARDANDO FASE 3/4]` — Sobrevivência & Safras | Pergunta 4 • Taxa de Sobrevivência (%), Mortalidade por Idade e `Ano_Plantio` | `[AGUARDANDO FASE 3/4]` (comparação entre safras na mesma idade biológica e 1ª vs. 2ª rotação) |
| 5 | `[AGUARDANDO FASE 3/4]` — Prognose ML & Colheita Tática | Pergunta 5 • Realizado × Previsto, Prioridade de Colheita, Simulação Climática | `[AGUARDANDO FASE 3/4]` (auditoria de resíduos `Fato_Prognose` e ranking tático de talhões) |

---

## 6. Principais Insights Florestais e Climáticos Obtidos

### 6.1 Estoque Volumétrico e Efeito da Expansão por Área Basal (`Fato_Inventario_Parcela`)

A camada de parcela (`5.135` medições entre 2006 e 2012) corrigiu o viés de amostragem de cubagem presente nos anos iniciais (quando apenas 25–30% das árvores possuíam altura medida), revelando a dinâmica real do estoque comercial:

- O volume médio expandido por parcela atingiu pico em **2007** (`287,32 m³/ha`, `IMA = 46,35 m³/ha/ano`) e apresentou redução média em **2010–2012** (`197,08`, `161,95` e `163,90 m³/ha`), refletindo o rejuvenescimento da base florestal com entrada de plantios mais jovens (safras 2008–2010) e colheita de talhões maduros.
- **Desempenho clonal (materiais genéticos com `≥ 50` parcelas):** destaque para **`212C99`** (`IMA médio = 54,85 m³/ha/ano`, volume médio `377,44 m³/ha`, sobrevivência `98,65%`), **`046C98`** (`IMA = 49,23`, sobrevivência `98,33%`), **`CNB001`** (`IMA = 46,58`, sobrevivência `99,69%`) e **`074C83`** (`532` parcelas, `IMA = 44,44`, sobrevivência `95,98%`).

### 6.2 Curvas ICA × IMA e Ponto Técnico de Corte (`Fato_Crescimento_Parcela`)

A agregação das `3.262` transições válidas (`t1 → t2`) por classe de idade biológica evidencia o comportamento clássico da silvicultura de eucalipto:

| Classe de Idade (Anos) | Pares (`n`) | Volume Médio (`m³/ha`) | `IMA` Médio (`m³/ha/ano`) | `ICA` Médio (`m³/ha/ano`) | Sobrevivência (`%`) |
|---:|---:|---:|---:|---:|---:|
| 2 | 350 | 112,33 | 40,76 | 79,61 | 100,24 |
| 3 | 614 | 159,02 | 45,08 | 75,24 | 100,00 |
| 4 | 544 | 213,16 | 47,52 | 63,59 | 99,72 |
| 5 | 478 | 268,59 | 48,74 | 53,26 | 99,77 |
| 6 | 387 | 319,72 | 49,35 | 53,84 | 99,53 |
| **7** | **419** | **369,37** | **49,47** | **49,80** | **99,71** |
| 8 | 283 | 415,08 | 48,74 | 46,63 | 99,08 |
| 9 | 141 | 428,76 | 45,84 | 52,85 | 99,16 |

- **Insight gerencial:** o **cruzamento entre ICA e IMA ocorre aos 7 anos (~84 meses)**, quando o `IMA` atinge seu máximo global (`49,47 m³/ha/ano`) e o `ICA` (`49,80 m³/ha/ano`) converge para o mesmo patamar (`volume médio = 369,37 m³/ha`). A partir dos **8 anos**, o `ICA` (`46,63`) cai abaixo do `IMA` (`48,74`), indicando o início da perda de eficiência marginal e consolidando a janela de **6,5 a 7,5 anos** como referência técnica de corte.

### 6.3 Impacto das Secas Severas (2007, 2010 e 2012) no Incremento

O cruzamento entre `Fato_Clima` (95 projetos em Virginópolis/MG) e `Fato_Crescimento_Parcela` confirma a sensibilidade fisiológica do eucalipto ao déficit hídrico:

| Ano Civil (`Fato_Clima`) | Precipitação Média (`mm`) | `ET` Média (`mm`) | Balanço Hídrico (`mm`) | `Tmax` Média (`°C`) | Regime Hídrico |
|---:|---:|---:|---:|---:|---|
| 2006 | 1.412,1 | 1.135,2 | **+276,9** | 26,61 | Superávit |
| **2007** | **735,8** | **1.287,8** | **-552,0** | **27,51** | **Seca Severa** |
| 2008 | 1.387,0 | 1.226,9 | +160,1 | 26,81 | Superávit |
| 2009 | 1.434,6 | 1.232,4 | +202,2 | 27,30 | Superávit |
| **2010** | **975,6** | **1.268,9** | **-293,4** | **27,36** | **Seca Moderada/Severa** |
| 2011 | 1.160,4 | 1.170,7 | -10,3 | 26,70 | Equilíbrio |
| **2012** | **952,9** | **1.281,1** | **-328,1** | **27,35** | **Seca Severa** |

- **Efeito direto no crescimento (`Fato_Crescimento_Parcela`):**
  - Após a seca severa de **2007** (intervalo `2007 → 2008` com balanço hídrico médio de `-451,6 mm` e pico de `VPD = 0,817 kPa`), o `ICA` médio despencou de **`68,59`** (em 2007, sob `+444,2 mm`) para **`55,97 m³/ha/ano`** em 2008, mantendo efeito residual em 2009 (`52,62 m³/ha/ano`).
  - Após a seca de **2010** (intervalo encerrado em 2011 com `-248,5 mm`), o `ICA` atingiu o menor valor da série (**`51,84 m³/ha/ano`**) e o `IMA` recuou para **`43,86 m³/ha/ano`**.
  - Na recuperação hídrica do intervalo `2011 → 2012` (`+81,1 mm` antes do agravamento da estiagem no fim de 2012), o `ICA` voltou a subir para **`67,27 m³/ha/ano`**.

### 6.4 Sobrevivência entre Safras (`Ano_Plantio`) e Rotações (`ROT = 1` vs. `ROT = 2`)

- **Alto Fuste (1ª Rotação, `3.650` parcelas):** produtividade média superior (`IMA = 44,12 m³/ha/ano`) e altíssima sobrevivência por cova (**`98,60%`**).
- **Talhadia / Condução de Brotação (2ª Rotação, `1.485` parcelas):** `IMA` médio reduzido para `38,52 m³/ha/ano` e sobrevivência por cova de **`72,72%`** (queda de `25,9` pontos percentuais decorrente de falhas de brotação e mortalidade acumulada de cepas).
- **Evolução entre safras (`Ano_Plantio`):** safras mais antigas (1998–2001, com forte participação de 2ª rotação e idades médias de `75,6` a `102,8` meses) registram sobrevivência entre `71,13%` e `84,32%`, enquanto safras de 2003–2008 mantêm sobrevivência acima de `97%`.

### 6.5 Planejamento Tático de Colheita e Simulação Climática (`Fato_Prognose`)

> **[AGUARDANDO FASE 3/4]:** Consolidar os resultados da priorização tática de colheita (talhões com `ICA_previsto ≤ IMA_previsto` ou maior estoque projetado) e a sensibilidade volumétrica sob cenário de seca severa após a carga de `Fato_Prognose`.

---

## 7. Limitações, Lições Aprendidas e Trabalhos Futuros

- **Limitações dos dados:** série histórica restrita a 2006–2012 (base privada confidencial mantida fora do Git) e ausência de variáveis edáficas diretas (solo/fertilidade), hoje parcialmente absorvidas pelo efeito espacial de `PROJETO` e altura dominante (`hd1`).
- **Lições aprendidas:** a validação física de unidades climáticas (`ET` em `mm/dia` vs. `mm/mês`), a correção do viés de cubagem por expansão de área basal e o uso de `GroupKFold` por `TALHAO` foram determinantes para a confiabilidade tanto do BI quanto dos modelos de ML.
- **Trabalhos futuros:** incorporação de variáveis edáficas/topográficas (relevo, tipo de solo), atualização com campanhas pós-2012 e otimização matemática da programação de colheita (programação linear inteira sobre as projeções de `Fato_Prognose`).

---

## 8. Checklist de Aderência ao Edital (`COM11075`)

| Requisito do Edital (`Trabalho 01-Arquitetura de BI.pdf`) | Status | Evidência no Repositório |
|---|---|---|
| Arquitetura final documentada (com justificativa de mudanças) | Concluído | Seção 2 deste relatório e `README.md` |
| Data Warehouse carregado e validado | Em conclusão (`Fato_Prognose` `[AGUARDANDO FASE 3/4]`) | `dw/schema.sql`, `dw/validate_dw.py`, `dw/bi_florestal.duckdb` |
| Mínimo de 5 dashboards respondendo às KPIs da Etapa 1 | `[AGUARDANDO FASE 3/4]` | `dashboards/` (Streamlit + Plotly) |
| Análise temporal, categórica, tendências, geográfica, filtros e agregações | `[AGUARDANDO FASE 3/4]` | `dashboards/` + `Dim_Localizacao` (`Lat/Lon`) |
| Análise dos principais resultados obtidos | Descritivos concluídos; ML/Prognose `[AGUARDANDO FASE 3/4]` | Seções 4 e 6 deste relatório |
| Apresentação estruturada + demonstração na ferramenta de BI | Estrutura pronta; métricas finais `[AGUARDANDO FASE 3/4]` | `apresentacoes/apresentacao_etapa3.html` + Streamlit |
| Repositório organizado (`dados/`, `docs/`, `etl/`, `dw/`, `dashboards/`, `apresentacoes/`, `referencias/`, `README.md`) | Concluído | Estrutura validada na raiz do projeto |
