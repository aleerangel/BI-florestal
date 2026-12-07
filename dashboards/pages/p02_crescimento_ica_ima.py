"""Dashboard 2: Dinâmica de Crescimento e Ponto Técnico de Corte (ICA × IMA)."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from dashboards.core.chart_queries import (
    get_p2_comp_grupos,
    get_p2_curvas_ica_ima,
    get_p2_rotacoes_dist,
    get_p2_rotacoes_resumo,
)
from dashboards.core.components import (
    KpiItem,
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
from dashboards.core.queries import get_p2_kpis
from dashboards.core.theme import PALETTE, PLOTLY_COLORWAY, SLOT_HEIGHTS, apply_plotly_theme


def _estimar_cruzamento(df: pd.DataFrame) -> tuple[float, float] | None:
    """Interpola linearmente a idade (anos) onde ICA cruza abaixo do IMA."""
    if len(df) < 2:
        return None
    df_s = df.sort_values("idade_anos").reset_index(drop=True)
    diff = df_s["ica_medio"] - df_s["ima_medio"]
    for idx in range(len(df_s) - 1):
        d1, d2 = float(diff.iloc[idx]), float(diff.iloc[idx + 1])
        if d1 >= 0 and d2 <= 0 and (d1 - d2) != 0:
            t = d1 / (d1 - d2)
            x1, x2 = float(df_s["idade_anos"].iloc[idx]), float(df_s["idade_anos"].iloc[idx + 1])
            y1, y2 = float(df_s["ima_medio"].iloc[idx]), float(df_s["ima_medio"].iloc[idx + 1])
            return x1 + t * (x2 - x1), y1 + t * (y2 - y1)
    return None


def build_fig_curvas_ica_ima(df: pd.DataFrame, *, show_volume: bool = False) -> go.Figure:
    """Constrói curvas ICA × IMA por classe de idade com anotação de cruzamento."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(
            x=df["idade_anos"],
            y=df["ica_medio"],
            mode="lines+markers",
            name="ICA (m³/ha/ano)",
            line=dict(color=PALETTE["accent"], width=2.8),
            marker=dict(size=7),
            hovertemplate="Idade: %{x} anos<br>ICA: %{y:.2f} m³/ha/ano<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=df["idade_anos"],
            y=df["ima_medio"],
            mode="lines+markers",
            name="IMA (m³/ha/ano)",
            line=dict(color=PLOTLY_COLORWAY[1], width=2.8),
            marker=dict(size=7),
            hovertemplate="Idade: %{x} anos<br>IMA: %{y:.2f} m³/ha/ano<extra></extra>",
        ),
        secondary_y=False,
    )
    if show_volume:
        fig.add_trace(
            go.Scatter(
                x=df["idade_anos"],
                y=df["volumeha_medio"],
                mode="lines+markers",
                name="Volume Médio (m³/ha)",
                line=dict(color=PALETTE["warning"], width=2, dash="dot"),
                marker=dict(size=5),
                hovertemplate="Idade: %{x} anos<br>Volume: %{y:,.1f} m³/ha<extra></extra>",
            ),
            secondary_y=True,
        )

    cruz = _estimar_cruzamento(df)
    if cruz is not None:
        x_c, y_c = cruz
        fig.add_vline(
            x=x_c,
            line_dash="dash",
            line_color=PALETTE["danger"],
            line_width=1.6,
        )
        fig.add_annotation(
            x=x_c,
            y=y_c,
            text=f"Corte Técnico: {fmt_num(x_c, decimals=1)} anos ({fmt_num(y_c, decimals=1)} m³/ha/ano)",
            showarrow=True,
            arrowhead=2,
            ax=38,
            ay=-34,
            font=dict(size=11, color=PALETTE["danger"]),
            bgcolor="rgba(255,255,255,0.9)",
            bordercolor=PALETTE["danger"],
        )

    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(title="Idade Biológica (anos)", dtick=1),
        yaxis=dict(title="Incremento (m³/ha/ano)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=48, r=48 if show_volume else 20, t=42, b=42),
    )
    if show_volume:
        fig.update_yaxes(title_text="Volume Médio (m³/ha)", showgrid=False, secondary_y=True)
    return fig


def build_fig_comp_grupos(df: pd.DataFrame, *, metric: str, dim_label: str) -> go.Figure:
    """Constrói linhas comparativas de IMA ou ICA para os Top 5 grupos."""
    y_col = "ima_medio" if metric == "IMA" else "ica_medio"
    y_title = f"{metric} Médio (m³/ha/ano)"
    fig = px.line(
        df,
        x="idade_anos",
        y=y_col,
        color="grupo",
        markers=True,
        color_discrete_sequence=PLOTLY_COLORWAY,
        labels={"idade_anos": "Idade (anos)", y_col: y_title, "grupo": dim_label},
    )
    fig.update_traces(
        line=dict(width=2.3),
        hovertemplate=f"{dim_label}: %{{fullData.name}}<br>Idade: %{{x}} anos<br>{metric}: %{{y:.2f}} m³/ha/ano<extra></extra>",
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(dtick=1),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        margin=dict(l=48, r=16, t=42, b=42),
    )
    return fig


def build_fig_rotacoes(df: pd.DataFrame, *, metric_col: str, metric_label: str) -> go.Figure:
    """Constrói boxplot comparando 1ª e 2ª Rotação por fase de desenvolvimento."""
    ordem_fases = [
        "Inicial (0-2 anos)",
        "Crescimento (2-4 anos)",
        "Maturação (4-6 anos)",
        "Corte (6+ anos)",
    ]
    fig = px.box(
        df,
        x="Fase_Desenvolvimento",
        y=metric_col,
        color="rotacao_label",
        category_orders={"Fase_Desenvolvimento": ordem_fases},
        color_discrete_map={
            "1ª Rotação (Alto Fuste)": PALETTE["accent"],
            "2ª Rotação (Talhadia)": PLOTLY_COLORWAY[2],
        },
        labels={
            "Fase_Desenvolvimento": "Fase de Desenvolvimento",
            metric_col: metric_label,
            "rotacao_label": "Rotação",
        },
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["sm"],
        boxmode="group",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        margin=dict(l=48, r=16, t=36, b=40),
    )
    return fig


def render(filters: GlobalFilters) -> None:
    """Renderiza o Dashboard 2 completo."""
    k = get_p2_kpis(filters)

    render_page_header(
        breadcrumb="Monitoramento & Clima / 02. Crescimento (ICA × IMA)",
        title="Dinâmica de Crescimento e Ponto Técnico de Corte (ICA × IMA)",
        question=(
            "Em que idade biológica ocorre o cruzamento técnico entre ICA e IMA (ponto ótimo de corte) "
            "e como essa curva varia por material genético, espaçamento, rotação e ciclo?"
        ),
        sources="Fato_Crescimento_Parcela, vw_curvas_ica_ima, Dim_Idade, Dim_Silvicultura",
        grain="Transições t1 → t2 (3.262 pares) • Idade Biológica (Anos/Meses) • MG / Espaçamento / ROT",
        page_num=2,
        sample_badge=f"{fmt_int(k['n_pares'])} transições válidas (6–24m)",
    )

    render_active_filters_bar(filters, key_suffix="p2")

    if k["n_pares"] == 0:
        render_empty_state(key="empty_p2")
        return

    cruz_label = str(k["cruzamento"]) if k["cruzamento"] else "—"

    render_kpi_row(
        [
            KpiItem(
                label="IMA Médio (t₂)",
                value=fmt_num(k["ima_medio"], decimals=2, suffix=" m³/ha/ano"),
                subtitle="Incremento Médio Anual",
            ),
            KpiItem(
                label="ICA Médio (t₁→t₂)",
                value=fmt_num(k["ica_medio"], decimals=2, suffix=" m³/ha/ano"),
                subtitle="Incremento Corrente Anual",
            ),
            KpiItem(
                label="Cruzamento Técnico",
                value=cruz_label,
                subtitle="Ponto estimado ICA = IMA",
            ),
            KpiItem(
                label="Pares Pós-Pico",
                value=fmt_pct(k["pct_pos_pico"], decimals=1),
                subtitle="Transições com ICA < IMA",
            ),
        ]
    )

    c1, c2 = st.columns([1.55, 1.0])
    with c1:
        with st.container(border=True):
            render_chart_card_header(
                "Curvas Clássicas ICA × IMA por Idade Biológica",
                subtitle="Identificação dinâmica do ponto técnico de corte (ICA = IMA).",
                badge="ICA × IMA",
            )
            show_vol = st.checkbox(
                "Sobrepor Volume Médio/ha (eixo secundário)",
                value=False,
                key="p2_show_vol",
            )
            df_curvas = get_p2_curvas_ica_ima(filters)
            if df_curvas.empty:
                render_chart_empty("Poucas observações por classe de idade para traçar as curvas.")
            else:
                st.plotly_chart(
                    build_fig_curvas_ica_ima(df_curvas, show_volume=show_vol),
                    width="stretch",
                )

    with c2:
        with st.container(border=True):
            render_chart_card_header(
                "Comparativo por Material Genético e Espaçamento",
                subtitle="Top 5 categorias com maior volume de transições.",
                badge="Top 5 Séries",
            )
            col_d, col_m = st.columns([1.3, 1.0])
            with col_d:
                dim_opt = st.segmented_control(
                    "Dimensão",
                    options=["MG", "ESPACAMENTO"],
                    default="MG",
                    format_func=lambda x: "Material Genético" if x == "MG" else "Espaçamento",
                    key="p2_comp_dim",
                    label_visibility="collapsed",
                ) or "MG"
            with col_m:
                met_opt = st.segmented_control(
                    "Métrica",
                    options=["IMA", "ICA"],
                    default="IMA",
                    key="p2_comp_met",
                    label_visibility="collapsed",
                ) or "IMA"
            df_comp = get_p2_comp_grupos(filters, dim=dim_opt, max_groups=5)
            if df_comp.empty:
                render_chart_empty()
            else:
                dim_label = "Material Genético" if dim_opt == "MG" else "Espaçamento"
                st.plotly_chart(
                    build_fig_comp_grupos(df_comp, metric=met_opt, dim_label=dim_label),
                    width="stretch",
                )

    with st.container(border=True):
        render_chart_card_header(
            "Comparativo Estrutural: 1ª Rotação (Alto Fuste) vs. 2ª Rotação (Talhadia)",
            subtitle="Distribuição por fase de desenvolvimento e tabela resumo auditável por idade.",
            badge="Rotações",
        )
        rot_metric = st.segmented_control(
            "Métrica de rotação",
            options=["ima2", "ica", "volumeha2"],
            default="ima2",
            format_func=lambda x: {
                "ima2": "IMA (m³/ha/ano)",
                "ica": "ICA (m³/ha/ano)",
                "volumeha2": "Volume (m³/ha)",
            }[x],
            key="p2_rot_metric",
            label_visibility="collapsed",
        ) or "ima2"
        metric_labels = {
            "ima2": "IMA (m³/ha/ano)",
            "ica": "ICA (m³/ha/ano)",
            "volumeha2": "Volume (m³/ha)",
        }
        col_box, col_tbl = st.columns([1.45, 1.0])
        with col_box:
            df_rot = get_p2_rotacoes_dist(filters)
            if df_rot.empty:
                render_chart_empty()
            else:
                st.plotly_chart(
                    build_fig_rotacoes(df_rot, metric_col=rot_metric, metric_label=metric_labels[rot_metric]),
                    width="stretch",
                )
        with col_tbl:
            df_res = get_p2_rotacoes_resumo(filters)
            if df_res.empty:
                render_chart_empty()
            else:
                df_res_v = df_res.rename(
                    columns={
                        "rotacao": "Rotação",
                        "idade_anos": "Idade (anos)",
                        "n_pares": "Pares",
                        "volumeha_medio": "Vol. Médio",
                        "ima_medio": "IMA Médio",
                        "ica_medio": "ICA Médio",
                    }
                )
                st.dataframe(
                    df_res_v,
                    width="stretch",
                    hide_index=True,
                    height=SLOT_HEIGHTS["sm"],
                    column_config={
                        "Vol. Médio": st.column_config.NumberColumn(format="%.2f"),
                        "IMA Médio": st.column_config.NumberColumn(format="%.2f"),
                        "ICA Médio": st.column_config.NumberColumn(format="%.2f"),
                    },
                )
