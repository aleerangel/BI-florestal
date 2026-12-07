"""Dashboard 4: Sobrevivência, Mortalidade, Qualidade de Fuste e Safras."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboards.core.chart_queries import (
    get_p4_curva_mortalidade,
    get_p4_qualidade_fuste,
    get_p4_safras_coorte,
)
from dashboards.core.components import (
    KpiItem,
    fmt_delta,
    fmt_int,
    fmt_num,
    fmt_pct,
    render_active_filters_bar,
    render_chart_card_header,
    render_chart_empty,
    render_empty_state,
    render_kpi_row,
    render_page_header,
)
from dashboards.core.filters import GlobalFilters
from dashboards.core.queries import get_p4_kpis
from dashboards.core.theme import PALETTE, PLOTLY_COLORWAY, SLOT_HEIGHTS, apply_plotly_theme


def build_fig_mortalidade(df: pd.DataFrame, *, metric: str) -> go.Figure:
    """Constrói curvas de nha ou sobrevivência por idade com faixa P25–P75."""
    is_nha = metric == "nha"
    med_col = "nha_mediana" if is_nha else "sob_mediana"
    p25_col = "nha_p25" if is_nha else "sob_p25"
    p75_col = "nha_p75" if is_nha else "sob_p75"
    y_title = "Densidade (árv/ha)" if is_nha else "Sobrevivência (%)"

    colors = {
        "1ª Rotação (Alto Fuste)": (PALETTE["accent"], "rgba(15, 81, 50, 0.14)"),
        "2ª Rotação (Talhadia)": (PLOTLY_COLORWAY[2], "rgba(194, 109, 31, 0.14)"),
    }
    fig = go.Figure()
    for rot_lbl, grp in df.groupby("rotacao_label"):
        grp_s = grp.sort_values("idade_classe_meses")
        line_c, fill_c = colors.get(str(rot_lbl), (PALETTE["accent"], "rgba(15, 81, 50, 0.12)"))
        fig.add_trace(
            go.Scatter(
                x=grp_s["idade_classe_meses"],
                y=grp_s[p75_col],
                mode="lines",
                line=dict(width=0),
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=grp_s["idade_classe_meses"],
                y=grp_s[p25_col],
                mode="lines",
                line=dict(width=0),
                fill="tonexty",
                fillcolor=fill_c,
                showlegend=False,
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=grp_s["idade_classe_meses"],
                y=grp_s[med_col],
                mode="lines+markers",
                name=str(rot_lbl),
                line=dict(color=line_c, width=2.6),
                marker=dict(size=6),
                hovertemplate=(
                    f"<b>{rot_lbl}</b><br>"
                    "Idade: %{x} meses<br>"
                    f"Mediana: %{{y:,.1f}}<extra></extra>"
                ),
            )
        )

    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(title="Classe de Idade Biológica (meses)", dtick=12),
        yaxis=dict(title=y_title),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=52, r=16, t=40, b=42),
    )
    return fig


def build_fig_qualidade_fuste(df: pd.DataFrame) -> go.Figure:
    """Constrói barra empilhada 100% horizontal dos códigos de fuste."""
    codes = [
        ("Normal", PALETTE["accent"]),
        ("Dominante", PALETTE["positive"]),
        ("Bifurcada", PLOTLY_COLORWAY[1]),
        ("Quebrada", PALETTE["warning"]),
        ("Morta", "#DC2626"),
        ("Falha", PALETTE["danger"]),
    ]
    df_ord = df.iloc[::-1].reset_index(drop=True)
    fig = go.Figure()
    for col_name, color in codes:
        pct_vals = (df_ord[col_name] / df_ord["total"] * 100.0).round(1)
        fig.add_trace(
            go.Bar(
                y=df_ord["categoria"].astype(str),
                x=pct_vals,
                name=col_name,
                orientation="h",
                marker_color=color,
                text=[f"{v:.1f}%" if v >= 6 else "" for v in pct_vals],
                textposition="inside",
                hovertemplate=f"<b>%{{y}}</b><br>{col_name}: %{{x:.1f}}%<extra></extra>",
            )
        )

    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        barmode="stack",
        xaxis=dict(title="Participação (%)", range=[0, 100]),
        yaxis=dict(title=None, showgrid=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=16, r=16, t=44, b=40),
    )
    return fig


def build_fig_safras_coorte(df: pd.DataFrame, *, metric: str) -> go.Figure:
    """Constrói heatmap de coorte por Ano_Plantio e idade biológica de referência."""
    val_col = "volumeha_medio" if metric == "volumeha" else "sobrevivencia_media"
    label = "Volume Médio (m³/ha)" if metric == "volumeha" else "Sobrevivência (%)"
    ordem_faixas = ["36 meses (±6m)", "60 meses (±6m)", "72 meses (±6m)"]

    piv = df.pivot(index="faixa_idade", columns="Ano_Plantio", values=val_col)
    piv = piv.reindex([f for f in ordem_faixas if f in piv.index])
    piv = piv.reindex(sorted(piv.columns), axis=1)

    text_matrix = [
        [
            fmt_num(val, decimals=1) if pd.notna(val) else ""
            for val in row
        ]
        for row in piv.to_numpy()
    ]
    fig = go.Figure(
        go.Heatmap(
            z=piv.to_numpy(),
            x=[str(c) for c in piv.columns],
            y=list(piv.index),
            text=text_matrix,
            texttemplate="%{text}",
            textfont=dict(size=11),
            colorscale="YlGn",
            colorbar=dict(title=dict(text=label, font=dict(size=11)), thickness=12),
            hovertemplate="Safra: %{x}<br>Idade: %{y}<br>" + label + ": %{z:,.2f}<extra></extra>",
        )
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["sm"],
        xaxis=dict(title="Safra (Ano de Plantio)", type="category"),
        yaxis=dict(title=None),
        margin=dict(l=16, r=16, t=20, b=42),
    )
    return fig


def render(filters: GlobalFilters) -> None:
    """Renderiza o Dashboard 4 completo."""
    k = get_p4_kpis(filters)

    render_page_header(
        breadcrumb="Monitoramento & Clima / 04. Sobrevivência & Safras",
        title="Sobrevivência, Mortalidade, Qualidade de Fuste e Safras",
        question=(
            "Como evoluem a densidade de árvores (nha), a sobrevivência entre safras na mesma "
            "idade biológica e o perfil qualitativo/sanitário dos fustes?"
        ),
        sources="Fato_Inventario_Parcela, Fato_Inventario_Fuste, Dim_Localizacao (Ano_Plantio), Dim_Fuste",
        grain="Fuste (Códigos N/F/M/D/B/Q) → Parcela (nha) → Safra (Ano_Plantio) → Rotação",
        page_num=4,
        sample_badge=f"{fmt_int(k['n_parcelas'])} parcelas no recorte",
    )

    render_active_filters_bar(filters, key_suffix="p4")

    if k["n_parcelas"] == 0:
        render_empty_state(key="empty_p4")
        return

    rot1 = k["sobrev_rot1"]
    rot2 = k["sobrev_rot2"]
    if rot1 is not None and rot2 is not None:
        rot_val = f"{fmt_pct(rot1, decimals=1)} vs {fmt_pct(rot2, decimals=1)}"
        rot_delta = fmt_delta(rot1 - rot2, decimals=1, suffix=" p.p.")
        rot_tone = "positive" if (rot1 - rot2) >= 0 else "warning"
        rot_sub = "1ª Rotação (Alto Fuste) vs. 2ª (Talhadia)"
    elif rot1 is not None:
        rot_val = fmt_pct(rot1, decimals=1)
        rot_delta = "1ª Rotação"
        rot_tone = "neutral"
        rot_sub = "Apenas Alto Fuste (ROT = 1) no recorte"
    elif rot2 is not None:
        rot_val = fmt_pct(rot2, decimals=1)
        rot_delta = "2ª Rotação"
        rot_tone = "neutral"
        rot_sub = "Apenas Talhadia (ROT = 2) no recorte"
    else:
        rot_val = "—"
        rot_delta = None
        rot_tone = "neutral"
        rot_sub = "Sem informação de rotação no recorte"

    perdas_val = k["pct_perdas"]
    nd_delta = (
        f"Perdas F+M+Q: {fmt_pct(perdas_val, decimals=1)}"
        if perdas_val is not None
        else None
    )
    nd_tone = "warning" if (perdas_val or 0) >= 10.0 else "neutral"

    render_kpi_row(
        [
            KpiItem(
                label="Sobrevivência Média",
                value=fmt_pct(k["sobrev_media"], decimals=2),
                subtitle="Média por cova no inventário",
            ),
            KpiItem(
                label="Densidade Média (nha)",
                value=fmt_int(k["nha_medio"], suffix=" árv/ha"),
                subtitle="Fustes vivos por hectare",
            ),
            KpiItem(
                label="Fustes Normais + Dom.",
                value=fmt_pct(k["pct_nd"], decimals=1),
                subtitle="Códigos N + D no inventário",
                delta=nd_delta,
                tone=nd_tone,
            ),
            KpiItem(
                label="Sobrevivência por Rotação",
                value=rot_val,
                subtitle=rot_sub,
                delta=rot_delta,
                tone=rot_tone,
            ),
        ]
    )

    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        with st.container(border=True):
            render_chart_card_header(
                "Curva de Mortalidade: Densidade e Sobrevivência por Idade Biológica",
                subtitle="Mediana e faixa interquartil (P25–P75) entre 1ª e 2ª rotação.",
                badge="P25–P75",
            )
            mort_metric = st.segmented_control(
                "Indicador de mortalidade",
                options=["nha", "sobrevivencia"],
                default="nha",
                format_func=lambda x: "Densidade (nha)" if x == "nha" else "Sobrevivência (%)",
                key="p4_mort_metric",
                label_visibility="collapsed",
            ) or "nha"
            df_mort = get_p4_curva_mortalidade(filters)
            if df_mort.empty:
                render_chart_empty()
            else:
                st.plotly_chart(build_fig_mortalidade(df_mort, metric=mort_metric), width="stretch")

    with c2:
        with st.container(border=True):
            render_chart_card_header(
                "Perfil de Qualidade e Sanidade dos Fustes",
                subtitle="Distribuição percentual dos códigos N, D, B, Q, M e F.",
                badge="100% Empilhada",
            )
            qual_grp = st.segmented_control(
                "Agrupamento qualitativo",
                options=["ROT", "PROJETO"],
                default="ROT",
                format_func=lambda x: "Por Rotação" if x == "ROT" else "Top 10 Projetos",
                key="p4_qual_grp",
                label_visibility="collapsed",
            ) or "ROT"
            df_qual = get_p4_qualidade_fuste(filters, group_by=qual_grp)
            if df_qual.empty:
                render_chart_empty()
            else:
                st.plotly_chart(build_fig_qualidade_fuste(df_qual), width="stretch")

    with st.container(border=True):
        render_chart_card_header(
            "Comparação entre Safras (Ano de Plantio) na Mesma Idade Biológica",
            subtitle="Isola efeitos climáticos de cada safra comparando talhões aos 36, 60 e 72 meses.",
            badge="Coortes",
        )
        safra_metric = st.segmented_control(
            "Métrica de coorte",
            options=["volumeha", "sobrevivencia"],
            default="volumeha",
            format_func=lambda x: "Volume Médio (m³/ha)" if x == "volumeha" else "Sobrevivência (%)",
            key="p4_safra_metric",
            label_visibility="collapsed",
        ) or "volumeha"
        df_saf = get_p4_safras_coorte(filters)
        if df_saf.empty:
            render_chart_empty("Sem safras com ≥ 3 parcelas nas faixas de 36, 60 ou 72 meses.")
        else:
            st.plotly_chart(build_fig_safras_coorte(df_saf, metric=safra_metric), width="stretch")
