"""Dashboard 6: Planejamento Tático de Colheita & Simulador Climático (+12m)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboards.core.chart_queries import get_p6_carteira_futura, get_p6_comparativo_cenarios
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
    render_scope_note,
)
from dashboards.core.filters import GlobalFilters
from dashboards.core.queries import get_p6_kpis
from dashboards.core.theme import PALETTE, PLOTLY_COLORWAY, SLOT_HEIGHTS, apply_plotly_theme

_CENARIO_LABELS: dict[str, str] = {
    "NORMAL": "Clima Normal",
    "SECA_P10": "Seca Severa (P10)",
    "CHUVOSO_P90": "Chuvoso (P90)",
}

_PRIORIDADE_COLORS: dict[str, str] = {
    "Corte Prioritário (ICA < IMA)": PALETTE["danger"],
    "Janela de Maturação (ICA ≈ IMA)": PALETTE["warning"],
    "Manter em Crescimento (ICA > IMA)": PALETTE["positive"],
}


def build_fig_matriz_tatica(df: pd.DataFrame) -> go.Figure:
    """Constrói scatter de quadrantes (idade_alvo × margem ICA - IMA)."""
    fig = px.scatter(
        df,
        x="idade_alvo",
        y="margem_ica_ima",
        color="prioridade_colheita",
        color_discrete_map=_PRIORIDADE_COLORS,
        opacity=0.65,
        custom_data=["PROJETO", "TALHAO", "MG", "volumeha_previsto", "ica_previsto", "ima_previsto"],
        labels={
            "idade_alvo": "Idade Alvo (+12m, meses)",
            "margem_ica_ima": "Margem ICA − IMA (m³/ha/ano)",
            "prioridade_colheita": "Prioridade",
        },
    )
    fig.update_traces(
        marker=dict(size=6),
        hovertemplate=(
            "<b>%{customdata[0]} · Talhão %{customdata[1]}</b><br>"
            "MG: %{customdata[2]}<br>"
            "Idade Alvo: %{x:.1f} meses<br>"
            "Margem (ICA − IMA): %{y:+.2f} m³/ha/ano<br>"
            "Vol. Previsto: %{customdata[3]:,.1f} m³/ha<br>"
            "ICA: %{customdata[4]:.2f} · IMA: %{customdata[5]:.2f}"
            "<extra></extra>"
        ),
    )
    fig.add_hline(y=0, line_dash="dash", line_color=PALETTE["text"], line_width=1.3)
    fig.add_vline(x=84, line_dash="dot", line_color=PALETTE["muted"], line_width=1.3)
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        margin=dict(l=48, r=16, t=44, b=42),
    )
    return fig


def build_fig_mapa_colheita(df: pd.DataFrame, *, metric: str) -> go.Figure:
    """Constrói mapa MapLibre de prioridade de colheita por projeto."""
    agg = (
        df.groupby("PROJETO", as_index=False)
        .agg(
            Latitude=("Latitude", "mean"),
            Longitude=("Longitude", "mean"),
            n_parcelas=("Parcela", "count"),
            vol_prev_medio=("volumeha_previsto", "mean"),
            pct_corte=("prioridade_colheita", lambda s: 100.0 * (s.str.startswith("Corte Prioritário")).mean()),
        )
    )
    is_pct = metric == "pct_corte"
    col_lbl = "% Corte Prioritário" if is_pct else "Vol. Projetado (m³/ha)"
    fig = px.scatter_map(
        agg,
        lat="Latitude",
        lon="Longitude",
        color=metric,
        size="n_parcelas",
        size_max=24,
        hover_name="PROJETO",
        custom_data=["n_parcelas", "vol_prev_medio", "pct_corte"],
        color_continuous_scale="RdYlGn_r" if is_pct else "YlGn",
        map_style="carto-positron",
        center={"lat": float(agg["Latitude"].mean()), "lon": float(agg["Longitude"].mean())},
        zoom=8.0,
        labels={metric: col_lbl},
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Parcelas na carteira: %{customdata[0]:,d}<br>"
            "Vol. Projetado Médio: %{customdata[1]:,.1f} m³/ha<br>"
            "Corte Prioritário: %{customdata[2]:.1f}%"
            "<extra></extra>"
        )
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        margin=dict(l=8, r=8, t=12, b=8),
        coloraxis_colorbar=dict(title=dict(text=col_lbl, font=dict(size=11)), thickness=12),
    )
    return fig


def build_fig_simulador_cenarios(df_comp: pd.DataFrame, *, view: str) -> go.Figure:
    """Compara os 3 cenários climáticos em volume projetado ou distribuição de prioridade."""
    ordem_cen = ["NORMAL", "SECA_P10", "CHUVOSO_P90"]
    if view == "volume":
        agg = (
            df_comp.groupby("cenario_clima", as_index=False)
            .apply(
                lambda g: pd.Series(
                    {
                        "vol_medio": float((g["vol_prev_medio"] * g["n_parcelas"]).sum() / g["n_parcelas"].sum()),
                        "ganho_medio": float((g["ganho_medio"] * g["n_parcelas"]).sum() / g["n_parcelas"].sum()),
                    }
                ),
                include_groups=False,
            )
        )
        agg["cenario_label"] = agg["cenario_clima"].map(_CENARIO_LABELS)
        agg["ordem"] = agg["cenario_clima"].map({c: i for i, c in enumerate(ordem_cen)})
        agg = agg.sort_values("ordem")
        fig = go.Figure(
            go.Bar(
                x=agg["cenario_label"],
                y=agg["vol_medio"],
                marker_color=[PALETTE["accent"], PALETTE["warning"], PLOTLY_COLORWAY[1]],
                text=[fmt_num(v, decimals=2, suffix=" m³/ha") for v in agg["vol_medio"]],
                textposition="outside",
                cliponaxis=False,
                hovertemplate="<b>%{x}</b><br>Volume Projetado: %{y:,.2f} m³/ha<extra></extra>",
            )
        )
        apply_plotly_theme(fig)
        max_y = float(agg["vol_medio"].max()) if not agg.empty else 350.0
        fig.update_layout(
            height=SLOT_HEIGHTS["sm"],
            yaxis=dict(title="Volume Projetado Médio (m³/ha)", range=[0, max_y * 1.18]),
            margin=dict(l=48, r=16, t=24, b=36),
        )
        return fig

    totais = df_comp.groupby("cenario_clima")["n_parcelas"].transform("sum")
    df_p = df_comp.copy()
    df_p["pct"] = (df_p["n_parcelas"] / totais * 100.0).round(1)
    df_p["cenario_label"] = df_p["cenario_clima"].map(_CENARIO_LABELS)

    fig = go.Figure()
    for prio, color in _PRIORIDADE_COLORS.items():
        sub = (
            df_p[df_p["prioridade_colheita"] == prio]
            .set_index("cenario_clima")
            .reindex(ordem_cen)
        )
        fig.add_trace(
            go.Bar(
                x=[_CENARIO_LABELS[c] for c in ordem_cen],
                y=sub["pct"].fillna(0.0),
                name=prio,
                marker_color=color,
                text=[f"{v:.1f}%" for v in sub["pct"].fillna(0.0)],
                textposition="auto",
                hovertemplate=f"<b>%{{x}}</b><br>{prio}: %{{y:.1f}}%<extra></extra>",
            )
        )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["sm"],
        barmode="group",
        yaxis=dict(title="Participação na Carteira (%)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=48, r=16, t=42, b=36),
    )
    return fig


def render(filters: GlobalFilters) -> None:
    """Renderiza o Dashboard 6 completo."""
    cenario_atual = st.session_state.get("p6_cenario_control") or "NORMAL"
    if cenario_atual not in _CENARIO_LABELS:
        cenario_atual = "NORMAL"

    render_page_header(
        breadcrumb="Ciência de Dados & Decisão / 06. Colheita Tática (+12m)",
        title="Planejamento Tático de Colheita & Simulador Climático (+12 meses)",
        question=(
            "Quais talhões devem ser priorizados para colheita nos próximos 12 meses e qual a "
            "sensibilidade do estoque projetado a cenários extremos de seca ou chuva?"
        ),
        sources="Fato_Prognose (PROJECAO_FUTURA), Dim_Cenario_Prognose, Dim_Localizacao, Dim_Silvicultura",
        grain="Carteira Atual (1.812 parcelas) × 3 Regimes Climáticos (NORMAL, SECA_P10, CHUVOSO_P90)",
        page_num=6,
        sample_badge=f"Regime: {_CENARIO_LABELS[cenario_atual]}",
    )

    render_active_filters_bar(filters, key_suffix="p6")

    cenario = st.segmented_control(
        "Regime Climático Simulado (+12 meses)",
        options=list(_CENARIO_LABELS.keys()),
        default="NORMAL",
        format_func=lambda key: _CENARIO_LABELS[key],
        key="p6_cenario_control",
    )
    if cenario is None:
        cenario = "NORMAL"

    k = get_p6_kpis(filters, cenario)

    if filters.anos_ifc:
        render_scope_note(
            "<strong>Atenção ao filtro Ano IFC:</strong> Na carteira futura (+12m), <code>Ano IFC</code> "
            "filtra pelo ano da última medição de referência da parcela, podendo restringir ou esvaziar a carteira.",
            warning=True,
        )

    if k["n_parcelas"] == 0:
        render_empty_state(key="empty_p6")
        return

    delta_vol = k["delta_vol_vs_normal"]
    if cenario == "NORMAL":
        vol_delta_str = "Referência base"
        vol_tone = "neutral"
    elif delta_vol is not None:
        vol_delta_str = f"{fmt_delta(delta_vol, decimals=2, suffix=' m³/ha vs. Normal')}"
        vol_tone = "positive" if delta_vol > 0 else ("warning" if delta_vol < 0 else "neutral")
    else:
        vol_delta_str = None
        vol_tone = "neutral"

    delta_corte = k["delta_corte_vs_normal"]
    corte_delta_str = (
        f"{fmt_delta(delta_corte, decimals=1, suffix=' p.p. vs. Normal')}"
        if delta_corte is not None
        else None
    )
    pct_corte = k["pct_corte"]
    corte_tone = "warning" if (pct_corte or 0) >= 35.0 else "neutral"

    render_kpi_row(
        [
            KpiItem(
                label="Estoque Atual Médio",
                value=fmt_num(k["vol_atual_medio"], decimals=2, suffix=" m³/ha"),
                subtitle=f"Última medição válida ({fmt_int(k['n_parcelas'])} parcelas)",
            ),
            KpiItem(
                label="Estoque Projetado (+12m)",
                value=fmt_num(k["vol_prev_medio"], decimals=2, suffix=" m³/ha"),
                subtitle="Prognose HistGradientBoosting",
                delta=vol_delta_str,
                tone=vol_tone,
            ),
            KpiItem(
                label="Ganho Líquido Esperado",
                value=fmt_delta(k["ganho_medio"], decimals=2, suffix=" m³/ha"),
                subtitle="Incremento projetado em 12 meses",
                tone="positive" if (k["ganho_medio"] or 0) > 0 else "neutral",
            ),
            KpiItem(
                label="Corte Prioritário (ICA < IMA)",
                value=fmt_pct(pct_corte, decimals=1),
                subtitle="Povoamentos pós-ponto de corte",
                delta=corte_delta_str,
                tone=corte_tone,
            ),
        ]
    )

    if cenario == "SECA_P10":
        render_scope_note(
            "<strong>Nota metodológica (SECA_P10):</strong> Como o modelo campeão é empírico "
            "(<code>HistGradientBoosting</code>) ajustado ao histórico observado, o cenário "
            "<code>SECA_P10</code> reflete interações históricas entre covariáveis climáticas (ET, Rs, VPD) "
            "e incremento, podendo diferir de uma penalização fisiológica determinística."
        )

    df_fut = get_p6_carteira_futura(filters, cenario)
    c1, c2 = st.columns([1.25, 1.0])
    with c1:
        with st.container(border=True):
            render_chart_card_header(
                "Matriz de Decisão Tática (Idade Alvo × Margem ICA − IMA)",
                subtitle="Linha horizontal em y=0 separa ICA < IMA; linha vertical marca 84 meses (7 anos).",
                badge="Quadrantes",
            )
            if df_fut.empty:
                render_chart_empty()
            else:
                st.plotly_chart(build_fig_matriz_tatica(df_fut), width="stretch")

    with c2:
        with st.container(border=True):
            render_chart_card_header(
                "Mapa Geográfico de Prioridade de Colheita",
                subtitle=f"Regime simulado: {_CENARIO_LABELS[cenario]}.",
                badge="MapLibre",
            )
            mapa_m = st.segmented_control(
                "Indicador mapa colheita",
                options=["pct_corte", "vol_prev_medio"],
                default="pct_corte",
                format_func=lambda x: "% Corte Prioritário" if x == "pct_corte" else "Vol. Projetado",
                key="p6_mapa_metric",
                label_visibility="collapsed",
            ) or "pct_corte"
            df_geo = df_fut.dropna(subset=["Latitude", "Longitude"])
            if df_geo.empty:
                render_chart_empty()
            else:
                st.plotly_chart(
                    build_fig_mapa_colheita(df_geo, metric=mapa_m),
                    width="stretch",
                    config={"displayModeBar": True, "scrollZoom": True},
                )

    with st.container(border=True):
        render_chart_card_header(
            "Simulador Comparativo: Clima Normal × Seca Severa (P10) × Chuvoso (P90)",
            subtitle="Sensibilidade do volume projetado e da classificação tática aos 3 regimes climáticos.",
            badge="What-If (+12m)",
        )
        sim_view = st.segmented_control(
            "Visão comparativa",
            options=["prioridade", "volume"],
            default="prioridade",
            format_func=lambda x: "Distribuição de Prioridade (%)" if x == "prioridade" else "Volume Projetado Médio (m³/ha)",
            key="p6_sim_view",
            label_visibility="collapsed",
        ) or "prioridade"
        df_comp = get_p6_comparativo_cenarios(filters)
        if df_comp.empty:
            render_chart_empty()
        else:
            st.plotly_chart(build_fig_simulador_cenarios(df_comp, view=sim_view), width="stretch")

    with st.container(border=True):
        render_chart_card_header(
            "Plano Operacional de Colheita (Carteira Ranqueada)",
            subtitle="Ordenado por prioridade tática e volume projetado (+12m).",
            badge="Tabela Operacional",
        )
        prios = list(_PRIORIDADE_COLORS.keys())
        sel_prio = st.multiselect(
            "Filtrar prioridade",
            options=prios,
            default=prios,
            key="p6_tbl_prio",
        )
        df_tbl = df_fut[df_fut["prioridade_colheita"].isin(sel_prio)] if sel_prio else df_fut
        if df_tbl.empty:
            render_chart_empty("Nenhuma parcela selecionada para as prioridades marcadas.")
        else:
            df_view = df_tbl[
                [
                    "PROJETO",
                    "TALHAO",
                    "Parcela",
                    "MG",
                    "idade_alvo",
                    "volumeha_atual",
                    "volumeha_previsto",
                    "ganho_m3ha",
                    "ica_previsto",
                    "ima_previsto",
                    "prioridade_colheita",
                ]
            ].rename(
                columns={
                    "PROJETO": "Projeto",
                    "TALHAO": "Talhão",
                    "Parcela": "Parcela",
                    "MG": "MG",
                    "idade_alvo": "Idade Alvo (m)",
                    "volumeha_atual": "Vol. Atual (m³/ha)",
                    "volumeha_previsto": "Vol. Previsto (+12m)",
                    "ganho_m3ha": "Ganho (m³/ha)",
                    "ica_previsto": "ICA Prev.",
                    "ima_previsto": "IMA Prev.",
                    "prioridade_colheita": "Prioridade",
                }
            )
            st.dataframe(
                df_view,
                width="stretch",
                hide_index=True,
                height=SLOT_HEIGHTS["md"],
                column_config={
                    "Idade Alvo (m)": st.column_config.NumberColumn(format="%.1f"),
                    "Vol. Atual (m³/ha)": st.column_config.NumberColumn(format="%.2f"),
                    "Vol. Previsto (+12m)": st.column_config.NumberColumn(format="%.2f"),
                    "Ganho (m³/ha)": st.column_config.NumberColumn(format="%+.2f"),
                    "ICA Prev.": st.column_config.NumberColumn(format="%.2f"),
                    "IMA Prev.": st.column_config.NumberColumn(format="%.2f"),
                },
            )
            csv_bytes = df_view.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "Exportar Plano Operacional (CSV)",
                data=csv_bytes,
                file_name=f"plano_colheita_{cenario.lower()}.csv",
                mime="text/csv",
                icon=":material/download:",
            )
