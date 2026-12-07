# Fundamentação Empírica e Teórica para Seleção de Modelos de Prognose de Volume Comercial de Eucalipto

Este documento integra **(1)** o diagnóstico empírico obtido a partir dos artefatos de perfilamento e exploração gerados pelo [`experimental-ml-framework`](https://github.com/aleerangel/experimental-ml-framework) sobre a base `dataset_ml_prognose.csv` (`3.262` pares `t1 -> t2`, `100` colunas) e **(2)** o levantamento bibliográfico da literatura clássica e contemporânea de **Mensuração e Manejo Florestal no Brasil**, fundamentando cientificamente o protocolo de validação, as métricas de avaliação e o catálogo de algoritmos comparados na **Etapa 3**.

---

## 1. Diagnóstico Empírico dos Dados (Artefatos da Etapa 1 e Etapa 2 do Framework)

A inspeção quantitativa de `dados/processados/eda/dataset_profile.md`, `dataset_profile_summary.csv`, `exploratory_features.md` e `exploratory_target_associations.csv` evidencia cinco propriedades estruturais determinantes para a escolha dos algoritmos de regressão:

### 1.1 Comportamento Alométrico e Não-Linearidade Monotônica (`Spearman > Pearson`)
- O alvo `volumeha2` apresenta amplitude elevada ($8{,}17$ a $881{,}83\text{ m}^3\cdot\text{ha}^{-1}$, média $263{,}27$, mediana $245{,}00$, $\text{DP} = 120{,}50\text{ m}^3\cdot\text{ha}^{-1}$), refletindo diferentes estágios ontogenéticos do eucalipto ($26{,}35$ a $206{,}46$ meses em $t_2$).
- Nas variáveis transformadas biométricas, a correlação de postos (`Spearman`) supera consistentemente a correlação linear (`Pearson`) com o volume comercial futuro em escala bruta:
  - `ln_volumeha1` $\times$ `volumeha2`: `Spearman = +0,9791` vs. `Pearson = +0,8990`;
  - `ln_ba1` $\times$ `volumeha2`: `Spearman = +0,9706` vs. `Pearson = +0,8896`;
  - `invid2` ($1/I_2$) $\times$ `volumeha2`: `Spearman = -0,8857` vs. `Pearson = -0,8229`;
  - `razao_idade` ($I_1/I_2$) $\times$ `volumeha2`: `Spearman = +0,8185` vs. `Pearson = +0,7422`.
- **Implicação de modelagem:** relações entre área basal, altura dominante, idade recíproca e volume seguem leis alométricas multiplicativas/exponenciais (sigmóide de crescimento). Modelos puramente aditivos/lineares no espaço original tendem a subestimar ou superestimar extremos etários, exigindo **formulação log-linear no alvo (equação compatível do tipo Clutter)** ou **modelos não-lineares flexíveis**.

### 1.2 Multicolinearidade Severa nos Cenários Enriquecidos (`233 pares` com $|r| \ge 0{,}85$)
- O relatório exploratório identificou `233` pares de atributos com associação forte ($|r| \ge 0{,}85$), divididos em dois blocos:
  1. **Bloco dendrométrico:** `hd1` $\times$ `ht_max1` ($r = +0{,}9945$), `alt_media1` $\times$ `hd1` ($r = +0{,}9853$), `ba1` $\times$ `volumeha1` ($r = +0{,}9692$), `idade1` $\times$ `idade2` ($r = +0{,}9962$).
  2. **Bloco agroclimático:** `balanco_hidrico` $\times$ `indice_umidade` ($r = +0{,}9705$), `pr_acum` $\times$ `razao_agua_radiacao` ($r = +0{,}9836$), `rh_media` $\times$ `vpd_media` ($r = -0{,}8697$), além de correlações acima de $0{,}99$ nos deltas interanuais.
- **Implicação de modelagem:** Mínimos Quadrados Ordinários (OLS) sem penalização sofrem inflação de variância (VIF elevado) e inversão de sinais nos cenários amplos (`25` e `91` features). Por isso, a família linear requer **regularização $L_2$ (`Ridge`) e $L_1 + L_2$ (`ElasticNet`)**, ao passo que **ensembles de árvores de decisão (`Random Forest`, `Extra Trees`, `Gradient Boosting`)** particionam o espaço ortogonalmente sem instabilidade numérica sob colinearidade.

### 1.3 Natureza Condicional do Sinal Climático (Interação Genótipo $\times$ Ambiente $\times$ Idade)
- Univariadamente, `volumeha2` é fortemente ancorado pelo estoque preexistente `volumeha1` ($r = +0{,}9789$), enquanto variáveis meteorológicas no intervalo $[t_1, t_2]$ apresentam correlações marginais diretas modestas (`media_Rs = 0,273`, `u2_1 = 0,243`, `media_vpd = 0,196`, `pr_acum = 0,079`).
- Entretanto, o cruzamento preditor $\times$ preditor revela forte acoplamento ecofisiológico e espacial: `PROJETO` $\times$ `media_Tmax` ($\eta = 0{,}9858$), `PROJETO` $\times$ `media_tmed` ($\eta = 0{,}9834$), `MG` $\times$ `delta_dtr` ($\eta = 0{,}8680$) e `MG` $\times$ `ROT` ($\eta = 0{,}8623$). Ou seja, o déficit hídrico (`balanco_hidrico` chegou a $-830\text{ mm}$ nos intervalos mais secos!) e o déficit de pressão de vapor (`VPD`) modulam a **taxa de incremento periódico ($\Delta V = V_2 - V_1$)** de maneira dependente da idade fisiológica e da plasticidade clonal (`MG`).
- **Implicação de modelagem:** capturar o efeito do clima exige modelos capazes de representar **interações não-lineares de ordem superior** sem especificação manual de termos cruzados: **Gradient Boosting**, **Random Forest / Extra Trees**, **Support Vector Regression (`SVR-RBF`)** e **Redes Neurais Artificiais (`MLP`)**.

### 1.4 Disparidade de Escalas (`W1_SCALE_DISPARITY = 1,3e+05`) e Esparsidade Categórica
- O perfilamento apontou três variáveis categóricas de cardinalidade relevante (`MG`: 90 clones/materiais; `PROJETO`: 88 fazendas/projetos; `ESPACAMENTO`: 9 arranjos espaciais) e razão de escalas numéricas de $1{,}3 \times 10^5$ (ex.: `invid2` $\sim 10^{-2}$ vs. `pr_acum` e `nha1` $\sim 10^3$).
- Após codificação `one_hot` estritamente intra-fold, os cenários completos expandem para cerca de `260` colunas.
- **Implicação de modelagem:**
  - Algoritmos baseados exclusivamente em distância euclidiana local (como `KNN`) degradam sob alta dimensionalidade esparsa (*curse of dimensionality*), sendo preteridos em favor de estimadores globais regularizados ou baseados em árvores.
  - Estimadores sensíveis à escala dos gradientes ou produtos internos (`Ridge`, `ElasticNet`, `SVR`, `MLP` e o regressor biométrico log-linear) **devem operar obrigatoriamente com padronização `StandardScaler` ajustada exclusivamente na dobra de treino** (`TwoLayerPreprocessingSpec`).

### 1.5 Dependência Espacial/Hierárquica por Talhão (`715` grupos)
- Parcelas permanentes medidas repetidamente dentro de um mesmo `TALHAO` compartilham microclima, solo, histórico silvicultural e genética. Um `KFold` aleatório simples vazaria pares do mesmo talhão entre treino e teste, inflando artificialmente o $R^2$.
- **Implicação de validação:** o particionamento `GROUP_KFOLD` (`n_splits = 5`) agrupado por `TALHAO` avalia a capacidade real de **prognose operacional em talhões não vistos**.

---

## 2. Síntese Teórica da Literatura de Mensuração Florestal e IA no Brasil

### 2.1 Modelos Biométricos Clássicos de Povoamento Total (Sistema de Clutter)
Na silvicultura industrial brasileira de *Eucalyptus* spp., o paradigma histórico de prognose em nível de povoamento é o modelo compatível de crescimento e produção proposto por **Clutter (1963)** e difundido no Brasil por **Campos & Leite (2017)**. Em sua forma funcional reduzida para projeção volumétrica direta, o logaritmo natural do volume futuro $\ln(V_2)$ é expresso como combinação linear de transformações recíprocas da idade, área basal inicial e sítio/altura dominante:

$$\ln(V_2) = \beta_0 + \beta_1 \left(\frac{1}{I_2}\right) + \beta_2 \left(\frac{I_1}{I_2}\right)\ln(B_1) + \beta_3 H_{d1} + \beta_4 \left(1 - \frac{I_1}{I_2}\right) + \varepsilon$$

- **Pontos fortes:** interpretabilidade biológica direta (assíntota superior, ponto de inflexão e compatibilidade matemática quando $I_2 \to I_1$).
- **Limitações apontadas na literatura:** rigidez funcional paramétrica, sensibilidade a pressupostos de normalidade/homocedasticidade, viés de retransformação logarítmica (discrepância de Meyer) e dificuldade de incorporar dezenas de covariáveis climáticas e genéticas sem sobreparametrização (**Castro et al., 2013**; **Binoti et al., 2015**).

### 2.2 Redes Neurais Artificiais (`MLP`) e Regressão por Vetores de Suporte (`SVR`)
A escola brasileira de biometria florestal (UFV, UFLA, UFPR, ESALQ/USP) consolidou a transição para Inteligência Computacional a partir da década de 2010:
- **Redes Neurais Artificiais (`Multilayer Perceptron — MLP`):** estudos seminais de **Castro et al. (2013)** e **Binoti, Binoti & Leite (2014, 2015)** demonstraram que arquiteturas `MLP` aplicadas a dados de Inventário Florestal Contínuo (IFC) de eucalipto em Minas Gerais reduzem o erro padrão da estimativa (`RMSE%`) frente ao modelo de Clutter, assimilando variáveis categóricas (clone, projeto, ciclo) e contínuas em uma única rede sem necessidade de ajuste estratificado por clone.
- **Support Vector Regression (`SVR` com kernel `RBF`):** avaliado por **Cordeiro et al. (2015)**, **Corte et al. (2020)** e **Freitas et al. (2020)**, destaca-se pela minimização do risco estrutural ($\varepsilon$-insensitive loss), gerando superfícies suaves e resistentes a outliers em bases dendrométricas de tamanho moderado ($10^3$–$10^4$ parcelas).

### 2.3 Ensembles Baseados em Árvores (`Random Forest`, `Extra Trees` e `Gradient Boosting`) Integrados ao Clima
Na literatura recente de silvicultura de precisão e modelagem ecofisiológica híbrida (**Alcântara et al., 2018**; **Freitas et al., 2020**; **Corte et al., 2020**; **Rocha et al., 2021**):
- **Random Forest (`RF`) e Extremely Randomized Trees (`Extra Trees`):** reduzem a variância por *bagging* e subamostragem aleatória de preditores, apresentando altíssima estabilidade frente à multicolinearidade climática e fornecendo medidas diretas de importância preditiva, alcançando tipicamente $R^2 \in [0{,}85;\, 0{,}97]$ e $\text{RMSE\%} < 12\%$ em prognose de eucalipto.
- **Gradient Boosting (`HistGradientBoosting` / `GBM`):** constrói árvores aditivas sequenciais ajustadas aos pseudo-resíduos da etapa anterior. Em problemas onde um preditor dominante (`volumeha1` / `ba1`) explica ~90% da variância bruta e **as variáveis agroclimáticas (`balanco_hidrico`, `VPD`, `Rs`, `Tmax`) explicam os resíduos de crescimento**, o *boosting* de gradiente é teoricamente o mecanismo mais poderoso para capturar ganhos incrementais de acurácia.

### 2.4 Critérios Clássicos de Avaliação na Literatura Florestal Brasileira
Conforme **Campos & Leite (2017)**, modelos de prognose florestal não devem ser julgados apenas pelo $R^2$ ou `RMSE` absoluto, mas obrigatoriamente pelo conjunto:
1. **Erro Quadrático Médio Relativo (`RMSE%` / `rmse_rel_pct`):** métrica primária de precisão percentual em relação ao volume médio observado;
2. **Erro Médio / Viés (`MBE` / `mbe` em $\text{m}^3\cdot\text{ha}^{-1}$):** audita tendências sistemáticas de superestimação ou subestimação do estoque global da floresta;
3. **Erro Absoluto Médio (`MAE`) e Coeficiente de Determinação ($R^2$ / `Pearson`):** robustez a erros extremos e aderência global;
4. **Análise gráfica de dispersão `Realizado × Previsto` e distribuição de resíduos** ao longo das classes de idade e regimes hídricos.

---

## 3. Catálogo Experimental Selecionado para a Etapa 3

Combinando o diagnóstico empírico (Seção 1) e o referencial teórico (Seção 2), selecionamos **9 especificações de modelos** para avaliação cruzada contra os **7 cenários de atributos** (`63` configurações experimentais sob `5-fold GroupKFold` por `TALHAO`):

| # | `model_id` | Algoritmo / Especificação | Justificativa Científica e Papel no Benchmark | Escalonamento Intra-Fold |
|---:|---|---|---|---|
| 1 | `dummy_mean` | `DummyBaselineModel(strategy='mean')` | Linha de base ingênua (prediz a média do treino na dobra) para ancorar o ganho real de todos os modelos. | `NONE` |
| 2 | `clutter_log_ridge` | `TransformedTargetRegressor(Ridge, func=ln, inverse_func=exp)` | **Referência Biométrica Clássica (Clutter, 1963):** modela $\ln(V_2)$ linearmente nos preditores (capturando alometria multiplicativa) com regularização leve $L_2$ para estabilidade em todos os 7 cenários. | `STANDARD` |
| 3 | `ridge_linear` | `Ridge(alpha=10.0)` | Modelo linear aditivo penalizado ($L_2$) para testar o efeito direto de controlar as 233 colinearidades sem transformação logarítmica no alvo. | `STANDARD` |
| 4 | `elasticnet_linear` | `ElasticNet(alpha=0.5, l1_ratio=0.5)` | Regressão linear esparsa ($L_1 + L_2$), avaliando seleção automática de variáveis frente à alta cardinalidade de `MG` e `PROJETO`. | `STANDARD` |
| 5 | `svr_rbf` | `SVR(kernel='rbf', C=100.0, epsilon=2.0)` | **Kernel Não-Linear (Corte et al., 2020):** aproxima superfícies suaves de crescimento com perda $\varepsilon$-insensível robusta a ruídos de inventário. | `STANDARD` |
| 6 | `mlp_ann` | `MLPRegressor(hidden_layer_sizes=(64, 32), early_stopping=True)` | **Tradição de IA Florestal Brasileira (Castro et al., 2013; Binoti et al., 2015):** rede neural *Multilayer Perceptron* capaz de aprender representações conjuntas genótipo-ambiente. | `STANDARD` |
| 7 | `random_forest` | `RandomForestRegressor(n_estimators=300, min_samples_leaf=2)` | **Top Literatura Florestal (Bagging):** conjunto de árvores não correlacionadas imune à colinearidade e outliers. | `NONE` |
| 8 | `extra_trees` | `ExtraTreesRegressor(n_estimators=300, min_samples_leaf=2)` | **Ensemble Extremamente Aleatorizado:** reduz variância em espaços mistos (contínuos + *one-hot* de clones/projetos). | `NONE` |
| 9 | `hist_gradient_boosting` | `HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05)` | **Top Literatura Tabular/Clima (Boosting):** ajuste sequencial de resíduos, ideal para extrair o efeito climático marginal sobre o incremento volumétrico. | `NONE` |

---

## 4. Referências Bibliográficas

1. **ALLEN, R. G.; PEREIRA, L. S.; RAES, D.; SMITH, M.** *Crop evapotranspiration: Guidelines for computing crop water requirements*. FAO Irrigation and Drainage Paper 56. Rome: FAO, 1998. 300 p.
2. **ALCÂNTARA, A. E. M.; SANTOS, A. C. A.; SILVA, M. L.; BINOTI, D. H. B.; SOARES, C. P. B.; LEITE, H. G.** Use of artificial neural networks to assess yield projection and average production of *Eucalyptus* stands. *African Journal of Agricultural Research*, v. 13, n. 42, p. 2285–2297, 2018.
3. **BINOTI, D. H. B.; BINOTI, M. L. M. S.; LEITE, H. G.** Configuração de redes neurais artificiais para estimação do volume de árvores. *Ciência da Madeira (Brazilian Journal of Wood Science)*, v. 5, n. 1, p. 58–67, 2014.
4. **BINOTI, M. L. M. S.; BINOTI, D. H. B.; LEITE, H. G.; GARCIA, S. L. R.; FERREIRA, M. Z.; RODE, R.; SILVA, A. A. L.** Redes neurais artificiais para prognose da produção de povoamentos não desbastados de eucalipto. *Revista Árvore*, Viçosa, v. 39, n. 4, p. 641–649, 2015.
5. **CAMPOS, J. C. C.; LEITE, H. G.** *Mensuração Florestal: Perguntas e Respostas*. 5. ed. atual. e ampl. Viçosa, MG: Editora UFV, 2017. 636 p.
6. **CASTRO, R. V. O.; SOARES, C. P. B.; LEITE, H. G.; SOUZA, A. L.; NOGUEIRA, G. S.; MARTINS, F. B.** Individual growth model for *Eucalyptus* stands in Brazil using artificial neural network. *ISRN Forestry*, v. 2013, ID 196832, 2013.
7. **CASTRO, R. V. O.; SOARES, C. P. B.; MARTINS, F. B.; LEITE, H. G.** Crescimento e produção de plantios comerciais de eucalipto estimados por duas categorias de modelos. *Pesquisa Agropecuária Brasileira (PAB)*, Brasília, v. 48, n. 3, p. 287–295, 2013.
8. **CLUTTER, J. L.** Compatible growth and yield models for loblolly pine. *Forest Science*, v. 9, n. 3, p. 354–371, 1963.
9. **CORTE, A. P. D.; SOUZA, D. V.; REX, F. E.; SANQUETTA, C. R.; MOHAN, M.; SILVA, C. A. et al.** Forest inventory with high-density UAV-Lidar: Machine learning approaches for predicting individual tree attributes. *Computers and Electronics in Agriculture*, v. 179, 105815, 2020.
10. **FREITAS, E. C. S.; PAIVA, H. N.; NEVES, J. C. L.; MARCATTI, G. E.; LEITE, H. G.** Modeling of *Eucalyptus* productivity with artificial neural networks and machine learning algorithms based on climate and soil variables. *Scientia Forestalis*, Piracicaba, v. 48, n. 128, e3265, 2020.
11. **XAVIER, A. C.; SCANLON, B. R.; KING, C. W.; ALVES, A. I.** New improved Brazilian daily weather gridded data (1961–2020). *International Journal of Climatology*, v. 42, n. 16, p. 8390–8404, 2022.
