# Relatório Técnico-Gerencial de Resultados — Etapa 3 (BI Florestal & Prognose com Machine Learning)

**Disciplina:** COM11075 – Tópicos Especiais em BD II (UFES • CCENS • Departamento de Computação)  
**Docente:** Prof. Antonio Almeida de Barros Junior  
**Projeto:** Business Intelligence aplicado ao Planejamento de Colheita Florestal e Prognose de Volume Comercial de Eucalipto Integrada a Variáveis Climáticas  

---

## 1. Resumo Executivo

A **Etapa 3** consolida o ciclo completo da arquitetura de **Business Intelligence (BI)** e **Machine Learning (ML)** proposta na Etapa 1 e estruturada no Data Warehouse da Etapa 2. A solução integra dados de **Inventário Florestal Contínuo (IFC, 2006–2012)** da região de Virginópolis/MG à série meteorológica pública **BR-DWGD** (UFES / Google Earth Engine), entregando:

- **Data Warehouse DuckDB evoluído (Constelação de Fatos):** `6` dimensões conformadas, `5` tabelas fato (`180.278` fustes, `5.135` parcelas expandidas, `3.262` transições `t1 → t2`, `7.980` registros climáticos mensais e camada preditiva `Fato_Prognose` com **`8.698`** registros vinculados a **`4`** cenários em `Dim_Cenario_Prognose`), `15` índices analíticos e `2` views de BI, com **0 chaves órfãs nas 22 verificações** de integridade referencial e **100% de cobertura geográfica** (`Latitude`/`Longitude`) em `Dim_Localizacao`.
- **Pipeline de Prognose Florestal (ML):** benchmark sistemático de **7 cenários de atributos × 9 algoritmos** (`63` configurações, `315/315` ajustes de dobras sem falhas) sob validação cruzada espacial `5-fold GroupKFold` agrupada por `TALHAO` (`715` grupos), utilizando o [`experimental-ml-framework`](https://github.com/aleerangel/experimental-ml-framework) (commit `04340e8`).
  - **Modelo e cenário vencedor:** `hist_gradient_boosting` + `florestal_climatico_originais` (`25` variáveis florestais + climáticas diretas no intervalo `[t1, t2]`), praticamente empatado com `hist_gradient_boosting` + `florestal_climatico_calculadas` (`RMSE% = 7,78%`, menor `MAE = 13,93 m³/ha`).
  - **Métricas fora da amostra (`GroupKFold`):** `RMSE% = 7,77%` (`7,84%` OOF), `R² = 0,9708`, `MAE = 14,07 m³/ha`, `MBE = -0,05 m³/ha` (redução de **1,54 p.p.** no `RMSE%` frente ao baseline biométrico clássico de Clutter).
- **Camada de BI Interativo (`Streamlit + Plotly`):** **6 dashboards interativos** (`dashboards/app.py` e `pages/p01_*.py` a `p06_*.py`) conectados diretamente ao DuckDB (`read_only=True`), superando o mínimo de 5 painéis exigido no edital e respondendo às 5 perguntas analíticas e aos 5 KPIs da Etapa 1 com filtros transversais, análise geográfica, séries temporais e simulação preditiva.

---

## 2. Evolução da Arquitetura Final (Etapa 1 → Etapa 3)

Durante o desenvolvimento incremental do projeto, a arquitetura originalmente esboçada na proposta da Etapa 1 foi modernizada para maximizar **reprodutibilidade local**, **desempenho analítico OLAP**, **integração nativa com Python/ML** e **portabilidade em ambiente Linux/open-source**. O arquivo da proposta inicial não está incluído na versão atual do repositório:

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
| `Dim_Cenario_Prognose` | Dimensão Preditiva | 4 | PK íntegra |
| `Fato_Inventario_Fuste` | Fato Descritivo (Fuste) | 180.278 | 0 órfãs (5/5 referências verificadas) |
| `Fato_Clima` | Fato Climático (Mensal/Projeto) | 7.980 | 0 órfãs (2/2 referências verificadas) |
| `Fato_Inventario_Parcela` | Fato Analítico (Parcela Expandida) | 5.135 | 0 órfãs (4/4 referências verificadas) |
| `Fato_Crescimento_Parcela` | Fato Analítico (Transição `t1 → t2`) | 3.262 | 0 órfãs (6/6 referências verificadas) |
| `Fato_Prognose` | Fato Preditivo (`ML → BI`) | 8.698 | 0 órfãs (5/5 referências verificadas) |

O validador executa **22 verificações de referências estrangeiras**: 5 em `Fato_Inventario_Fuste`, 2 em `Fato_Clima`, 4 em `Fato_Inventario_Parcela`, 6 em `Fato_Crescimento_Parcela` e 5 em `Fato_Prognose`. Esse total conta colunas de FK; dimensões e contagens são auditadas separadamente.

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

### 4.2 Síntese dos Resultados (7 Cenários × 9 Modelos = 63 Configurações)

Todas as **315/315 células** (`63` configurações × `5` dobras `GroupKFold` por `TALHAO`, `experimental-ml-framework` v.`04340e8`) foram concluídas sem falhas (`dados/processados/eda/ml_resultados_matriz.csv`). A tabela a seguir sintetiza o Top 10 geral e as referências biométrica (`clutter_log_ridge`) e ingênua (`dummy_mean`):

| Ranking | Modelo (`model_id`) | Cenário (`scenario_id`) | `RMSE` (m³/ha) | `RMSE%` (CV) | `RMSE%` (OOF) | `MAE` (m³/ha) | `R²` | `MBE` (m³/ha) |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| **1** | **`hist_gradient_boosting`** | **`florestal_climatico_originais`** | **20,50** | **7,77%** | **7,84%** | 14,07 | **0,9708** | **-0,05** |
| 2 | `hist_gradient_boosting` | `florestal_climatico_calculadas` | 20,54 | 7,78% | 7,87% | **13,93** | 0,9707 | -0,03 |
| 3 | `extra_trees` | `florestal_climatico_calculadas` | 20,64 | 7,82% | 7,89% | 14,25 | 0,9704 | -0,19 |
| 4 | `ridge_linear` | `florestal_climatico_calculadas` | 20,86 | 7,91% | 7,96% | 14,61 | 0,9697 | +0,01 |
| 5 | `random_forest` | `florestal_climatico_calculadas` | 20,97 | 7,94% | 8,02% | 14,32 | 0,9694 | -0,23 |
| 6 | `extra_trees` | `florestal_climatico_originais` | 21,20 | 8,03% | 8,10% | 14,78 | 0,9688 | -0,15 |
| 7 | `mlp_ann` | `florestal_climatico_calculadas` | 21,23 | 8,05% | 8,09% | 14,86 | 0,9686 | +0,15 |
| 8 | `random_forest` | `florestal_climatico_originais` | 21,54 | 8,16% | 8,23% | 14,77 | 0,9678 | -0,20 |
| 9 | `random_forest` | `top_15_intra_fold` | 21,93 | 8,31% | 8,37% | 15,38 | 0,9666 | -0,11 |
| 10 | `random_forest` | `top_15_eda_fixo` | 21,95 | 8,32% | 8,38% | 15,37 | 0,9665 | -0,18 |
| Ref. Clutter | `clutter_log_ridge` | `florestal_classico_originais` | 24,54 | 9,30% | 9,36% | 17,12 | 0,9581 | -1,17 |
| Baseline | `dummy_mean` | `florestal_classico_originais` | 120,54 | 45,79% | 45,83% | 98,31 | -0,0080 | 0,00 |

### 4.3 Modelo Vencedor, Análise de Ganho Climático e Integração `ML → BI`

- **Modelo e cenário vencedor:** **`hist_gradient_boosting`** no cenário **`florestal_climatico_originais`** (`25` variáveis), atingindo **`RMSE% = 7,77%`**, **`R² = 0,9708`** e viés virtualmente nulo (`MBE = -0,05 m³/ha`). Em segundo lugar, praticamente empatado, ficou o próprio `hist_gradient_boosting` no cenário `florestal_climatico_calculadas` (`RMSE% = 7,78%`, menor `MAE = 13,93 m³/ha`, `R² = 0,9707`).
- **Ganho sobre a referência biométrica clássica de Clutter (`clutter_log_ridge` + `florestal_classico_originais`, `RMSE% = 9,30%`, `R² = 0,9581`):** redução de **1,54 pontos percentuais** no `RMSE%` (queda de `4,04 m³/ha` no `RMSE` absoluto) neste benchmark e protocolo. O resultado compara as configurações avaliadas; não demonstra superioridade universal fora desta base.
- **Análise de ganho climático:**
  - Mantendo o algoritmo campeão fixo (`hist_gradient_boosting`), o `RMSE%` caiu de **`8,38%`** (*Florestal Clássico*, 18 features) para **`7,77%`** (*Florestal + Clima Direto*, 25 features) e **`7,78%`** (*Florestal + Clima + Calculadas FAO-56*, 91 features) — redução de **-0,61 p.p.** no erro relativo atribuída diretamente à inclusão do bloco climático.
  - No `ridge_linear`, a engenharia agroclimática reduziu o `RMSE%` de **`8,58%`** (*Florestal Clássico*) para **`7,91%`** (*Calculadas*).
- **Comparação seleção `FIXED` vs. `DYNAMIC` (`TOP_K_RELEVANCE` intra-fold):** os cenários dinâmicos superaram marginalmente os equivalentes fixos (`top_15_intra_fold`: `8,31%` vs. `top_15_eda_fixo`: `8,32%`; `top_5_intra_fold`: `9,12%` vs. `top_5_eda_fixo`: `9,16%`), demonstrando a proteção anti-*leakage*, mas perderam para os cenários completos com clima por descartarem covariáveis climáticas cuja contribuição é condicional/multivariada.
- **Importância de variáveis (*Permutation Importance* — Top 10 do campeão `hist_gradient_boosting`):** `volumeha1` (`131,57`), `ba1` (`30,96`), `idade1` (`8,32`), `idade2` (`5,34`), `dap_medio1` (`3,62`), **`et_acum`** (`3,24`), **`rs_media`** (`2,35`), **`u2_media`** (`2,31`), `dap_std1` (`2,22`) e `dap_max1` (`2,07`) — evidenciando a presença direta de três variáveis climáticas (evapotranspiração acumulada, radiação solar e velocidade do vento) entre os 10 preditores mais relevantes.
- **Carga preditiva validada no DuckDB (`ml/08_gerar_fato_prognose.py` — `dw/validate_dw.py` com 0 chaves órfãs nas 22 verificações):**
  - Sanitização cadastral preventiva aplicada em 5 linhas de `Dim_Idade` de *São Leonardo I* (`CICLO = 100000` → `1`).
  - **`Dim_Cenario_Prognose` (`4` registros)** e **`Fato_Prognose` (`8.698` registros)**:
    - `OOF_HISTORICO / HISTORICO_REAL`: `3.262` pares, com intervalos observados entre 6 e 24 meses (`vol_atual_medio = 205,40` → `vol_previsto_medio = 263,23 m³/ha`, `ica_previsto_medio = 60,63 m³/ha/ano`);
    - `PROJECAO_FUTURA / NORMAL` (`+12m`): `1.812` parcelas (`266,46` → `317,73 m³/ha`, `ica_previsto_medio = 51,27 m³/ha/ano`);
    - `PROJECAO_FUTURA / SECA_P10` (`+12m`): `1.812` parcelas (`266,46` → `321,25 m³/ha`, `ica_previsto_medio = 54,79 m³/ha/ano`);
    - `PROJECAO_FUTURA / CHUVOSO_P90` (`+12m`): `1.812` parcelas (`266,46` → `320,33 m³/ha`, `ica_previsto_medio = 53,87 m³/ha/ano`).

O modelo prevê `volumeha`; os campos `ima_previsto` e `ica_previsto` são derivados dessa previsão. Para cada projeção futura, a saída é limitada a pelo menos 95% do estoque atual (`max(predição, 0,95 × volumeha_atual)`); logo, o mecanismo permite no máximo uma queda de 5% no volume em 12 meses. Nos registros históricos OOF, as previsões negativas são limitadas a zero, sem o piso de 95%. As médias dos cenários são resultados condicionais do modelo treinado em dados históricos, não respostas causais nem uma função fisiológica determinística do clima. Neste conjunto, inclusive, a média do cenário `SECA_P10` ficou acima da média `NORMAL`; isso deve ser lido como resultado do modelo e das covariáveis construídas, não como evidência de que seca aumente o crescimento.

---

## 5. Dashboards Interativos Implementados (`Streamlit + Plotly`)

A camada de BI foi construída em **Streamlit + Plotly** (`dashboards/app.py`, tema claro mineral `#F6F7F5` — *"Estação Cartográfica de Precisão"*), consultando diretamente `dw/bi_florestal.duckdb` em modo estritamente `read_only=True` (`core/db.py`), com execução local via `streamlit run dashboards/app.py` (ou `.venv/bin/streamlit run dashboards/app.py`, acesso em `http://localhost:8501`). Os **6 painéis** atendem integralmente às exigências da Etapa 3 (mínimo de 5 dashboards, análise temporal, comparação entre categorias, tendências, análise geográfica, indicadores, filtros/segmentações e múltiplos níveis de agregação):

| # | Dashboard / Página (`dashboards/pages/`) | Pergunta Analítica / 4 KPIs Principais | Visualizações, Mapas e Interações |
|---:|---|---|---|
| 1 | `p01_estoque_geografico.py` — **Estoque & Mapa Geográfico** (`/estoque-geografico`) | Q1 • Volume Médio/ha (`227,10 m³/ha`), Área Basal Média (`19,72 m²/ha`), Altura Dominante `hd` (`24,78 m`), Parcelas/Talhões (`5.135` / `897` / `95` projetos) | Mapa MapLibre (`carto-positron`) por projeto (`Volume Médio/ha` ou `IMA Médio`), ranking `Top N` (`MG` ou `Projeto`), distribuição diamétrica (`DAP` em classes de 2 cm) + dispersão `DAP × AltObs` (amostra estratificada) e drill-down `Projeto → Talhão → Parcela` com exportação CSV. |
| 2 | `p02_crescimento_ica_ima.py` — **Dinâmica de Crescimento (`ICA × IMA`)** (`/crescimento-ica-ima`) | Q2 • IMA Médio, ICA Médio, cruzamento estimado por interpolação linear (`ICA = IMA`) e % de pares pós-pico (`ICA < IMA`) | Curvas `ICA × IMA` por idade biológica com anotação do cruzamento interpolado entre classes adjacentes e sobreposição opcional de `Volume Médio/ha`, comparativo Top 5 (`MG` ou `Espaçamento`) e boxplot + tabela auditável `1ª Rotação (Alto Fuste) vs. 2ª Rotação (Talhadia)`. |
| 3 | `p03_clima_resiliencia.py` — **Clima & Resiliência (BR-DWGD)** (`/clima-resiliencia`) | Q3 • Precipitação Anual, Evapotranspiração (`ET`), Balanço Hídrico Médio (`pr − ET`), anos em seca severa (`< -200 mm`) e `VPD` médio | Subplots sincronizados (`Anual`/`Mensal`) de `pr`, `ET` e saldo hídrico destacando as secas de 2007, 2010 e 2012; resposta `Balanço Hídrico`/`VPD` vs. `ICA` (série dual-axis e dispersão com tendência linear) e mapa MapLibre climático por projeto. |
| 4 | `p04_sobrevivencia_safras.py` — **Sobrevivência, Fuste & Safras** (`/sobrevivencia-safras`) | Q4 • Sobrevivência Média por cova (`91,12%`), Densidade Média `nha` (`1.017 árv/ha`), % Fustes `N+D` e diferencial `1ª vs. 2ª Rotação` (`98,6% vs. 72,7%`) | Curva de mortalidade (`nha` ou sobrevivência) com faixa interquartil `P25–P75`, barra empilhada 100% horizontal dos códigos de fuste (`N, D, B, Q, M, F`) por Rotação ou Top 10 Projetos, e heatmap de coortes por `Ano_Plantio` às idades de 36, 60 e 72 meses. |
| 5 | `p05_auditoria_ml.py` — **Auditoria Científica (ML)** (`/auditoria-ml`) | Q5 • `RMSE%` campeão (`7,77%`, `HistGradientBoosting`), `R²` (`0,9708`), `MBE` (`-0,05 m³/ha`), ganho vs. `Clutter` (`-1,54 p.p.`) e ganho climático (`-0,61 p.p.`) | Heatmap anotado `9 modelos × 7 cenários` (`RMSE%`, `R²`, `MAE`, `MBE`), comparativo de ganho climático + tabela Top 10, dispersão `Realizado × Previsto` (`OOF`) e análise de resíduos reativas aos filtros globais, e *Permutation Importance* Top 15. |
| 6 | `p06_colheita_simulacao.py` — **Colheita Tática & Simulador** (`/colheita-simulacao`) | Q5 • Seletor `+12m` (`NORMAL`, `SECA_P10`, `CHUVOSO_P90`); Estoque Atual Médio, Estoque Projetado, Ganho Líquido Esperado e % Corte Prioritário (`ICA < IMA`) | Matriz tática em quadrantes (`idade_alvo × (ica_previsto - ima_previsto)`), mapa MapLibre de prioridade de colheita, simulador comparativo entre os 3 regimes climáticos e tabela operacional ranqueada com filtro por prioridade e exportação CSV. |

### 5.1 Diretrizes de UI/UX e Engenharia da Interface

- **Identidade visual orientada a dados (*Light-first* cartográfico):** adoção de fundo off-white mineral (`#F6F7F5`), superfícies neutras (`#FFFFFF`) e acento técnico contido (`#0F5132`), sincronizados via `.streamlit/config.toml` e `dashboards/core/theme.py` (`apply_plotly_theme`), reservando a cor às camadas analíticas (escalas acessíveis e mapas MapLibre `carto-positron`).
- **Hierarquia acima da dobra e linhagem sob demanda:** cabeçalho compacto (`render_page_header`) com 4 KPIs principais por painel e metadados técnicos do DW (`Fato_*`, `Dim_*`, `read_only=True`) encapsulados em `st.popover("Linhagem & Fontes")`, reduzindo ruído cognitivo para o gestor.
- **Padronização PT-BR e tipografia tabular:** formatação numérica brasileira centralizada (`dashboards/core/formatting.py` + `separators=",."` no Plotly) com `tabular-nums` (`IBM Plex Sans` / `IBM Plex Mono`).
- **Governança transparente de filtros:** barra lateral persistente com construtor SQL parametrizado (`build_where_clause` em `filters.py`), barra superior de chips de filtros ativos (`render_active_filters_bar`), filtros secundários agrupados em `st.expander` (`st.pills` para Rotação e Ciclo) e declaração explícita de escopo (`render_scope_note`) em P3, P5 e P6.
- **Resiliência a estados vazios:** tratamento defensivo de `NaN`/`None` nas consultas SQL (`core/queries.py`, `core/chart_queries.py`) e componente padronizado de estado vazio (`render_empty_state`) com botão direto de reset.

---

## 6. Principais Insights Florestais e Climáticos Obtidos

### 6.1 Estoque Volumétrico e Efeito da Expansão por Área Basal (`Fato_Inventario_Parcela`)

A camada de parcela (`5.135` medições entre 2006 e 2012) reduz a subcobertura de cubagem nos anos iniciais (quando apenas 25–30% das árvores possuíam altura medida) ao expandir o volume medido pela razão entre a área basal total e a área basal das árvores cubadas. O volume expandido é uma estimativa em nível de parcela/hectare, não uma medição direta de cada árvore:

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

- **Leitura da agregação:** os valores são médias aritméticas das transições agrupadas por classe de idade em `t2`; não são a razão entre volume médio e idade média. Na classe de 7 anos, as médias de ICA e IMA ficam próximas (`49,80` e `49,47 m³/ha/ano`). A partir da classe de 8 anos, a média de ICA fica abaixo da média de IMA (`46,63` contra `48,74`). Isso sugere uma referência agregada em torno de 7 anos para investigar a dinâmica de crescimento; não define uma idade universal de corte por talhão nem substitui critérios operacionais e econômicos.

### 6.3 Associações entre Secas Severas (2007, 2010 e 2012) e Incremento

O cruzamento entre `Fato_Clima` (95 projetos em Virginópolis/MG) e `Fato_Crescimento_Parcela` mostra associações temporais entre balanço hídrico e incremento nesta base observacional. Essas comparações descritivas não isolam o efeito do clima de idade, material genético, manejo, localização ou outros fatores; portanto, não identificam causalidade.

| Ano Civil (`Fato_Clima`) | Precipitação Média (`mm`) | `ET` Média (`mm`) | Balanço Hídrico (`mm`) | `Tmax` Média (`°C`) | Regime Hídrico |
|---:|---:|---:|---:|---:|---|
| 2006 | 1.412,1 | 1.135,2 | **+276,9** | 26,61 | Superávit |
| **2007** | **735,8** | **1.287,8** | **-552,0** | **27,51** | **Seca Severa** |
| 2008 | 1.387,0 | 1.226,9 | +160,1 | 26,81 | Superávit |
| 2009 | 1.434,6 | 1.232,4 | +202,2 | 27,30 | Superávit |
| **2010** | **975,6** | **1.268,9** | **-293,4** | **27,36** | **Seca Moderada/Severa** |
| 2011 | 1.160,4 | 1.170,7 | -10,3 | 26,70 | Equilíbrio |
| **2012** | **952,9** | **1.281,1** | **-328,1** | **27,35** | **Seca Severa** |

- **Padrões temporais no crescimento (`Fato_Crescimento_Parcela`):**
  - No intervalo `2007 → 2008`, o balanço hídrico médio foi `-451,6 mm` e o pico de `VPD` foi `0,817 kPa`; o `ICA` médio observado foi `55,97 m³/ha/ano` em 2008, ante `68,59` em 2007 (ano em que o balanço médio foi `+444,2 mm`), e `52,62` em 2009.
  - No intervalo encerrado em 2011, o balanço hídrico médio foi `-248,5 mm`; o `ICA` observado foi `51,84 m³/ha/ano` e o `IMA`, `43,86 m³/ha/ano`.
  - No intervalo `2011 → 2012`, com balanço médio de `+81,1 mm`, o `ICA` observado foi `67,27 m³/ha/ano`.

Essas diferenças entre anos são descritivas e não permitem atribuir as mudanças de ICA ou IMA somente ao clima.

### 6.4 Sobrevivência entre Safras (`Ano_Plantio`) e Rotações (`ROT = 1` vs. `ROT = 2`)

- **Alto Fuste (1ª Rotação, `3.650` parcelas):** produtividade média superior (`IMA = 44,12 m³/ha/ano`) e altíssima sobrevivência por cova (**`98,60%`**).
- **Talhadia / Condução de Brotação (2ª Rotação, `1.485` parcelas):** `IMA` médio reduzido para `38,52 m³/ha/ano` e sobrevivência por cova de **`72,72%`** (queda de `25,9` pontos percentuais decorrente de falhas de brotação e mortalidade acumulada de cepas).
- **Evolução entre safras (`Ano_Plantio`):** safras mais antigas (1998–2001, com forte participação de 2ª rotação e idades médias de `75,6` a `102,8` meses) registram sobrevivência entre `71,13%` e `84,32%`, enquanto safras de 2003–2008 mantêm sobrevivência acima de `97%`.

### 6.5 Planejamento Tático de Colheita e Simulação Climática (`Fato_Prognose`)

A projeção de horizonte **`+12 meses`** gerada pelo modelo campeão **`hist_gradient_boosting` + `florestal_climatico_originais`** sobre a carteira mais recente de `1.812` parcelas (cenário `NORMAL`) segmenta o plano tático de colheita pela relação `ICA_previsto` vs. `IMA_previsto`:

A previsão do modelo é o volume futuro por hectare. `IMA_previsto` e `ICA_previsto` são derivados desse volume, da idade-alvo, do volume atual e do intervalo. Para a carteira futura, a idade-alvo é a idade atual mais 12 meses e o incremento corrente é a diferença entre volumes, pois o intervalo é de um ano. A regra de classe é aplicada nesta ordem: corte prioritário quando `ICA < IMA` e idade-alvo ≥ 60 meses; janela de maturação quando `ICA ≤ 1,15 × IMA` e idade-alvo ≥ 48 meses; demais casos ficam como “Manter em Crescimento”. Por isso, esse último rótulo quer dizer que as duas regras de prioridade não foram satisfeitas e pode aparecer em parcelas jovens mesmo quando `ICA < IMA`.

| Classificação (`prioridade_colheita`) | Parcelas (`NORMAL`) | % da Carteira | Volume Previsto Médio (`m³/ha`) | Ação Recomendada |
|---|---:|---:|---:|---|
| **Corte Prioritário (`ICA < IMA`)** | **772** | **42,6%** | **395,15** | Avaliar prioridade no planejamento de colheita |
| **Janela de Maturação (`ICA ≈ IMA`)** | **300** | **16,6%** | **343,05** | Monitorar para entrada na próxima janela operacional |
| **Manter em Crescimento (`ICA > IMA`)** | **740** | **40,8%** | **226,69** | Manter em campo (crescimento marginal ainda acima da média) |

- No histórico `OOF` (`3.262` pares), a classificação acompanha o perfil etário mais jovem da série completa (`1.989` em crescimento, `549` em maturação e `724` em corte prioritário).
- Entre os três regimes climáticos simulados (`NORMAL`: `317,73 m³/ha`; `CHUVOSO_P90`: `320,33 m³/ha`; `SECA_P10`: `321,25 m³/ha`), a amplitude média agregada é moderada (`~3,5 m³/ha`), refletindo o peso dominante do estoque inicial (`volumeha1`, `ba1`) e da radiação/evapotranspiração (`et_acum`, `rs_media`) em modelos treinados sobre observações históricas de campo.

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
| Data Warehouse carregado e validado | Concluído (`Fato_Prognose` com 8.698 reg., 0 órfãos) | `dw/schema.sql`, `dw/validate_dw.py`, `dw/bi_florestal.duckdb` |
| Mínimo de 5 dashboards respondendo às KPIs da Etapa 1 | Concluído (6 dashboards implementados) | `dashboards/app.py`, `dashboards/pages/p01..p06` |
| Análise temporal, categórica, tendências, geográfica, filtros e agregações | Concluído | `dashboards/` + `Dim_Localizacao` (`Lat/Lon`) |
| Análise dos principais resultados obtidos | Concluído (Descritivo + ML + Prognose) | Seções 4 e 6 deste relatório |
| Demonstração na ferramenta de BI | Disponível no repositório (`streamlit run dashboards/app.py`) | `dashboards/`; slides de apresentação citados em versões anteriores não estão no repositório atual |
| Organização do repositório | Concluído | Estrutura atual na raiz: `dados/`, `docs/`, `etl/`, `dw/`, `dashboards/`, `ml/`, `referencias/`, `README.md` |
