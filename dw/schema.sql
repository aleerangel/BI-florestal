-- Data Warehouse Florestal & Climático (Constelação de Fatos - DuckDB)
-- Baseado em modelo_estrela.pdf e Proposta_BI.pdf

-- ============================================================================
-- DIMENSÕES CONFORMADAS
-- ============================================================================

CREATE TABLE IF NOT EXISTS Dim_Tempo (
    SK_Tempo INTEGER PRIMARY KEY,
    Data_Medicao DATE NOT NULL,
    Ano_IFC INTEGER,
    Ano INTEGER NOT NULL,
    Mes INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS Dim_Idade (
    SK_Idade INTEGER PRIMARY KEY,
    IDADE DOUBLE NOT NULL,
    Idade_Anos INTEGER NOT NULL,
    Fase_Desenvolvimento VARCHAR NOT NULL,
    ROT INTEGER,
    CICLO INTEGER
);

CREATE TABLE IF NOT EXISTS Dim_Localizacao (
    SK_Localizacao INTEGER PRIMARY KEY,
    PROJETO VARCHAR NOT NULL,
    COD_TALHAO VARCHAR,
    TALHAO VARCHAR,
    Parcela INTEGER,
    Area DOUBLE,
    AreaCorr DOUBLE,
    Latitude DOUBLE,
    Longitude DOUBLE,
    Ano_Plantio INTEGER
);

CREATE TABLE IF NOT EXISTS Dim_Silvicultura (
    SK_Silvicultura INTEGER PRIMARY KEY,
    MG VARCHAR NOT NULL,
    ESPACAMENTO VARCHAR
);

CREATE TABLE IF NOT EXISTS Dim_Fuste (
    SK_Fuste INTEGER PRIMARY KEY,
    Cova INTEGER NOT NULL,
    Fuste INTEGER NOT NULL,
    Fila INTEGER NOT NULL,
    Codigos VARCHAR
);

-- ============================================================================
-- TABELAS FATO (CONSTELAÇÃO DE FATOS)
-- ============================================================================

CREATE TABLE IF NOT EXISTS Fato_Inventario_Fuste (
    SK_Tempo INTEGER NOT NULL REFERENCES Dim_Tempo(SK_Tempo),
    SK_Idade INTEGER NOT NULL REFERENCES Dim_Idade(SK_Idade),
    SK_Localizacao INTEGER NOT NULL REFERENCES Dim_Localizacao(SK_Localizacao),
    SK_Silvicultura INTEGER NOT NULL REFERENCES Dim_Silvicultura(SK_Silvicultura),
    SK_Fuste INTEGER NOT NULL REFERENCES Dim_Fuste(SK_Fuste),
    DAP DOUBLE,
    AltObs DOUBLE,
    Volume_m3 DOUBLE
);

CREATE TABLE IF NOT EXISTS Fato_Clima (
    SK_Tempo INTEGER NOT NULL REFERENCES Dim_Tempo(SK_Tempo),
    SK_Localizacao INTEGER NOT NULL REFERENCES Dim_Localizacao(SK_Localizacao),
    pr DOUBLE,
    ET DOUBLE,
    RH DOUBLE,
    u2 DOUBLE,
    Rs DOUBLE,
    Tmax DOUBLE,
    Tmin DOUBLE
);

-- Fato agregado de parcela (corrige viés de cubagem 2006-2010 por expansão de área basal)
CREATE TABLE IF NOT EXISTS Fato_Inventario_Parcela (
    SK_Tempo INTEGER NOT NULL REFERENCES Dim_Tempo(SK_Tempo),
    SK_Idade INTEGER NOT NULL REFERENCES Dim_Idade(SK_Idade),
    SK_Localizacao INTEGER NOT NULL REFERENCES Dim_Localizacao(SK_Localizacao),
    SK_Silvicultura INTEGER NOT NULL REFERENCES Dim_Silvicultura(SK_Silvicultura),
    n_fustes_total INTEGER,
    n_fustes_vivos INTEGER,
    n_covas INTEGER,
    n_normal INTEGER,
    n_falha INTEGER,
    n_morta INTEGER,
    n_dominante INTEGER,
    n_bifurcada INTEGER,
    n_quebrada INTEGER,
    sobrevivencia_cova_pct DOUBLE,
    dap_medio DOUBLE,
    dap_std DOUBLE,
    alt_media DOUBLE,
    hd DOUBLE,
    ba_ha DOUBLE,
    nha DOUBLE,
    vol_medido_m3 DOUBLE,
    vol_expandido_m3 DOUBLE,
    volumeha DOUBLE,
    ima DOUBLE
);

-- Fato de transições consecutivas (t1 -> t2) para análise de ICA x IMA e Clima
CREATE TABLE IF NOT EXISTS Fato_Crescimento_Parcela (
    SK_Tempo_1 INTEGER NOT NULL REFERENCES Dim_Tempo(SK_Tempo),
    SK_Tempo_2 INTEGER NOT NULL REFERENCES Dim_Tempo(SK_Tempo),
    SK_Idade_1 INTEGER NOT NULL REFERENCES Dim_Idade(SK_Idade),
    SK_Idade_2 INTEGER NOT NULL REFERENCES Dim_Idade(SK_Idade),
    SK_Localizacao INTEGER NOT NULL REFERENCES Dim_Localizacao(SK_Localizacao),
    SK_Silvicultura INTEGER NOT NULL REFERENCES Dim_Silvicultura(SK_Silvicultura),
    idade1 DOUBLE,
    idade2 DOUBLE,
    dt_meses DOUBLE,
    volumeha1 DOUBLE,
    volumeha2 DOUBLE,
    ba1 DOUBLE,
    nha1 DOUBLE,
    ima1 DOUBLE,
    ima2 DOUBLE,
    ica DOUBLE,
    sobrevivencia_pct DOUBLE,
    pr_acum DOUBLE,
    et_acum DOUBLE,
    balanco_hidrico DOUBLE,
    indice_umidade DOUBLE,
    tmed_media DOUBLE,
    tmax_media DOUBLE,
    tmin_media DOUBLE,
    vpd_media DOUBLE
);

-- ============================================================================
-- CAMADA PREDITIVA (ML -> BI: populada na Fase 3)
-- ============================================================================

CREATE TABLE IF NOT EXISTS Dim_Cenario_Prognose (
    SK_Cenario_Prognose INTEGER PRIMARY KEY,
    tipo_registro VARCHAR NOT NULL,
    cenario_clima VARCHAR NOT NULL,
    scenario_id VARCHAR NOT NULL,
    model_id VARCHAR NOT NULL,
    horizonte_meses INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS Fato_Prognose (
    SK_Cenario_Prognose INTEGER NOT NULL REFERENCES Dim_Cenario_Prognose(SK_Cenario_Prognose),
    SK_Tempo_Ref INTEGER NOT NULL REFERENCES Dim_Tempo(SK_Tempo),
    SK_Idade_Ref INTEGER NOT NULL REFERENCES Dim_Idade(SK_Idade),
    SK_Localizacao INTEGER NOT NULL REFERENCES Dim_Localizacao(SK_Localizacao),
    SK_Silvicultura INTEGER NOT NULL REFERENCES Dim_Silvicultura(SK_Silvicultura),
    idade_ref DOUBLE,
    idade_alvo DOUBLE,
    volumeha_atual DOUBLE,
    volumeha_real DOUBLE,
    volumeha_previsto DOUBLE,
    erro_m3ha DOUBLE,
    erro_pct DOUBLE,
    ima_previsto DOUBLE,
    ica_previsto DOUBLE,
    prioridade_colheita VARCHAR
);

-- ============================================================================
-- ÍNDICES ANALÍTICOS PARA OTIMIZAÇÃO DE JOINS E AGREGAÇÕES
-- ============================================================================

CREATE INDEX IF NOT EXISTS idx_inv_tempo ON Fato_Inventario_Fuste (SK_Tempo);
CREATE INDEX IF NOT EXISTS idx_inv_loc ON Fato_Inventario_Fuste (SK_Localizacao);
CREATE INDEX IF NOT EXISTS idx_inv_idade ON Fato_Inventario_Fuste (SK_Idade);
CREATE INDEX IF NOT EXISTS idx_inv_silv ON Fato_Inventario_Fuste (SK_Silvicultura);
CREATE INDEX IF NOT EXISTS idx_inv_fuste ON Fato_Inventario_Fuste (SK_Fuste);

CREATE INDEX IF NOT EXISTS idx_clima_tempo ON Fato_Clima (SK_Tempo);
CREATE INDEX IF NOT EXISTS idx_clima_loc ON Fato_Clima (SK_Localizacao);

CREATE INDEX IF NOT EXISTS idx_parc_tempo ON Fato_Inventario_Parcela (SK_Tempo);
CREATE INDEX IF NOT EXISTS idx_parc_loc ON Fato_Inventario_Parcela (SK_Localizacao);
CREATE INDEX IF NOT EXISTS idx_parc_idade ON Fato_Inventario_Parcela (SK_Idade);
CREATE INDEX IF NOT EXISTS idx_parc_silv ON Fato_Inventario_Parcela (SK_Silvicultura);

CREATE INDEX IF NOT EXISTS idx_cresc_loc ON Fato_Crescimento_Parcela (SK_Localizacao);
CREATE INDEX IF NOT EXISTS idx_cresc_silv ON Fato_Crescimento_Parcela (SK_Silvicultura);
CREATE INDEX IF NOT EXISTS idx_prog_cen ON Fato_Prognose (SK_Cenario_Prognose);
CREATE INDEX IF NOT EXISTS idx_prog_loc ON Fato_Prognose (SK_Localizacao);

-- ============================================================================
-- VIEWS ANALÍTICAS PARA BI
-- ============================================================================

CREATE OR REPLACE VIEW vw_clima_anual_projeto AS
SELECT
    l.PROJETO,
    l.Latitude,
    l.Longitude,
    t.Ano,
    ROUND(SUM(c.pr), 2) AS pr_anual_mm,
    ROUND(SUM(c.ET), 2) AS et_anual_mm,
    ROUND(SUM(c.pr - c.ET), 2) AS balanco_hidrico_mm,
    ROUND(SUM(c.pr) / NULLIF(SUM(c.ET), 0), 4) AS indice_umidade,
    ROUND(AVG(c.Tmax), 2) AS tmax_media_c,
    ROUND(AVG(c.Tmin), 2) AS tmin_media_c,
    ROUND(AVG((c.Tmax + c.Tmin) / 2.0), 2) AS tmed_media_c,
    ROUND(AVG(c.Tmax - c.Tmin), 2) AS dtr_media_c,
    ROUND(AVG(c.RH), 2) AS rh_media_pct,
    ROUND(AVG(c.Rs), 2) AS rs_media,
    ROUND(AVG(c.u2), 2) AS u2_media
FROM Fato_Clima c
JOIN Dim_Tempo t ON c.SK_Tempo = t.SK_Tempo
JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
GROUP BY l.PROJETO, l.Latitude, l.Longitude, t.Ano;

CREATE OR REPLACE VIEW vw_curvas_ica_ima AS
SELECT
    i2.ROT,
    i2.CICLO,
    s.MG,
    s.ESPACAMENTO,
    CAST(FLOOR(c.idade2 / 12.0) AS INTEGER) AS classe_idade_anos,
    COUNT(*) AS n_pares,
    ROUND(AVG(c.volumeha2), 2) AS volumeha_medio,
    ROUND(AVG(c.ima2), 2) AS ima_medio,
    ROUND(AVG(c.ica), 2) AS ica_medio,
    ROUND(AVG(c.sobrevivencia_pct), 2) AS sobrevivencia_media_pct
FROM Fato_Crescimento_Parcela c
JOIN Dim_Idade i2 ON c.SK_Idade_2 = i2.SK_Idade
JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
GROUP BY i2.ROT, i2.CICLO, s.MG, s.ESPACAMENTO, CAST(FLOOR(c.idade2 / 12.0) AS INTEGER);
