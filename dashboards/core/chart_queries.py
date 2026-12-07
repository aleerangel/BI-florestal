"""Consultas SQL parametrizadas para gráficos e tabelas dos 6 dashboards."""

from __future__ import annotations

import pandas as pd

from dashboards.core.db import query_df
from dashboards.core.filters import GlobalFilters, build_where_clause


# =============================================================================
# DASHBOARD 1 — Estoque & Mapa Geográfico
# =============================================================================


def get_p1_mapa_projetos(filters: GlobalFilters) -> pd.DataFrame:
    """Agrega Fato_Inventario_Parcela por projeto com coordenadas e predominâncias."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            l.PROJETO,
            AVG(l.Latitude) AS Latitude,
            AVG(l.Longitude) AS Longitude,
            MODE(l.Ano_Plantio) AS ano_plantio_pred,
            MODE(s.MG) AS mg_pred,
            COUNT(*) AS n_parcelas,
            COUNT(DISTINCT l.TALHAO) AS n_talhoes,
            ROUND(AVG(p.volumeha), 2) AS volumeha_medio,
            ROUND(AVG(p.ima), 2) AS ima_medio,
            ROUND(AVG(p.ba_ha), 2) AS ba_ha_medio
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE l.Latitude IS NOT NULL
          AND l.Longitude IS NOT NULL
          AND {where_sql}
        GROUP BY l.PROJETO
        ORDER BY volumeha_medio DESC
        """,
        params,
    )


def get_p1_ranking(
    filters: GlobalFilters,
    *,
    group_by: str = "MG",
    top_n: int = 15,
) -> pd.DataFrame:
    """Ranking comparativo de Volume Médio/ha por Material Genético ou Projeto."""
    col_sql = "s.MG" if group_by == "MG" else "l.PROJETO"
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            {col_sql} AS grupo,
            COUNT(*) AS n_parcelas,
            ROUND(AVG(p.volumeha), 2) AS volumeha_medio,
            ROUND(AVG(p.ba_ha), 2) AS ba_ha_medio,
            ROUND(AVG(p.ima), 2) AS ima_medio
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE {col_sql} IS NOT NULL
          AND p.volumeha IS NOT NULL
          AND {where_sql}
        GROUP BY {col_sql}
        ORDER BY volumeha_medio DESC
        LIMIT ?
        """,
        (*params, int(top_n)),
    )


def get_p1_diametrica_hist(filters: GlobalFilters) -> pd.DataFrame:
    """Distribuição diamétrica (DAP em classes de 2 cm) agregada no DuckDB."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            CAST(FLOOR(f.DAP / 2.0) * 2.0 AS INTEGER) AS classe_dap_cm,
            COUNT(*) AS n_fustes
        FROM Fato_Inventario_Fuste f
        JOIN Dim_Tempo t ON f.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON f.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON f.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON f.SK_Silvicultura = s.SK_Silvicultura
        WHERE f.DAP IS NOT NULL
          AND f.DAP > 0
          AND f.DAP < 60
          AND {where_sql}
        GROUP BY 1
        ORDER BY 1
        """,
        params,
    )


def get_p1_hipsometrica_sample(
    filters: GlobalFilters,
    *,
    max_rows: int = 4000,
) -> tuple[pd.DataFrame, int]:
    """Amostra controlada de fustes (DAP × AltObs) e total de observações válidas."""
    where_sql, params = build_where_clause(filters)
    total_df = query_df(
        f"""
        SELECT COUNT(*) AS total
        FROM Fato_Inventario_Fuste f
        JOIN Dim_Tempo t ON f.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON f.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON f.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON f.SK_Silvicultura = s.SK_Silvicultura
        WHERE f.DAP > 0
          AND f.AltObs > 0
          AND {where_sql}
        """,
        params,
    )
    total_valid = int(total_df.iloc[0]["total"] or 0)
    if total_valid == 0:
        return pd.DataFrame(columns=["DAP", "AltObs", "MG", "ROT"]), 0

    df_sample = query_df(
        f"""
        SELECT
            f.DAP,
            f.AltObs,
            s.MG,
            i.ROT
        FROM Fato_Inventario_Fuste f
        JOIN Dim_Tempo t ON f.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON f.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON f.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON f.SK_Silvicultura = s.SK_Silvicultura
        WHERE f.DAP > 0
          AND f.AltObs > 0
          AND {where_sql}
        USING SAMPLE {int(max_rows)} ROWS
        """,
        params,
    )
    return df_sample, total_valid


def get_p1_drilldown_projetos(filters: GlobalFilters) -> list[str]:
    """Lista projetos disponíveis no recorte para drill-down local."""
    where_sql, params = build_where_clause(filters)
    df = query_df(
        f"""
        SELECT DISTINCT l.PROJETO
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE l.PROJETO IS NOT NULL AND {where_sql}
        ORDER BY 1
        """,
        params,
    )
    return df["PROJETO"].astype(str).tolist()


def get_p1_drilldown_talhoes(filters: GlobalFilters, projeto: str | None) -> list[str]:
    """Lista talhões do projeto selecionado no recorte."""
    where_sql, params = build_where_clause(filters)
    extra = " AND l.PROJETO = ?" if projeto and projeto != "Todos" else ""
    q_params = (*params, projeto) if extra else params
    df = query_df(
        f"""
        SELECT DISTINCT l.TALHAO
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE l.TALHAO IS NOT NULL AND {where_sql}{extra}
        ORDER BY 1
        """,
        q_params,
    )
    return df["TALHAO"].astype(str).tolist()


def get_p1_drilldown_table(
    filters: GlobalFilters,
    *,
    projeto: str | None = None,
    talhao: str | None = None,
) -> pd.DataFrame:
    """Tabela analítica em nível de parcela para drill-down Projeto → Talhão → Parcela."""
    where_sql, params = build_where_clause(filters)
    extra_clauses: list[str] = []
    extra_params: list[object] = []
    if projeto and projeto != "Todos":
        extra_clauses.append("l.PROJETO = ?")
        extra_params.append(projeto)
    if talhao and talhao != "Todos":
        extra_clauses.append("l.TALHAO = ?")
        extra_params.append(talhao)
    extra_sql = (" AND " + " AND ".join(extra_clauses)) if extra_clauses else ""

    return query_df(
        f"""
        SELECT
            t.Ano_IFC,
            l.PROJETO,
            l.TALHAO,
            l.Parcela,
            i.ROT,
            CASE WHEN i.CICLO BETWEEN 1 AND 5 THEN i.CICLO ELSE 1 END AS CICLO,
            s.MG,
            s.ESPACAMENTO,
            ROUND(i.IDADE, 1) AS IDADE,
            ROUND(p.volumeha, 2) AS volumeha,
            ROUND(p.ba_ha, 2) AS ba_ha,
            ROUND(p.hd, 2) AS hd,
            ROUND(p.nha, 0) AS nha,
            ROUND(p.ima, 2) AS ima,
            ROUND(p.sobrevivencia_cova_pct, 1) AS sobrevivencia_cova_pct
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_sql}{extra_sql}
        ORDER BY t.Ano_IFC DESC, l.PROJETO, l.TALHAO, l.Parcela
        """,
        (*params, *extra_params),
    )


# =============================================================================
# DASHBOARD 2 — Dinâmica de Crescimento (ICA × IMA)
# =============================================================================


def get_p2_curvas_ica_ima(filters: GlobalFilters) -> pd.DataFrame:
    """Curvas médias de ICA, IMA e Volume/ha por classe de idade em anos."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            CAST(FLOOR(c.idade2 / 12.0) AS INTEGER) AS idade_anos,
            COUNT(*) AS n_pares,
            ROUND(AVG(c.ima2), 2) AS ima_medio,
            ROUND(AVG(c.ica), 2) AS ica_medio,
            ROUND(AVG(c.volumeha2), 2) AS volumeha_medio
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


def get_p2_comp_grupos(
    filters: GlobalFilters,
    *,
    dim: str = "MG",
    max_groups: int = 5,
) -> pd.DataFrame:
    """Curvas comparativas por Top N clones (MG) ou espaçamentos."""
    col_sql = "s.MG" if dim == "MG" else "s.ESPACAMENTO"
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        WITH top_grupos AS (
            SELECT {col_sql} AS grupo
            FROM Fato_Crescimento_Parcela c
            JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
            JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
            JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
            JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
            WHERE {col_sql} IS NOT NULL AND {where_sql}
            GROUP BY {col_sql}
            ORDER BY COUNT(*) DESC
            LIMIT ?
        )
        SELECT
            {col_sql} AS grupo,
            CAST(FLOOR(c.idade2 / 12.0) AS INTEGER) AS idade_anos,
            COUNT(*) AS n_pares,
            ROUND(AVG(c.ima2), 2) AS ima_medio,
            ROUND(AVG(c.ica), 2) AS ica_medio
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        JOIN top_grupos tg ON {col_sql} = tg.grupo
        WHERE {where_sql}
        GROUP BY 1, 2
        HAVING COUNT(*) >= 3
        ORDER BY 1, 2
        """,
        (*params, int(max_groups), *params),
    )


def get_p2_rotacoes_dist(filters: GlobalFilters) -> pd.DataFrame:
    """Observações individuais para boxplot comparativo entre 1ª e 2ª rotação."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            CASE WHEN i.ROT = 1 THEN '1ª Rotação (Alto Fuste)' ELSE '2ª Rotação (Talhadia)' END AS rotacao_label,
            i.Fase_Desenvolvimento,
            CAST(FLOOR(c.idade2 / 12.0) AS INTEGER) AS idade_anos,
            c.volumeha2,
            c.ima2,
            c.ica
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE i.ROT IN (1, 2) AND {where_sql}
        """,
        params,
    )


def get_p2_rotacoes_resumo(filters: GlobalFilters) -> pd.DataFrame:
    """Tabela resumo auditável de crescimento por rotação e classe de idade."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            CASE WHEN i.ROT = 1 THEN '1ª Rotação' ELSE '2ª Rotação' END AS rotacao,
            CAST(FLOOR(c.idade2 / 12.0) AS INTEGER) AS idade_anos,
            COUNT(*) AS n_pares,
            ROUND(AVG(c.volumeha2), 2) AS volumeha_medio,
            ROUND(AVG(c.ima2), 2) AS ima_medio,
            ROUND(AVG(c.ica), 2) AS ica_medio
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE i.ROT IN (1, 2) AND {where_sql}
        GROUP BY 1, 2
        ORDER BY 2, 1
        """,
        params,
    )


# =============================================================================
# DASHBOARD 3 — Monitoramento Agroclimático (BR-DWGD)
# =============================================================================


def get_p3_serie_climatica(
    filters: GlobalFilters,
    *,
    granularidade: str = "Anual",
) -> pd.DataFrame:
    """Série temporal climática (anual ou mensal) de pr, ET e balanço hídrico."""
    where_cli, params_cli = build_where_clause(
        filters, tempo_alias="t", loc_alias="l", idade_alias=None, silv_alias=None, ano_col="Ano"
    )
    if granularidade == "Mensal":
        return query_df(
            f"""
            WITH proj_mes AS (
                SELECT
                    l.PROJETO,
                    t.Ano,
                    t.Mes,
                    SUM(c.pr) AS pr_m,
                    SUM(c.ET) AS et_m,
                    SUM(c.pr - c.ET) AS bal_m
                FROM Fato_Clima c
                JOIN Dim_Tempo t ON c.SK_Tempo = t.SK_Tempo
                JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
                WHERE {where_cli}
                GROUP BY l.PROJETO, t.Ano, t.Mes
            )
            SELECT
                Ano,
                Mes,
                MAKE_DATE(Ano, Mes, 1) AS periodo,
                ROUND(AVG(pr_m), 1) AS pr_mm,
                ROUND(AVG(et_m), 1) AS et_mm,
                ROUND(AVG(bal_m), 1) AS balanco_mm
            FROM proj_mes
            GROUP BY Ano, Mes
            ORDER BY Ano, Mes
            """,
            params_cli,
        )

    return query_df(
        f"""
        WITH proj_ano AS (
            SELECT
                l.PROJETO,
                t.Ano,
                SUM(c.pr) AS pr_a,
                SUM(c.ET) AS et_a,
                SUM(c.pr - c.ET) AS bal_a
            FROM Fato_Clima c
            JOIN Dim_Tempo t ON c.SK_Tempo = t.SK_Tempo
            JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
            WHERE {where_cli}
            GROUP BY l.PROJETO, t.Ano
        )
        SELECT
            Ano AS periodo,
            ROUND(AVG(pr_a), 1) AS pr_mm,
            ROUND(AVG(et_a), 1) AS et_mm,
            ROUND(AVG(bal_a), 1) AS balanco_mm
        FROM proj_ano
        GROUP BY Ano
        ORDER BY Ano
        """,
        params_cli,
    )


def get_p3_resposta_anual(filters: GlobalFilters) -> pd.DataFrame:
    """Série anual cruzando Balanço Hídrico, VPD e ICA médio em Fato_Crescimento_Parcela."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            t.Ano AS ano,
            COUNT(*) AS n_pares,
            ROUND(AVG(c.balanco_hidrico), 1) AS balanco_hidrico_medio,
            ROUND(AVG(c.vpd_media), 3) AS vpd_medio,
            ROUND(AVG(c.ica), 2) AS ica_medio
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE {where_sql}
        GROUP BY t.Ano
        ORDER BY t.Ano
        """,
        params,
    )


def get_p3_resposta_scatter(filters: GlobalFilters) -> pd.DataFrame:
    """Observações de transição [t1, t2] para dispersão clima × ICA."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            t.Ano AS ano,
            l.PROJETO,
            c.balanco_hidrico,
            c.vpd_media,
            c.ica
        FROM Fato_Crescimento_Parcela c
        JOIN Dim_Tempo t ON c.SK_Tempo_2 = t.SK_Tempo
        JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON c.SK_Idade_2 = i.SK_Idade
        JOIN Dim_Silvicultura s ON c.SK_Silvicultura = s.SK_Silvicultura
        WHERE c.balanco_hidrico IS NOT NULL
          AND c.vpd_media IS NOT NULL
          AND c.ica IS NOT NULL
          AND {where_sql}
        """,
        params,
    )


def get_p3_mapa_clima(filters: GlobalFilters) -> pd.DataFrame:
    """Indicadores climáticos médios por projeto com coordenadas geográficas."""
    where_cli, params_cli = build_where_clause(
        filters, tempo_alias="t", loc_alias="l", idade_alias=None, silv_alias=None, ano_col="Ano"
    )
    return query_df(
        f"""
        WITH proj_ano AS (
            SELECT
                l.PROJETO,
                AVG(l.Latitude) AS Latitude,
                AVG(l.Longitude) AS Longitude,
                t.Ano,
                SUM(c.pr) AS pr_anual,
                SUM(c.ET) AS et_anual,
                SUM(c.pr - c.ET) AS balanco_anual,
                AVG(c.Tmax) AS tmax_media,
                AVG(c.Rs) AS rs_media
            FROM Fato_Clima c
            JOIN Dim_Tempo t ON c.SK_Tempo = t.SK_Tempo
            JOIN Dim_Localizacao l ON c.SK_Localizacao = l.SK_Localizacao
            WHERE l.Latitude IS NOT NULL AND l.Longitude IS NOT NULL AND {where_cli}
            GROUP BY l.PROJETO, t.Ano
        )
        SELECT
            PROJETO,
            AVG(Latitude) AS Latitude,
            AVG(Longitude) AS Longitude,
            ROUND(AVG(pr_anual), 1) AS pr_anual_mm,
            ROUND(AVG(et_anual), 1) AS et_anual_mm,
            ROUND(AVG(balanco_anual), 1) AS balanco_hidrico_mm,
            ROUND(AVG(tmax_media), 2) AS tmax_media_c,
            ROUND(AVG(rs_media), 2) AS rs_media
        FROM proj_ano
        GROUP BY PROJETO
        """,
        params_cli,
    )


# =============================================================================
# DASHBOARD 4 — Sobrevivência, Qualidade de Fuste e Safras
# =============================================================================


def get_p4_curva_mortalidade(filters: GlobalFilters) -> pd.DataFrame:
    """Mediana e quartis (P25-P75) de nha e sobrevivência por classe etária e rotação."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            CASE WHEN i.ROT = 1 THEN '1ª Rotação (Alto Fuste)' ELSE '2ª Rotação (Talhadia)' END AS rotacao_label,
            CAST(ROUND(i.IDADE / 12.0) * 12 AS INTEGER) AS idade_classe_meses,
            COUNT(*) AS n_parcelas,
            ROUND(QUANTILE_CONT(p.nha, 0.25), 0) AS nha_p25,
            ROUND(MEDIAN(p.nha), 0) AS nha_mediana,
            ROUND(QUANTILE_CONT(p.nha, 0.75), 0) AS nha_p75,
            ROUND(QUANTILE_CONT(p.sobrevivencia_cova_pct, 0.25), 2) AS sob_p25,
            ROUND(MEDIAN(p.sobrevivencia_cova_pct), 2) AS sob_mediana,
            ROUND(QUANTILE_CONT(p.sobrevivencia_cova_pct, 0.75), 2) AS sob_p75
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE i.ROT IN (1, 2)
          AND i.IDADE BETWEEN 6 AND 132
          AND {where_sql}
        GROUP BY 1, 2
        HAVING COUNT(*) >= 3
        ORDER BY 1, 2
        """,
        params,
    )


def get_p4_qualidade_fuste(
    filters: GlobalFilters,
    *,
    group_by: str = "ROT",
) -> pd.DataFrame:
    """Distribuição percentual dos códigos de fuste por Rotação ou Top 10 Projetos."""
    where_sql, params = build_where_clause(filters)
    if group_by == "PROJETO":
        return query_df(
            f"""
            SELECT
                l.PROJETO AS categoria,
                SUM(p.n_normal) AS Normal,
                SUM(p.n_dominante) AS Dominante,
                SUM(p.n_bifurcada) AS Bifurcada,
                SUM(p.n_quebrada) AS Quebrada,
                SUM(p.n_morta) AS Morta,
                SUM(p.n_falha) AS Falha,
                SUM(p.n_fustes_total) AS total
            FROM Fato_Inventario_Parcela p
            JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
            JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
            JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
            JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
            WHERE {where_sql}
            GROUP BY l.PROJETO
            HAVING SUM(p.n_fustes_total) > 0
            ORDER BY total DESC
            LIMIT 10
            """,
            params,
        )

    return query_df(
        f"""
        SELECT
            CASE WHEN i.ROT = 1 THEN '1ª Rotação (Alto Fuste)' ELSE '2ª Rotação (Talhadia)' END AS categoria,
            SUM(p.n_normal) AS Normal,
            SUM(p.n_dominante) AS Dominante,
            SUM(p.n_bifurcada) AS Bifurcada,
            SUM(p.n_quebrada) AS Quebrada,
            SUM(p.n_morta) AS Morta,
            SUM(p.n_falha) AS Falha,
            SUM(p.n_fustes_total) AS total
        FROM Fato_Inventario_Parcela p
        JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
        JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
        JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
        WHERE i.ROT IN (1, 2) AND {where_sql}
        GROUP BY 1
        HAVING SUM(p.n_fustes_total) > 0
        ORDER BY 1
        """,
        params,
    )


def get_p4_safras_coorte(filters: GlobalFilters) -> pd.DataFrame:
    """Comparação entre safras (Ano_Plantio) às idades biológicas de 36, 60 e 72 meses."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        WITH base AS (
            SELECT
                l.Ano_Plantio,
                CASE
                    WHEN i.IDADE BETWEEN 30 AND 42 THEN '36 meses (±6m)'
                    WHEN i.IDADE BETWEEN 54 AND 66 THEN '60 meses (±6m)'
                    WHEN i.IDADE > 66 AND i.IDADE <= 78 THEN '72 meses (±6m)'
                END AS faixa_idade,
                p.volumeha,
                p.sobrevivencia_cova_pct
            FROM Fato_Inventario_Parcela p
            JOIN Dim_Tempo t ON p.SK_Tempo = t.SK_Tempo
            JOIN Dim_Localizacao l ON p.SK_Localizacao = l.SK_Localizacao
            JOIN Dim_Idade i ON p.SK_Idade = i.SK_Idade
            JOIN Dim_Silvicultura s ON p.SK_Silvicultura = s.SK_Silvicultura
            WHERE l.Ano_Plantio IS NOT NULL
              AND l.Ano_Plantio BETWEEN 1998 AND 2010
              AND {where_sql}
        )
        SELECT
            Ano_Plantio,
            faixa_idade,
            COUNT(*) AS n_parcelas,
            ROUND(AVG(volumeha), 2) AS volumeha_medio,
            ROUND(AVG(sobrevivencia_cova_pct), 2) AS sobrevivencia_media
        FROM base
        WHERE faixa_idade IS NOT NULL
        GROUP BY Ano_Plantio, faixa_idade
        HAVING COUNT(*) >= 3
        ORDER BY Ano_Plantio, faixa_idade
        """,
        params,
    )


# =============================================================================
# DASHBOARD 5 — Auditoria Científica (ML)
# =============================================================================


def get_p5_oof_data(filters: GlobalFilters) -> pd.DataFrame:
    """Predições OOF históricas em Fato_Prognose filtradas pelos controles globais."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            l.PROJETO,
            l.TALHAO,
            s.MG,
            f.idade_alvo,
            f.volumeha_real,
            f.volumeha_previsto,
            f.erro_m3ha,
            f.erro_pct
        FROM Fato_Prognose f
        JOIN Dim_Cenario_Prognose d ON f.SK_Cenario_Prognose = d.SK_Cenario_Prognose
        JOIN Dim_Tempo t ON f.SK_Tempo_Ref = t.SK_Tempo
        JOIN Dim_Localizacao l ON f.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON f.SK_Idade_Ref = i.SK_Idade
        JOIN Dim_Silvicultura s ON f.SK_Silvicultura = s.SK_Silvicultura
        WHERE d.tipo_registro = 'OOF_HISTORICO'
          AND f.volumeha_real IS NOT NULL
          AND f.volumeha_previsto IS NOT NULL
          AND {where_sql}
        """,
        params,
    )


# =============================================================================
# DASHBOARD 6 — Planejamento Tático de Colheita & Simulador (+12m)
# =============================================================================


def get_p6_carteira_futura(filters: GlobalFilters, cenario_clima: str) -> pd.DataFrame:
    """Carteira projetada (+12m) para o cenário selecionado."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            l.PROJETO,
            l.TALHAO,
            l.Parcela,
            l.Latitude,
            l.Longitude,
            s.MG,
            i.ROT,
            f.idade_ref,
            f.idade_alvo,
            f.volumeha_atual,
            f.volumeha_previsto,
            ROUND(f.volumeha_previsto - f.volumeha_atual, 2) AS ganho_m3ha,
            f.ima_previsto,
            f.ica_previsto,
            ROUND(f.ica_previsto - f.ima_previsto, 2) AS margem_ica_ima,
            f.prioridade_colheita
        FROM Fato_Prognose f
        JOIN Dim_Cenario_Prognose d ON f.SK_Cenario_Prognose = d.SK_Cenario_Prognose
        JOIN Dim_Tempo t ON f.SK_Tempo_Ref = t.SK_Tempo
        JOIN Dim_Localizacao l ON f.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON f.SK_Idade_Ref = i.SK_Idade
        JOIN Dim_Silvicultura s ON f.SK_Silvicultura = s.SK_Silvicultura
        WHERE d.tipo_registro = 'PROJECAO_FUTURA'
          AND d.cenario_clima = ?
          AND {where_sql}
        ORDER BY
            CASE
                WHEN f.prioridade_colheita LIKE 'Corte Prioritário%' THEN 1
                WHEN f.prioridade_colheita LIKE 'Janela de Maturação%' THEN 2
                ELSE 3
            END,
            f.volumeha_previsto DESC
        """,
        (cenario_clima, *params),
    )


def get_p6_comparativo_cenarios(filters: GlobalFilters) -> pd.DataFrame:
    """Comparativo agregado entre NORMAL, SECA_P10 e CHUVOSO_P90."""
    where_sql, params = build_where_clause(filters)
    return query_df(
        f"""
        SELECT
            d.cenario_clima,
            f.prioridade_colheita,
            COUNT(*) AS n_parcelas,
            ROUND(AVG(f.volumeha_previsto), 2) AS vol_prev_medio,
            ROUND(AVG(f.volumeha_previsto - f.volumeha_atual), 2) AS ganho_medio
        FROM Fato_Prognose f
        JOIN Dim_Cenario_Prognose d ON f.SK_Cenario_Prognose = d.SK_Cenario_Prognose
        JOIN Dim_Tempo t ON f.SK_Tempo_Ref = t.SK_Tempo
        JOIN Dim_Localizacao l ON f.SK_Localizacao = l.SK_Localizacao
        JOIN Dim_Idade i ON f.SK_Idade_Ref = i.SK_Idade
        JOIN Dim_Silvicultura s ON f.SK_Silvicultura = s.SK_Silvicultura
        WHERE d.tipo_registro = 'PROJECAO_FUTURA'
          AND {where_sql}
        GROUP BY d.cenario_clima, f.prioridade_colheita
        """,
        params,
    )
