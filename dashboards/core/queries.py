"""Consultas SQL parametrizadas para os KPIs e painéis do BI Florestal."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

from dashboards.core.db import load_champion_info, load_ml_matrix, query_df
from dashboards.core.filters import GlobalFilters, build_where_clause


def _safe_float(val: Any) -> float | None:
    """Converte valor numérico para float ou retorna None quando nulo/NaN."""
    if val is None:
        return None
    if isinstance(val, float) and math.isnan(val):
        return None
    if pd.isna(val):
        return None
    return float(val)


def _safe_int(val: Any) -> int | None:
    """Converte valor numérico para int de forma segura contra NaN/None."""
    num = _safe_float(val)
    if num is None:
        return None
    return int(round(num))


def estimate_ica_ima_crossing(
    curve: pd.DataFrame,
    *,
    age_col: str = "idade_anos",
    ica_col: str = "ica_medio",
    ima_col: str = "ima_medio",
) -> tuple[float, float] | None:
    """Interpola o primeiro cruzamento de ICA para IMA entre classes adjacentes."""
    if curve.empty or len(curve) < 2:
        return None

    curve = curve[[age_col, ica_col, ima_col]].dropna().sort_values(age_col).reset_index(drop=True)
    if len(curve) < 2:
        return None

    diff = curve[ica_col].astype(float) - curve[ima_col].astype(float)
    for idx in range(len(curve) - 1):
        d1, d2 = float(diff.iloc[idx]), float(diff.iloc[idx + 1])
        x1, x2 = float(curve[age_col].iloc[idx]), float(curve[age_col].iloc[idx + 1])
        y1, y2 = float(curve[ima_col].iloc[idx]), float(curve[ima_col].iloc[idx + 1])
        if d1 == 0:
            return x1, y1
        if d1 > 0 and d2 <= 0:
            fraction = d1 / (d1 - d2)
            return x1 + fraction * (x2 - x1), y1 + fraction * (y2 - y1)
    return None


def get_p1_kpis(filters: GlobalFilters) -> dict[str, float | int | None]:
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
        "n_parcelas": _safe_int(row["n_parcelas"]) or 0,
        "n_talhoes": _safe_int(row["n_talhoes"]) or 0,
        "n_projetos": _safe_int(row["n_projetos"]) or 0,
        "n_fustes_vivos": _safe_int(row["n_fustes_vivos"]) or 0,
        "volumeha_medio": _safe_float(row["volumeha_medio"]),
        "ba_ha_medio": _safe_float(row["ba_ha_medio"]),
        "hd_medio": _safe_float(row["hd_medio"]),
    }


def get_p2_kpis(filters: GlobalFilters) -> dict[str, float | int | str | None]:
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
            ROUND(AVG(c.ima2), 2) AS ima_medio,
            ROUND(AVG(c.ica), 2) AS ica_medio
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_sql}
        GROUP BY 1
        HAVING COUNT(*) >= 3
        ORDER BY 1
        """,
        params,
    )
    cruzamento: str | None = None
    cruzamento_anos: float | None = None
    if not curva.empty:
        ponto = estimate_ica_ima_crossing(curva)
        if ponto is not None:
            cruzamento_anos = ponto[0]
            idade_label = f"{ponto[0]:.1f}".replace(".", ",")
            cruzamento = f"~{idade_label} anos ({round(ponto[0] * 12)}m)"

    row = df.iloc[0]
    return {
        "n_pares": _safe_int(row["n_pares"]) or 0,
        "ima_medio": _safe_float(row["ima_medio"]),
        "ica_medio": _safe_float(row["ica_medio"]),
        "pct_pos_pico": _safe_float(row["pct_pos_pico"]),
        "cruzamento": cruzamento,
        "cruzamento_anos": cruzamento_anos,
    }


def get_p3_kpis(filters: GlobalFilters) -> dict[str, float | int | None]:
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
            COUNT(*) AS n_anos_clima,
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
        "n_anos_clima": _safe_int(row["n_anos_clima"]) or 0,
        "pr_anual_media": _safe_float(row["pr_anual_media"]),
        "et_anual_media": _safe_float(row["et_anual_media"]),
        "balanco_medio": _safe_float(row["balanco_medio"]),
        "anos_seca": _safe_int(row["anos_seca"]),
        "vpd_medio": _safe_float(vpd_val),
    }


def get_p4_kpis(filters: GlobalFilters) -> dict[str, float | int | None]:
    """KPIs de sobrevivência, densidade e qualidade de fuste."""
    where_sql, params = build_where_clause(filters)
    df = query_df(
        f"""
        SELECT
            COUNT(*) AS n_parcelas,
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
        "n_parcelas": _safe_int(row["n_parcelas"]) or 0,
        "sobrev_media": _safe_float(row["sobrev_media"]),
        "nha_medio": _safe_int(row["nha_medio"]),
        "pct_nd": _safe_float(row["pct_nd"]),
        "pct_perdas": _safe_float(row["pct_perdas"]),
        "sobrev_rot1": _safe_float(row["sobrev_rot1"]),
        "sobrev_rot2": _safe_float(row["sobrev_rot2"]),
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


def get_p6_kpis(filters: GlobalFilters, cenario_clima: str) -> dict[str, float | int | None]:
    """KPIs da carteira de projeção +12m em Fato_Prognose com referência NORMAL."""
    where_sql, params = build_where_clause(filters)
    df = query_df(
        f"""
        SELECT
            d.cenario_clima,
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
          AND d.cenario_clima IN (?, 'NORMAL')
          AND {where_sql}
        GROUP BY d.cenario_clima
        """,
        (cenario_clima, *params),
    )
    if df.empty:
        return {
            "n_parcelas": 0,
            "vol_atual_medio": None,
            "vol_prev_medio": None,
            "ganho_medio": None,
            "pct_corte": None,
            "delta_vol_vs_normal": None,
            "delta_corte_vs_normal": None,
        }

    by_scen = {str(r["cenario_clima"]): r for _, r in df.iterrows()}
    row = by_scen.get(cenario_clima)
    normal_row = by_scen.get("NORMAL")

    if row is None:
        return {
            "n_parcelas": 0,
            "vol_atual_medio": None,
            "vol_prev_medio": None,
            "ganho_medio": None,
            "pct_corte": None,
            "delta_vol_vs_normal": None,
            "delta_corte_vs_normal": None,
        }

    vol_prev = _safe_float(row["vol_prev_medio"])
    pct_corte = _safe_float(row["pct_corte"])
    delta_vol: float | None = None
    delta_corte: float | None = None
    if cenario_clima != "NORMAL" and normal_row is not None:
        norm_vol = _safe_float(normal_row["vol_prev_medio"])
        norm_corte = _safe_float(normal_row["pct_corte"])
        if vol_prev is not None and norm_vol is not None:
            delta_vol = round(vol_prev - norm_vol, 2)
        if pct_corte is not None and norm_corte is not None:
            delta_corte = round(pct_corte - norm_corte, 1)

    return {
        "n_parcelas": _safe_int(row["n_parcelas"]) or 0,
        "vol_atual_medio": _safe_float(row["vol_atual_medio"]),
        "vol_prev_medio": vol_prev,
        "ganho_medio": _safe_float(row["ganho_medio"]),
        "pct_corte": pct_corte,
        "delta_vol_vs_normal": delta_vol,
        "delta_corte_vs_normal": delta_corte,
    }
