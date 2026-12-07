"""Consultas SQL parametrizadas para os KPIs e painéis do BI Florestal."""

from __future__ import annotations

import pandas as pd

from dashboards.core.db import load_champion_info, load_ml_matrix, query_df
from dashboards.core.filters import GlobalFilters, build_where_clause


def get_p1_kpis(filters: GlobalFilters) -> dict[str, float | int]:
    """KPIs de estoque madeireiro a partir de Fato_Inventario_Parcela."""
    where_sql, params = build_where_clause(filters)
    df = query_df(
        f"""
        SELECT
            COUNT(*) AS n_parcelas,
            COUNT(DISTINCT l.TALHAO) AS n_talhoes,
            COUNT(DISTINCT l.PROJETO) AS n_projetos,
            COALESCE(SUM(p.n_fustes_vivos), 0) AS n_fustes_vivos,
            ROUND(AVG(p.volumeha), 2) AS volumeha_medio,
            ROUND(AVG(p.ba_ha), 2) AS ba_ha_medio,
            ROUND(AVG(p.hd), 2) AS hd_medio
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_sql}
        """,
        params,
    )
    row = df.iloc[0]
    return {
        "n_parcelas": int(row["n_parcelas"] or 0),
        "n_talhoes": int(row["n_talhoes"] or 0),
        "n_projetos": int(row["n_projetos"] or 0),
        "n_fustes_vivos": int(row["n_fustes_vivos"] or 0),
        "volumeha_medio": float(row["volumeha_medio"] or 0.0),
        "ba_ha_medio": float(row["ba_ha_medio"] or 0.0),
        "hd_medio": float(row["hd_medio"] or 0.0),
    }


def get_p2_kpis(filters: GlobalFilters) -> dict[str, float | int | str]:
    """KPIs de crescimento (ICA x IMA) a partir de Fato_Crescimento_Parcela."""
    where_sql, params = build_where_clause(filters)
    df = query_df(
        f"""
        SELECT
            COUNT(*) AS n_pares,
            ROUND(AVG(c.ima2), 2) AS ima_medio,
            ROUND(AVG(c.ica), 2) AS ica_medio,
            ROUND(100.0 * AVG(CASE WHEN c.ica < c.ima2 THEN 1.0 ELSE 0.0 END), 1) AS pct_pos_pico
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_sql}
        """,
        params,
    )
    curva = query_df(
        f"""
        SELECT
            CAST(FLOOR(c.idade2 / 12.0) AS INTEGER) AS idade_anos,
            AVG(c.ima2) AS ima,
            AVG(c.ica) AS ica
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_sql}
        GROUP BY 1
        HAVING COUNT(*) >= 5
        ORDER BY 1
        """,
        params,
    )
    cruzamento = "N/D"
    if not curva.empty:
        pos = curva[curva["ica"] <= curva["ima"]]
        if not pos.empty:
            ano_c = int(pos.iloc[0]["idade_anos"])
            cruzamento = f"~{ano_c} anos ({ano_c * 12}m)"

    row = df.iloc[0]
    return {
        "n_pares": int(row["n_pares"] or 0),
        "ima_medio": float(row["ima_medio"] or 0.0),
        "ica_medio": float(row["ica_medio"] or 0.0),
        "pct_pos_pico": float(row["pct_pos_pico"] or 0.0),
        "cruzamento": cruzamento,
    }


def get_p3_kpis(filters: GlobalFilters) -> dict[str, float | int]:
    """KPIs agroclimáticos a partir de Fato_Clima e Fato_Crescimento_Parcela."""
    where_cli, params_cli = build_where_clause(
        filters, tempo_alias="t", loc_alias="l", idade_alias=None, silv_alias=None, ano_col="Ano"
    )
    df_cli = query_df(
        f"""
        WITH proj_ano AS (
            SELECT
                l.PROJETO,
                t.Ano,
                SUM(c.pr) AS pr_anual,
                SUM(c.ET) AS et_anual,
                SUM(c.pr - c.ET) AS balanco_anual,
                AVG(c.Tmax) AS tmax_media
            FROM Fato_Clima c
            JOIN Dim_Tempo t ON c.SK_Tempo = t.SK_Tempo
            JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
            WHERE {where_cli}
            GROUP BY l.PROJETO, t.Ano
        ),
        resumo_ano AS (
            SELECT
                Ano,
                AVG(pr_anual) AS pr_m,
                AVG(et_anual) AS et_m,
                AVG(balanco_anual) AS bal_m,
                AVG(tmax_media) AS tmax_m
            FROM proj_ano
            GROUP BY Ano
        )
        SELECT
            ROUND(AVG(pr_m), 1) AS pr_anual_media,
            ROUND(AVG(et_m), 1) AS et_anual_media,
            ROUND(AVG(bal_m), 1) AS balanco_medio,
            ROUND(AVG(tmax_m), 2) AS tmax_media,
            SUM(CASE WHEN bal_m < -200 THEN 1 ELSE 0 END) AS anos_seca
        FROM resumo_ano
        """,
        params_cli,
    )
    where_cresc, params_cresc = build_where_clause(filters)
    df_vpd = query_df(
        f"""
        SELECT ROUND(AVG(c.vpd_media), 3) AS vpd_medio
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_cresc}
        """,
        params_cresc,
    )
    row = df_cli.iloc[0]
    vpd_val = df_vpd.iloc[0]["vpd_medio"]
    return {
        "pr_anual_media": float(row["pr_anual_media"] or 0.0),
        "et_anual_media": float(row["et_anual_media"] or 0.0),
        "balanco_medio": float(row["balanco_medio"] or 0.0),
        "anos_seca": int(row["anos_seca"] or 0),
        "vpd_medio": float(vpd_val if pd.notna(vpd_val) else 0.0),
    }


def get_p4_kpis(filters: GlobalFilters) -> dict[str, float | int]:
    """KPIs de sobrevivência, densidade e qualidade de fuste."""
    where_sql, params = build_where_clause(filters)
    df = query_df(
        f"""
        SELECT
            ROUND(AVG(p.sobrevivencia_cova_pct), 2) AS sobrev_media,
            ROUND(AVG(p.nha), 0) AS nha_medio,
            ROUND(100.0 * SUM(p.n_normal + p.n_dominante) / NULLIF(SUM(p.n_fustes_total), 0), 1) AS pct_nd,
            ROUND(100.0 * SUM(p.n_falha + p.n_morta + p.n_quebrada) / NULLIF(SUM(p.n_fustes_total), 0), 1) AS pct_perdas,
            ROUND(AVG(CASE WHEN i.ROT = 1 THEN p.sobrevivencia_cova_pct END), 1) AS sobrev_rot1,
            ROUND(AVG(CASE WHEN i.ROT = 2 THEN p.sobrevivencia_cova_pct END), 1) AS sobrev_rot2
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_sql}
        """,
        params,
    )
    row = df.iloc[0]
    return {
        "sobrev_media": float(row["sobrev_media"] or 0.0),
        "nha_medio": int(row["nha_medio"] or 0),
        "pct_nd": float(row["pct_nd"] or 0.0),
        "pct_perdas": float(row["pct_perdas"] or 0.0),
        "sobrev_rot1": float(row["sobrev_rot1"] or 0.0),
        "sobrev_rot2": float(row["sobrev_rot2"] or 0.0),
    }


def get_p5_kpis() -> dict[str, float | int | str]:
    """KPIs científicos do benchmark de ML (63 configs) e OOF no DuckDB."""
    champ = load_champion_info()
    m_camp = champ["metricas_campeao"]
    m_clutter = champ["baseline_clutter_classico"]
    m_classico = champ["mesmo_modelo_florestal_classico"]
    df_mat = load_ml_matrix()
    n_oof = int(
        query_df(
            """
            SELECT COUNT(*) AS n
            FROM Fato_Prognose f
            JOIN Dim_Cenario_Prognose d ON f.SK_Cenario_Prognose = d.SK_Cenario_Prognose
            WHERE d.tipo_registro = 'OOF_HISTORICO'
            """
        ).iloc[0]["n"]
    )
    return {
        "model_id": str(champ["model_id"]),
        "scenario_id": str(champ["scenario_id"]),
        "rmse_pct": float(m_camp["rmse_rel_pct"]),
        "r2": float(m_camp["r2"]),
        "mae": float(m_camp["mae"]),
        "mbe": float(m_camp["mbe"]),
        "ganho_clutter_pp": float(m_clutter["rmse_rel_pct"] - m_camp["rmse_rel_pct"]),
        "ganho_clima_pp": float(m_classico["rmse_rel_pct"] - m_camp["rmse_rel_pct"]),
        "n_configs": int(len(df_mat)),
        "n_oof": n_oof,
    }


def get_p6_kpis(filters: GlobalFilters, cenario_clima: str) -> dict[str, float | int]:
    """KPIs da carteira de projeção +12m em Fato_Prognose."""
    where_sql, params = build_where_clause(filters)
    df = query_df(
        f"""
        SELECT
            COUNT(*) AS n_parcelas,
            ROUND(AVG(f.volumeha_atual), 2) AS vol_atual_medio,
            ROUND(AVG(f.volumeha_previsto), 2) AS vol_prev_medio,
            ROUND(AVG(f.volumeha_previsto - f.volumeha_atual), 2) AS ganho_medio,
            ROUND(100.0 * AVG(CASE WHEN f.prioridade_colheita LIKE 'Corte Prioritário%' THEN 1.0 ELSE 0.0 END), 1) AS pct_corte
        FROM Fato_Prognose f
        JOIN Dim_Cenario_Prognose d ON f.SK_Cenario_Prognose = d.SK_Cenario_Prognose
        JOIN Dim_Tempo t ON f.SK_Tempo_Ref = t.SK_Tempo
        JOIN Dim_Localizacao l ON f.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON f.SK_Idade_Ref = i.SK_Idade
        JOIN Dim_Silvicultura s ON f.SK_Silvicultura = s.SK_Silvicultura
        WHERE d.tipo_registro = 'PROJECAO_FUTURA'
          AND d.cenario_clima = ?
          AND {where_sql}
        """,
        (cenario_clima, *params),
    )
    row = df.iloc[0]
    return {
        "n_parcelas": int(row["n_parcelas"] or 0),
        "vol_atual_medio": float(row["vol_atual_medio"] or 0.0),
        "vol_prev_medio": float(row["vol_prev_medio"] or 0.0),
        "ganho_medio": float(row["ganho_medio"] or 0.0),
        "pct_corte": float(row["pct_corte"] or 0.0),
    }
