# BI Florestal & Prognose de Volume Comercial de Eucalipto

Projeto prático da disciplina **COM11075 – Tópicos Especiais em BD II** (UFES • CCENS • Departamento de Computação), voltado à implementação de uma arquitetura de **Business Intelligence (BI)** e **Machine Learning (ML)** aplicada ao planejamento de colheita florestal e à prognose de volume comercial de eucalipto integrada a variáveis climáticas.

---

## 1. Objetivos

- Integrar dados de **Inventário Florestal Contínuo (IFC)** e dados **meteorológicos diários (BR-DWGD)** em um **Data Warehouse** multidimensional (constelação de fatos).
- Construir um processo de **ETL reexecutável em Python**, com limpeza, padronização, integração espacial/temporal, tratamento de inconsistências e geração de logs de transformação.
- Disponibilizar:
  - **Camada analítica para BI:** banco **DuckDB** populado com as tabelas fato e dimensão para alimentar dashboards gerenciais.
  - **Camada analítica para ML:** datasets tratados em **CSV** para treinamento, validação e avaliação de modelos de previsão e prognose florestal utilizando o [`experimental-ml-framework`](https://github.com/aleerangel/experimental-ml-framework).

---

## 2. Bases de Dados Utilizadas

### 2.1 Inventário Florestal Contínuo (IFC) — *Base Privada*
- **Fonte:** empresa florestal privada com atuação na região de Virginópolis/MG (uso autorizado para fins acadêmicos, mantida fora do repositório via `.gitignore`).
- **Período:** 2006 a 2012, com ciclos de medição contínua (periodicidade anual, com intervalos entre 6 e 24 meses nos pares válidos).
- **Volume:** **180.278 registros** de fustes carregados em `Fato_Inventario_Fuste` e **3.262 pares válidos** de medição (`t1 -> t2`, **100 variáveis** enriquecidas) no dataset de prognose (`dados/processados/dataset_ml_prognose.csv`).
- **Principais variáveis:** `PROJETO`, `TALHAO`, `CICLO`, `ESPACAMENTO`, `MG`, `DATA_PLANTIO`, `DAP`, `AltObs`, `Volume_m3`, `Fuste`, `idade1`, `idade2`, `volumeha1`, `volumeha2`, `ba1`, `hd1`, `nha1`, `ima1`, `ima2`, `ica`, `sobrevivencia_pct`.
- **Coordenadas:** mapeamento espacial dos projetos em `dados/publicos/projetos_coordenadas.csv` (98 projetos).

### 2.2 Base Meteorológica BR-DWGD — *Base Pública*
- **Fonte:** *Brazilian Daily Weather Gridded Data* (BR-DWGD), desenvolvida por Alexandre Cândido Xavier (UFES).
- **Período extraído:** 2006 a 2012 (série mensal via `projects/ee-alexandrexavier/assets/BR-DWGD_Monthly`, **8.232 registros** brutos em `dados/publicos/br_dwgd_mensal.csv` e **7.980 registros** integrados em `Fato_Clima`).
- **Extração:** via **Google Earth Engine (GEE)** (`etl/extract_br_dwgd.py`) para os pontos de grade correspondentes aos projetos em Virginópolis/MG.
- **Variáveis:** precipitação (`pr`), evapotranspiração (`ET`, convertida de `mm/dia` para `mm/mês` no ETL), temperatura máxima (`Tmax`), temperatura mínima (`Tmin`), umidade relativa (`RH`), radiação solar (`Rs`) e velocidade do vento (`u2`), além de índices agroclimáticos derivados (`balanco_hidrico`, `indice_umidade`, `tmed`, `dtr`, `vpd`, `razao_agua_radiacao`).

---

## 3. KPIs e Perguntas Analíticas

### Principais KPIs
- **Volume Comercial Médio por Hectare:**
  $$\text{Volume Médio/ha} = \frac{\sum \text{Volume dos Fustes}}{\sum \text{Área das Parcelas}}$$
- **Incremento Médio Anual (IMA):**
  $$\text{IMA} = \frac{\text{volumeha}_2}{\text{idade}_2 / 12}$$
- **Incremento Corrente Anual (ICA):**
  $$\text{ICA} = \frac{\text{volumeha}_2 - \text{volumeha}_1}{(\text{idade}_2 - \text{idade}_1) / 12}$$
- **Taxa de Sobrevivência (%):**
  $$\text{Sobrevivência (\%)} = \left(\frac{\text{Árvores vivas em } t_2}{\text{Árvores inicialmente plantadas}}\right) \times 100$$
- **Balanço Hídrico Acumulado:**
  $$\text{Balanço Hídrico} = \sum (pr_t - ET_t)$$

### Perguntas Analíticas
1. Qual é o estoque de madeira disponível (volume/ha e área basal) por projeto, talhão, rotação, ciclo e material genético?
2. Em que idade ocorre o cruzamento entre **ICA** e **IMA** (ponto técnico de corte) para cada material genético e talhão?
3. Como períodos de déficit hídrico e extremos térmicos afetam o incremento volumétrico e a inclinação das curvas de crescimento?
4. Como evolui a mortalidade (redução de fustes/ha) ao longo da idade biológica e entre diferentes safras de plantio?
5. É possível prever o volume comercial futuro (prognose florestal) combinando variáveis dendrométricas e climáticas com modelos de Machine Learning?

---

## 4. Arquitetura da Solução e Modelo Multidimensional

### Fluxo da Arquitetura Final (Etapa 3)
1. **Fontes:** Planilhas IFC privadas (`.xlsx`) + série climática BR-DWGD extraída via Google Earth Engine (`.csv`) + coordenadas geográficas dos projetos (`dados/publicos/projetos_coordenadas.csv`).
2. **ETL (`Python` + `Pandas` + `NumPy`):** limpeza, padronização de datas e decimais, tratamento de nulos/outliers, geração de chaves substitutas (`SK_*`), integração espaço-temporal, expansão de volume por área basal, enriquecimento biométrico/agroclimático e carga no DuckDB.
3. **Armazenamento:**
   - **Data Warehouse (`DuckDB` — `dw/bi_florestal.duckdb`):** constelação de fatos evoluída com **`6` dimensões**, **`5` tabelas fato**, **`15` índices analíticos** e **`2` views de BI** (0 chaves órfãs nas 16 checagens de integridade).
   - **Datasets para ML (`CSV`):** base tratada `dados/processados/dataset_ml_prognose.csv` (`3.262` pares × `100` colunas) para treinamento e avaliação sob `5-fold GroupKFold` por `TALHAO`.
4. **Camada Analítica e Preditiva (`ML → BI`):**
   - **Machine Learning (`ml/`):** benchmark de **7 cenários × 9 modelos** (`63` configurações) utilizando o [`experimental-ml-framework`](https://github.com/aleerangel/experimental-ml-framework), com fundamentação em [`referencias/fundamentacao_modelos_prognose.md`](referencias/fundamentacao_modelos_prognose.md).
   - **Integração Preditiva (`Fato_Prognose`):** projeções *out-of-fold*, estoque futuro, prioridade de colheita e simulação climática gravados diretamente no DuckDB.
   - **Dashboards Interativos (`dashboards/` — `Streamlit + Plotly`):** camada de BI conectada diretamente ao DuckDB (`read_only=True`), composta por **6 painéis multipágina** (`p01_estoque_geografico.py` a `p06_colheita_simulacao.py`) cobrindo estoque e mapa geográfico, curvas ICA × IMA, monitoramento agroclimático (BR-DWGD), sobrevivência/qualidade de fuste/safras, auditoria científica de ML e planejamento tático de colheita com simulador climático.
     - **Interface e Usabilidade:** Design System *light-first* cartográfico (`.streamlit/config.toml` e `dashboards/core/theme.py`), tipografia tabular PT-BR (`formatting.py`), filtros globais persistentes com barra de chips ativos (`filters.py`), linhagem técnica sob demanda (`st.popover`) e tratamento defensivo de estados vazios.

> **Nota sobre a evolução arquitetural:** em relação à proposta inicial da Etapa 1 (`PostgreSQL` + `Power BI`), a arquitetura final consolidou-se em **`DuckDB` + `experimental-ml-framework` + `Streamlit/Plotly`**, garantindo 100% de reprodutibilidade local/multiplataforma, zero configuração de servidor e integração nativa entre BI descritivo e simulação preditiva. Os detalhes estão documentados em [`docs/relatorio_etapa3_resultados.md`](docs/relatorio_etapa3_resultados.md).

### Modelo Multidimensional (Constelação de Fatos Completa)
- **Dimensões (`6`):**
  - `Dim_Tempo` (`SK_Tempo`, `Data_Medicao`, `Ano_IFC`, `Ano`, `Mes`)
  - `Dim_Localizacao` (`SK_Localizacao`, `PROJETO`, `COD_TALHAO`, `TALHAO`, `Parcela`, `Area`, `AreaCorr`, `Latitude`, `Longitude`, `Ano_Plantio`)
  - `Dim_Idade` (`SK_Idade`, `IDADE`, `Idade_Anos`, `Fase_Desenvolvimento`, `ROT`, `CICLO`)
  - `Dim_Silvicultura` (`SK_Silvicultura`, `MG`, `ESPACAMENTO`)
  - `Dim_Fuste` (`SK_Fuste`, `Cova`, `Fuste`, `Fila`, `Codigos`)
  - `Dim_Cenario_Prognose` (`SK_Cenario_Prognose`, `tipo_registro`, `cenario_clima`, `scenario_id`, `model_id`, `horizonte_meses`)
- **Fatos (`5`):**
  - `Fato_Inventario_Fuste` (`180.278` registros): `SK_Tempo`, `SK_Idade`, `SK_Localizacao`, `SK_Silvicultura`, `SK_Fuste`, `DAP`, `AltObs`, `Volume_m3`
  - `Fato_Clima` (`7.980` registros): `SK_Tempo`, `SK_Localizacao`, `pr`, `ET`, `RH`, `u2`, `Rs`, `Tmax`, `Tmin`
  - `Fato_Inventario_Parcela` (`5.135` registros): agregação por parcela com volume expandido por área basal (`volumeha`), `ima`, `ba_ha`, `nha`, `hd`, contagens por código de fuste e `sobrevivencia_cova_pct`
  - `Fato_Crescimento_Parcela` (`3.262` registros): transições válidas `t1 → t2` com `ica`, `ima1`, `ima2`, `sobrevivencia_pct` e índices agroclimáticos no intervalo
  - `Fato_Prognose` (`8.698` registros vinculados a `4` cenários em `Dim_Cenario_Prognose`): camada preditiva `ML → BI` com `volumeha_atual`, `volumeha_real`, `volumeha_previsto`, `erro_m3ha`, `erro_pct`, `ima_previsto`, `ica_previsto` e `prioridade_colheita` (`3.262` OOF históricos + `3 × 1.812` projeções `+12m` sob `NORMAL`, `SECA_P10` e `CHUVOSO_P90`)
- **Views Analíticas (`2`):** `vw_clima_anual_projeto` e `vw_curvas_ica_ima`.

---

## 5. Tecnologias Empregadas

- **Linguagem:** Python (`3.12+`)
- **ETL & Análise de Dados:** `pandas`, `numpy`, `openpyxl`
- **Extração Climática:** `earthengine-api` (Google Earth Engine)
- **Data Warehouse (SGBD OLAP):** `DuckDB`
- **Machine Learning:** `scikit-learn`, `experimental-ml-framework`
- **Business Intelligence & Visualização:** `Streamlit`, `Plotly`

---

## 6. Estrutura do Repositório

```text
BI-florestal/
├── .gitignore                              # Regras de exclusão (dados privados, .venv, DuckDB, etc.)
├── README.md                               # Documentação principal do projeto
├── requirements.txt                        # Dependências Python (ETL, DuckDB, ML, Streamlit/Plotly)
├── dados/
│   ├── dados_florestais_brutos/            # [IGNORADO NO GIT] Planilhas privadas do IFC (2006–2012)
│   ├── publicos/                           # Coordenadas dos projetos e série mensal BR-DWGD (GEE)
│   └── processados/                        # [IGNORADO NO GIT] Staging, dataset ML, EDA e resultados ML
├── etl/
│   ├── extract_br_dwgd.py                  # Extração climática mensal via Google Earth Engine
│   ├── extract.py                          # Etapa Extract (leitura IFC bruto + BR-DWGD -> staging)
│   ├── transform.py                        # Etapa Transform (limpeza, padronização, parcelas e ML CSV)
│   ├── load.py                             # Etapa Load (carga no DuckDB + relatório de auditoria)
│   └── run_etl.py                          # Orquestrador completo (Extract -> Transform -> Load)
├── dw/
│   ├── schema.sql                          # DDL das 6 dimensões, 5 fatos, 15 índices e 2 views no DuckDB
│   ├── validate_dw.py                      # Auditoria pós-carga (contagens, 16 FKs, coordenadas e KPIs)
│   └── bi_florestal.duckdb                 # [IGNORADO NO GIT] Banco DuckDB gerado pelo ETL + ML
├── ml/
│   ├── config.py                           # Configurações de caminhos, alvo e colunas ignoradas
│   ├── modelos_catalogo.py                 # Catálogo de 9 modelos + IntraFoldMixedEncoder (OneHot/Scaler)
│   ├── 01_carregar_dados.py                # Carregamento imutável e prevenção de data leakage
│   ├── 02_analise_inicial.py               # Perfilamento inicial (Etapa 1B do framework)
│   ├── 03_explorar_features.py             # Associação atributo-alvo e matriz de multicolinearidade
│   ├── 04_definir_cenarios.py              # Catálogo de 7 cenários (5 FIXED + 2 DYNAMIC)
│   ├── 05_definir_modelos_particao.py      # Workspace do framework + 5-fold GroupKFold por TALHAO
│   ├── 06_executar_experimentos.py         # Benchmark completo (63 configs × 5 dobras = 315 ajustes)
│   ├── 07_analise_estatistica_campeao.py   # Holm-Bonferroni, fronteira de Pareto e seleção do campeão
│   └── 08_gerar_fato_prognose.py           # Permutation importance + carga de Fato_Prognose no DuckDB
├── .streamlit/
│   └── config.toml                         # Tema light-first cartográfico do Streamlit
├── dashboards/
│   ├── app.py                              # Entrypoint multipágina (st.navigation) e sidebar global
│   ├── core/
│   │   ├── db.py                           # Acesso read_only=True ao DuckDB e artefatos de ML
│   │   ├── theme.py                        # Design System, paleta acessível e layout Plotly PT-BR
│   │   ├── formatting.py                   # Formatação numérica PT-BR e nomes legíveis de ML
│   │   ├── filters.py                      # Filtros globais na sidebar (multiselect, pills, slider)
│   │   ├── components.py                   # Cabeçalho com popover de linhagem, KPIs, chips e empty state
│   │   ├── queries.py                      # Consultas SQL analíticas (KPIs e agregações DuckDB)
│   │   └── chart_queries.py                # Consultas SQL específicas das visualizações Plotly
│   └── pages/
│       ├── p01_estoque_geografico.py       # Dashboard 1: Estoque & Mapa Geográfico (Virginópolis/MG)
│       ├── p02_crescimento_ica_ima.py      # Dashboard 2: Dinâmica de Crescimento e Corte (ICA × IMA)
│       ├── p03_clima_resiliencia.py        # Dashboard 3: Monitoramento Agroclimático (BR-DWGD)
│       ├── p04_sobrevivencia_safras.py     # Dashboard 4: Sobrevivência, Fuste (N/D/F/M/Q/B) e Safras
│       ├── p05_auditoria_ml.py             # Dashboard 5: Auditoria Científica dos Modelos (ML)
│       └── p06_colheita_simulacao.py       # Dashboard 6: Colheita Tática (+12m) & Simulador Climático
├── apresentacoes/
│   ├── apresentacao_etapa2.html            # Slides da apresentação da Etapa 2 (ETL & DW)
│   └── apresentacao_etapa3.html            # Slides da defesa final (Etapa 3 • HTML/PDF)
├── referencias/
│   └── fundamentacao_modelos_prognose.md   # Fundamentação empírica e bibliográfica dos modelos de ML
└── docs/
    ├── Proposta_BI.pdf                     # Apresentação da Etapa 1 (Proposta & KPIs)
    ├── Trabalho 01-Arquitetura de BI.pdf   # Enunciado oficial do trabalho (COM11075)
    ├── modelo_estrela.pdf                  # Diagrama do modelo multidimensional base
    ├── relatorio_etl.md                    # Relatório auditável do ETL (antes × depois e carga)
    └── relatorio_etapa3_resultados.md      # Relatório técnico-gerencial da Etapa 3 (ML + BI + Insights)
```

---

## 7. Como Reproduzir e Executar a Solução

1. **Clonar o repositório:**
   ```bash
   git clone https://github.com/aleerangel/BI-florestal.git
   cd BI-florestal
   ```

2. **Criar e ativar o ambiente virtual:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Instalar as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Dados privados:**
   - Por restrição de confidencialidade, os arquivos brutos do inventário florestal (`dados/dados_florestais_brutos/*.xlsx`) não são versionados no GitHub. Para execução completa do ETL, posicione as planilhas nessa pasta localmente.
   - Os dados climáticos públicos (`dados/publicos/br_dwgd_mensal.csv`), as coordenadas (`dados/publicos/projetos_coordenadas.csv`) e todos os scripts do pipeline estão disponíveis no repositório.

5. **Executar o ETL e validar o Data Warehouse:**
   - **Execução completa (orquestrador):**
     ```bash
     python etl/run_etl.py
     python dw/validate_dw.py
     ```
   - **Execução modular etapa por etapa (`Extract -> Transform -> Load`):**
     ```bash
     python etl/extract.py
     python etl/transform.py
     python etl/load.py
     python dw/validate_dw.py
     ```

6. **Executar o pipeline de EDA, Machine Learning e carga de `Fato_Prognose`:**
   ```bash
   python ml/01_carregar_dados.py
   python ml/02_analise_inicial.py
   python ml/03_explorar_features.py
   python ml/04_definir_cenarios.py
   python ml/05_definir_modelos_particao.py
   python ml/06_executar_experimentos.py
   python ml/07_analise_estatistica_campeao.py
   python ml/08_gerar_fato_prognose.py
   python dw/validate_dw.py
   ```

7. **Iniciar os dashboards interativos (Streamlit + Plotly):**
   ```bash
   streamlit run dashboards/app.py
   # ou: .venv/bin/streamlit run dashboards/app.py (acesso em http://localhost:8501)
   ```

---

## 8. Checklist de Aderência ao Edital (`COM11075`)

- [x] **Bases de dados públicas/integradas e justificadas** (IFC + BR-DWGD/GEE, `docs/Proposta_BI.pdf`)
- [x] **KPIs e perguntas analíticas definidas** (5 KPIs e 5 perguntas analíticas)
- [x] **Modelo multidimensional implementado** (Constelação de Fatos: 6 dimensões + 5 fatos + 2 views em `dw/schema.sql`)
- [x] **Processo de ETL reexecutável em Python + auditoria pós-carga** (`etl/`, `dw/validate_dw.py`, `docs/relatorio_etl.md`)
- [x] **Benchmark de ML e camada preditiva (`Fato_Prognose`) carregada** (`ml/05..08`, `8.698` registros, `hist_gradient_boosting` campeão com `RMSE% = 7,77%`, `R² = 0,9708`)
- [x] **Mínimo de 5 dashboards interativos respondendo às KPIs** (`dashboards/app.py` + `pages/p01`..`p06`: 6 dashboards completos com filtros, mapa, séries temporais e simulação)
- [x] **Organização de pastas exigida no GitHub** (`dados/`, `docs/`, `etl/`, `dw/`, `ml/`, `dashboards/`, `apresentacoes/`, `referencias/`, `README.md`)
- [x] **Documentação final e slides da Etapa 3** (`docs/relatorio_etapa3_resultados.md`, `apresentacoes/apresentacao_etapa3.html`)
