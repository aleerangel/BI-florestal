"""Dashboard 1: Visão Executiva e Geográfica de Estoque Madeireiro."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboards.core.chart_queries import (
    get_p1_diametrica_hist,
    get_p1_drilldown_projetos,
    get_p1_drilldown_table,
    get_p1_drilldown_talhoes,
    get_p1_hipsometrica_sample,
    get_p1_mapa_projetos,
    get_p1_ranking,
)
from dashboards.core.components import (
    KpiItem,
    fmt_int,
    fmt_num,
    render_active_filters_bar,
    render_chart_card_header,
    render_chart_empty,
    render_empty_state,
    render_kpi_row,
    render_page_header,
)
from dashboards.core.filters import GlobalFilters
from dashboards.core.queries import get_p1_kpis
from dashboards.core.theme import PALETTE, SLOT_HEIGHTS, apply_plotly_theme


def build_fig_mapa_estoque(df: pd.DataFrame, metric_col: str, metric_label: str) -> go.Figure:
    """Constrói mapa MapLibre (carto-positron) do estoque por projeto."""
    fig = px.scatter_map(
        df,
        lat="Latitude",
        lon="Longitude",
        color=metric_col,
        size="n_parcelas",
        size_max=26,
        hover_name="PROJETO",
        custom_data=[
            "ano_plantio_pred",
            "mg_pred",
            "volumeha_medio",
            "ima_medio",
            "ba_ha_medio",
            "n_parcelas",
            "n_talhoes",
        ],
        color_continuous_scale="YlGn",
        map_style="carto-positron",
        center={
            "lat": float(df["Latitude"].mean()),
            "lon": float(df["Longitude"].mean()),
        },
        zoom=8.1,
        labels={metric_col: metric_label},
    )
    fig.update_traces(
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Safra predominante: %{customdata[0]}<br>"
            "MG predominante: %{customdata[1]}<br>"
            "Volume Médio: %{customdata[2]:,.2f} m³/ha<br>"
            "IMA Médio: %{customdata[3]:,.2f} m³/ha/ano<br>"
            "Área Basal: %{customdata[4]:,.2f} m²/ha<br>"
            "Parcelas: %{customdata[5]:,d} · Talhões: %{customdata[6]:,d}"
            "<extra></extra>"
        )
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["lg"],
        margin=dict(l=8, r=8, t=12, b=8),
        coloraxis_colorbar=dict(title=dict(text=metric_label, font=dict(size=11)), thickness=12),
    )
    return fig


def build_fig_ranking(df: pd.DataFrame, group_label: str) -> go.Figure:
    """Constrói barras horizontais ordenadas de Volume Médio/ha."""
    df_ord = df.sort_values("volumeha_medio", ascending=True)
    text_labels = [fmt_num(v, decimals=1, suffix=" m³/ha") for v in df_ord["volumeha_medio"]]
    fig = go.Figure(
        go.Bar(
            x=df_ord["volumeha_medio"],
            y=df_ord["grupo"].astype(str),
            orientation="h",
            marker_color=PALETTE["accent"],
            text=text_labels,
            textposition="outside",
            cliponaxis=False,
            customdata=df_ord[["ba_ha_medio", "ima_medio", "n_parcelas"]].to_numpy(),
            hovertemplate=(
                f"<b>{group_label}: %{{y}}</b><br>"
                "Volume Médio: %{x:,.2f} m³/ha<br>"
                "Área Basal: %{customdata[0]:,.2f} m²/ha<br>"
                "IMA Médio: %{customdata[1]:,.2f} m³/ha/ano<br>"
                "Medições: %{customdata[2]:,d}"
                "<extra></extra>"
            ),
        )
    )
    apply_plotly_theme(fig)
    max_x = float(df_ord["volumeha_medio"].max()) if not df_ord.empty else 100.0
    fig.update_layout(
        height=SLOT_HEIGHTS["lg"],
        xaxis=dict(title="Volume Médio (m³/ha)", range=[0, max_x * 1.22]),
        yaxis=dict(title=None, showgrid=False),
        margin=dict(l=16, r=24, t=16, b=40),
    )
    return fig


def build_fig_diametrica_hist(df: pd.DataFrame) -> go.Figure:
    """Constrói histograma agregado de classes diamétricas (DAP em 2 cm)."""
    labels = [f"{int(c)}–{int(c) + 2} cm" for c in df["classe_dap_cm"]]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=df["n_fustes"],
            marker_color=PALETTE["positive"],
            hovertemplate="Classe DAP: %{x}<br>Fustes: %{y:,d}<extra></extra>",
        )
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(title="Classe de DAP (cm)", tickangle=-35),
        yaxis=dict(title="Quantidade de Fustes"),
        margin=dict(l=48, r=16, t=20, b=60),
    )
    return fig


def build_fig_hipsometrica(df: pd.DataFrame) -> go.Figure:
    """Constrói dispersão hipsométrica DAP × AltObs."""
    fig = px.scatter(
        df,
        x="DAP",
        y="AltObs",
        opacity=0.45,
        color_discrete_sequence=[PALETTE["accent"]],
        labels={"DAP": "DAP (cm)", "AltObs": "Altura Observada (m)"},
    )
    fig.update_traces(
        marker=dict(size=5),
        hovertemplate="DAP: %{x:.1f} cm<br>Altura: %{y:.1f} m<extra></extra>",
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        margin=dict(l=48, r=16, t=20, b=48),
    )
    return fig


def render(filters: GlobalFilters) -> None:
    """Renderiza o Dashboard 1 completo com visualizações interativas."""
    k = get_p1_kpis(filters)

    render_page_header(
        breadcrumb="Monitoramento & Clima / 01. Estoque & Geografia",
        title="Visão Executiva e Geográfica de Estoque Madeireiro",
        question=(
            "Qual é o estoque comercial disponível (volume/ha e área basal) e como ele se "
            "distribui espacialmente e diametricamente entre projetos, talhões e materiais genéticos?"
        ),
        sources="Fato_Inventario_Parcela, Fato_Inventario_Fuste, Dim_Localizacao, Dim_Silvicultura, Dim_Idade",
        grain="Global → Projeto (95) → Talhão (897) → Parcela (5.135) → Fuste (180.278)",
        page_num=1,
        sample_badge=f"{fmt_int(k['n_fustes_vivos'])} fustes vivos",
    )

    render_active_filters_bar(filters, key_suffix="p1")

    if k["n_parcelas"] == 0:
        render_empty_state(key="empty_p1")
        return

    render_kpi_row(
        [
            KpiItem(
                label="Volume Médio/ha",
                value=fmt_num(k["volumeha_medio"], decimals=2, suffix=" m³/ha"),
                subtitle="Expansão por área basal",
            ),
            KpiItem(
                label="Área Basal Média",
                value=fmt_num(k["ba_ha_medio"], decimals=2, suffix=" m²/ha"),
                subtitle="Parcelas inventariadas",
            ),
            KpiItem(
                label="Altura Dominante (hd)",
                value=fmt_num(k["hd_medio"], decimals=2, suffix=" m"),
                subtitle="Média do estrato dominante",
            ),
            KpiItem(
                label="Parcelas / Talhões",
                value=fmt_int(k["n_parcelas"]),
                subtitle=f"{fmt_int(k['n_talhoes'])} talhões · {fmt_int(k['n_projetos'])} projetos",
            ),
        ]
    )

    c1, c2 = st.columns([1.45, 1.0])
    with c1:
        with st.container(border=True):
            render_chart_card_header(
                "Mapa Geográfico Interativo — Virginópolis/MG",
                subtitle="Tamanho proporcional ao nº de parcelas; passe o mouse para detalhes do projeto.",
                badge="MapLibre",
            )
            metric_opt = st.segmented_control(
                "Indicador no mapa",
                options=["volumeha_medio", "ima_medio"],
                default="volumeha_medio",
                format_func=lambda m: "Volume Médio (m³/ha)" if m == "volumeha_medio" else "IMA Médio (m³/ha/ano)",
                key="p1_mapa_metrica",
                label_visibility="collapsed",
            ) or "volumeha_medio"
            metric_label = "Volume Médio (m³/ha)" if metric_opt == "volumeha_medio" else "IMA Médio (m³/ha/ano)"
            with st.spinner("Carregando mapa..."):
                df_map = get_p1_mapa_projetos(filters)
            if df_map.empty:
                render_chart_empty("Sem coordenadas disponíveis para o recorte atual.")
            else:
                st.plotly_chart(
                    build_fig_mapa_estoque(df_map, metric_opt, metric_label),
                    width="stretch",
                    config={"displayModeBar": True, "scrollZoom": True},
                )

    with c2:
        with st.container(border=True):
            render_chart_card_header(
                "Ranking Comparativo de Produtividade",
                subtitle="Volume Médio/ha e Área Basal por categoria selecionada.",
                badge="Top N",
            )
            ctrl_a, ctrl_b = st.columns([1.2, 1.0])
            with ctrl_a:
                grp_opt = st.segmented_control(
                    "Agrupar por",
                    options=["MG", "PROJETO"],
                    default="MG",
                    format_func=lambda x: "Material Genético" if x == "MG" else "Projeto",
                    key="p1_rank_grp",
                    label_visibility="collapsed",
                ) or "MG"
            with ctrl_b:
                top_n = st.selectbox(
                    "Top N",
                    options=[10, 15, 20],
                    index=1,
                    format_func=lambda n: f"Top {n}",
                    key="p1_rank_topn",
                    label_visibility="collapsed",
                )
            df_rank = get_p1_ranking(filters, group_by=grp_opt, top_n=int(top_n))
            if df_rank.empty:
                render_chart_empty()
            else:
                grp_label = "Material Genético" if grp_opt == "MG" else "Projeto"
                st.plotly_chart(build_fig_ranking(df_rank, grp_label), width="stretch")

    tab_dap, tab_drill = st.tabs(
        ["Distribuição Diamétrica (DAP × AltObs)", "Drill-down Hierárquico (Projeto → Talhão → Parcela)"]
    )

    with tab_dap:
        with st.container(border=True):
            with st.spinner("Carregando distribuição diamétrica (fustes)..."):
                df_hist = get_p1_diametrica_hist(filters)
                df_hip, total_valid = get_p1_hipsometrica_sample(filters, max_rows=4000)
            amostra_txt = (
                f"Amostra estratificada de {fmt_int(len(df_hip))} de {fmt_int(total_valid)} fustes válidos."
                if total_valid > len(df_hip)
                else f"Total de {fmt_int(total_valid)} fustes válidos no recorte."
            )
            render_chart_card_header(
                "Distribuição Diamétrica (DAP) & Relação Hipsométrica",
                subtitle=amostra_txt,
                badge="Grão: Fuste",
            )
            col_h, col_s = st.columns(2)
            with col_h:
                if df_hist.empty:
                    render_chart_empty("Sem medições de DAP válidas no recorte.")
                else:
                    st.plotly_chart(build_fig_diametrica_hist(df_hist), width="stretch")
            with col_s:
                if df_hip.empty:
                    render_chart_empty("Sem pares DAP × Altura válidos no recorte.")
                else:
                    st.plotly_chart(build_fig_hipsometrica(df_hip), width="stretch")

    with tab_drill:
        with st.container(border=True):
            render_chart_card_header(
                "Drill-down Hierárquico: Projeto → Talhão → Parcela",
                subtitle="Inspeção tabular com exportação direta em CSV.",
                badge="Tabela Analítica",
            )
            projs = get_p1_drilldown_projetos(filters)
            sel_col1, sel_col2 = st.columns(2)
            with sel_col1:
                sel_proj = st.selectbox(
                    "Projeto",
                    options=["Todos", *projs],
                    key="p1_drill_proj",
                )
            with sel_col2:
                talhoes = get_p1_drilldown_talhoes(filters, sel_proj)
                sel_tal = st.selectbox(
                    "Talhão",
                    options=["Todos", *talhoes],
                    key="p1_drill_tal",
                )

            df_drill = get_p1_drilldown_table(filters, projeto=sel_proj, talhao=sel_tal)
            if df_drill.empty:
                render_chart_empty("Nenhuma parcela encontrada para a combinação selecionada.")
            else:
                df_view = df_drill.rename(
                    columns={
                        "Ano_IFC": "Ano IFC",
                        "PROJETO": "Projeto",
                        "TALHAO": "Talhão",
                        "Parcela": "Parcela",
                        "ROT": "Rotação",
                        "CICLO": "Ciclo",
                        "MG": "MG",
                        "ESPACAMENTO": "Espaçamento",
                        "IDADE": "Idade (m)",
                        "volumeha": "Volume (m³/ha)",
                        "ba_ha": "Área Basal (m²/ha)",
                        "hd": "hd (m)",
                        "nha": "nha (árv/ha)",
                        "ima": "IMA (m³/ha/ano)",
                        "sobrevivencia_cova_pct": "Sobrev. (%)",
                    }
                )
                st.dataframe(
                    df_view,
                    width="stretch",
                    hide_index=True,
                    height=SLOT_HEIGHTS["md"],
                    column_config={
                        "Volume (m³/ha)": st.column_config.NumberColumn(format="%.2f"),
                        "Área Basal (m²/ha)": st.column_config.NumberColumn(format="%.2f"),
                        "hd (m)": st.column_config.NumberColumn(format="%.2f"),
                        "IMA (m³/ha/ano)": st.column_config.NumberColumn(format="%.2f"),
                        "Sobrev. (%)": st.column_config.NumberColumn(format="%.1f%%"),
                    },
                )
                csv_bytes = df_view.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "Exportar tabela (CSV)",
                    data=csv_bytes,
                    file_name="estoque_parcelas_drilldown.csv",
                    mime="text/csv",
                    icon=":material/download:",
                )
