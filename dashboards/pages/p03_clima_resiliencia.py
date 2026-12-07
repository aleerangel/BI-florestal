"""Dashboard 3: Monitoramento Agroclimático e Resiliência Hídrica (BR-DWGD)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from dashboards.core.chart_queries import (
    get_p3_mapa_clima,
    get_p3_resposta_anual,
    get_p3_resposta_scatter,
    get_p3_serie_climatica,
)
from dashboards.core.components import (
    KpiItem,
    fmt_delta,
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
from dashboards.core.queries import get_p3_kpis
from dashboards.core.theme import PALETTE, PLOTLY_COLORWAY, SLOT_HEIGHTS, apply_plotly_theme


def build_fig_serie_climatica(df: pd.DataFrame, *, granularidade: str) -> go.Figure:
    """Constrói subplots sincronizados de pr, ET e Balanço Hídrico (pr - ET)."""
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        row_heights=[0.54, 0.46],
    )
    fig.add_trace(
        go.Scatter(
            x=df["periodo"],
            y=df["pr_mm"],
            mode="lines+markers",
            name="Precipitação (pr)",
            line=dict(color=PLOTLY_COLORWAY[1], width=2.5),
            marker=dict(size=6 if granularidade == "Anual" else 4),
            hovertemplate="Período: %{x}<br>Precipitação: %{y:,.1f} mm<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df["periodo"],
            y=df["et_mm"],
            mode="lines+markers",
            name="Evapotranspiração (ET)",
            line=dict(color=PALETTE["warning"], width=2.2, dash="dash"),
            marker=dict(size=6 if granularidade == "Anual" else 4),
            hovertemplate="Período: %{x}<br>ET: %{y:,.1f} mm<extra></extra>",
        ),
        row=1,
        col=1,
    )

    bar_colors = [
        PALETTE["positive"] if float(v) >= 0 else PALETTE["danger"]
        for v in df["balanco_mm"]
    ]
    fig.add_trace(
        go.Bar(
            x=df["periodo"],
            y=df["balanco_mm"],
            name="Balanço Hídrico (pr − ET)",
            marker_color=bar_colors,
            hovertemplate="Período: %{x}<br>Balanço: %{y:+,.1f} mm<extra></extra>",
        ),
        row=2,
        col=1,
    )
    fig.add_hline(y=0, line_color=PALETTE["muted"], line_width=1, row=2, col=1)

    if granularidade == "Anual":
        anos_presentes = set(df["periodo"].astype(int).tolist())
        for ano_seca, label_seca in [(2007, "Seca 2007"), (2010, "Seca 2010"), (2012, "Seca 2012")]:
            if ano_seca in anos_presentes:
                val = float(df.loc[df["periodo"] == ano_seca, "balanco_mm"].iloc[0])
                fig.add_annotation(
                    x=ano_seca,
                    y=val,
                    text=f"{label_seca} ({fmt_delta(val, decimals=0, suffix=' mm')})",
                    showarrow=True,
                    arrowhead=2,
                    ax=0,
                    ay=26,
                    font=dict(size=10, color=PALETTE["danger"]),
                    bgcolor="rgba(255,255,255,0.88)",
                    row=2,
                    col=1,
                )

    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=52, r=20, t=42, b=36),
    )
    fig.update_yaxes(title_text="mm", row=1, col=1)
    fig.update_yaxes(title_text="Saldo (mm)", row=2, col=1)
    if granularidade == "Anual":
        fig.update_xaxes(dtick=1, row=2, col=1)
    return fig


def build_fig_resposta_temporal(df: pd.DataFrame, *, var_col: str, var_label: str) -> go.Figure:
    """Constrói série dual-axis cruzando variável climática e ICA médio anual."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=df["ano"],
            y=df[var_col],
            name=var_label,
            marker_color=PLOTLY_COLORWAY[3],
            opacity=0.65,
            hovertemplate=f"Ano: %{{x}}<br>{var_label}: %{{y:,.2f}}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=df["ano"],
            y=df["ica_medio"],
            mode="lines+markers",
            name="ICA Médio (m³/ha/ano)",
            line=dict(color=PALETTE["accent"], width=2.8),
            marker=dict(size=7),
            hovertemplate="Ano: %{x}<br>ICA Médio: %{y:.2f} m³/ha/ano<extra></extra>",
        ),
        secondary_y=True,
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(title="Ano de Medição", dtick=1),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=48, r=48, t=40, b=40),
    )
    fig.update_yaxes(title_text=var_label, secondary_y=False)
    fig.update_yaxes(title_text="ICA (m³/ha/ano)", showgrid=False, secondary_y=True)
    return fig


def build_fig_resposta_scatter(df: pd.DataFrame, *, var_col: str, var_label: str) -> go.Figure:
    """Constrói dispersão clima × ICA com linha de tendência linear OLS."""
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df[var_col],
            y=df["ica"],
            mode="markers",
            name="Transições [t₁, t₂]",
            marker=dict(color=PALETTE["accent"], size=5, opacity=0.4),
            hovertemplate=f"{var_label}: %{{x:,.2f}}<br>ICA: %{{y:.2f}} m³/ha/ano<extra></extra>",
        )
    )
    if len(df) >= 3 and df[var_col].nunique() >= 2:
        x_vals = df[var_col].to_numpy(dtype=float)
        y_vals = df["ica"].to_numpy(dtype=float)
        slope, intercept = np.polyfit(x_vals, y_vals, 1)
        x_line = np.linspace(float(x_vals.min()), float(x_vals.max()), 50)
        y_line = slope * x_line + intercept
        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name="Tendência Linear",
                line=dict(color=PALETTE["danger"], width=2.2),
            )
        )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(title=var_label),
        yaxis=dict(title="ICA (m³/ha/ano)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=48, r=16, t=40, b=42),
    )
    return fig


def build_fig_mapa_clima(df: pd.DataFrame, *, var_col: str, var_label: str) -> go.Figure:
    """Constrói mapa MapLibre climático dos projetos."""
    is_div = var_col == "balanco_hidrico_mm"
    fig = px.scatter_map(
        df,
        lat="Latitude",
        lon="Longitude",
        color=var_col,
        hover_name="PROJETO",
        custom_data=["pr_anual_mm", "et_anual_mm", "balanco_hidrico_mm", "tmax_media_c", "rs_media"],
        color_continuous_scale="RdBu" if is_div else "YlOrRd",
        color_continuous_midpoint=0.0 if is_div else None,
        map_style="carto-positron",
        center={"lat": float(df["Latitude"].mean()), "lon": float(df["Longitude"].mean())},
        zoom=8.0,
        labels={var_col: var_label},
    )
    fig.update_traces(
        marker=dict(size=10),
        hovertemplate=(
            "<b>%{hovertext}</b><br>"
            "Precipitação Anual: %{customdata[0]:,.1f} mm<br>"
            "ET Anual: %{customdata[1]:,.1f} mm<br>"
            "Balanço Hídrico: %{customdata[2]:+,.1f} mm<br>"
            "Tmax Média: %{customdata[3]:.2f} °C<br>"
            "Radiação (Rs): %{customdata[4]:.2f} MJ/m²/dia"
            "<extra></extra>"
        ),
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        margin=dict(l=8, r=8, t=12, b=8),
        coloraxis_colorbar=dict(title=dict(text=var_label, font=dict(size=11)), thickness=12),
    )
    return fig


def render(filters: GlobalFilters) -> None:
    """Renderiza o Dashboard 3 completo."""
    k = get_p3_kpis(filters)

    render_page_header(
        breadcrumb="Monitoramento & Clima / 03. Clima & Resiliência",
        title="Monitoramento Agroclimático e Resiliência Hídrica (2006–2012)",
        question=(
            "Como os eventos de déficit hídrico severo (2007, 2010 e 2012) e o estresse "
            "térmico/VPD afetaram o incremento volumétrico (ICA) dos povoamentos?"
        ),
        sources="Fato_Clima (7.980 reg.), vw_clima_anual_projeto, Fato_Crescimento_Parcela",
        grain="Mensal / Anual (2006–2012) → Projeto (95) → Intervalo exato [t1, t2]",
        page_num=3,
        sample_badge=f"{fmt_int(k['n_anos_clima'])} anos no recorte",
    )

    render_active_filters_bar(filters, key_suffix="p3")

    if k["n_anos_clima"] == 0:
        render_empty_state(key="empty_p3")
        return

    anos_seca = k["anos_seca"]
    seca_delta = f"{fmt_int(anos_seca)} anos < -200 mm" if anos_seca is not None else None
    seca_tone = "warning" if (anos_seca or 0) > 0 else "positive"

    render_kpi_row(
        [
            KpiItem(
                label="Precipitação Anual",
                value=fmt_num(k["pr_anual_media"], decimals=1, suffix=" mm"),
                subtitle="Média entre projetos (BR-DWGD)",
                scope_tag="Ano + Projeto",
            ),
            KpiItem(
                label="Evapotranspiração (ET)",
                value=fmt_num(k["et_anual_media"], decimals=1, suffix=" mm"),
                subtitle="Demanda atmosférica anual",
                scope_tag="Ano + Projeto",
            ),
            KpiItem(
                label="Balanço Hídrico Médio",
                value=fmt_delta(k["balanco_medio"], decimals=1, suffix=" mm"),
                subtitle="Saldo pr − ET anual",
                delta=seca_delta,
                tone=seca_tone,
                scope_tag="Ano + Projeto",
            ),
            KpiItem(
                label="VPD Médio (t₁→t₂)",
                value=fmt_num(k["vpd_medio"], decimals=3, suffix=" kPa"),
                subtitle="Déficit de pressão de vapor",
                scope_tag="Todos os filtros",
            ),
        ]
    )

    with st.container(border=True):
        render_chart_card_header(
            "Série Temporal 2006–2012: Precipitação (pr), Evapotranspiração (ET) e Balanço Hídrico",
            subtitle="Superávit em verde e déficit hídrico em vermelho (destaque para 2007, 2010 e 2012).",
            badge="BR-DWGD",
        )
        gran = st.segmented_control(
            "Granularidade temporal",
            options=["Anual", "Mensal"],
            default="Anual",
            key="p3_gran",
            label_visibility="collapsed",
        ) or "Anual"
        df_cli = get_p3_serie_climatica(filters, granularidade=gran)
        if df_cli.empty:
            render_chart_empty()
        else:
            st.plotly_chart(build_fig_serie_climatica(df_cli, granularidade=gran), width="stretch")

    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        with st.container(border=True):
            render_chart_card_header(
                "Resposta Fisiológica: Balanço Hídrico & VPD vs. Incremento (ICA)",
                subtitle="Impacto do estresse hídrico e atmosférico sobre o crescimento marginal.",
                badge="Clima × ICA",
            )
            ca, cb = st.columns(2)
            with ca:
                var_opt = st.segmented_control(
                    "Variável climática",
                    options=["balanco", "vpd"],
                    default="balanco",
                    format_func=lambda x: "Balanço Hídrico (mm)" if x == "balanco" else "VPD Médio (kPa)",
                    key="p3_resp_var",
                    label_visibility="collapsed",
                ) or "balanco"
            with cb:
                modo_opt = st.segmented_control(
                    "Modo",
                    options=["temporal", "scatter"],
                    default="temporal",
                    format_func=lambda x: "Série Anual" if x == "temporal" else "Dispersão",
                    key="p3_resp_modo",
                    label_visibility="collapsed",
                ) or "temporal"

            if modo_opt == "temporal":
                df_resp = get_p3_resposta_anual(filters)
                if df_resp.empty:
                    render_chart_empty()
                else:
                    v_col = "balanco_hidrico_medio" if var_opt == "balanco" else "vpd_medio"
                    v_lbl = "Balanço Hídrico (mm)" if var_opt == "balanco" else "VPD Médio (kPa)"
                    st.plotly_chart(build_fig_resposta_temporal(df_resp, var_col=v_col, var_label=v_lbl), width="stretch")
            else:
                df_scat = get_p3_resposta_scatter(filters)
                if df_scat.empty:
                    render_chart_empty()
                else:
                    v_col = "balanco_hidrico" if var_opt == "balanco" else "vpd_media"
                    v_lbl = "Balanço Hídrico (mm)" if var_opt == "balanco" else "VPD Médio (kPa)"
                    st.plotly_chart(build_fig_resposta_scatter(df_scat, var_col=v_col, var_label=v_lbl), width="stretch")

    with c2:
        with st.container(border=True):
            render_chart_card_header(
                "Mapa Espacial de Aridez e Regime Térmico por Projeto",
                subtitle="Distribuição espacial climática em Virginópolis/MG.",
                badge="MapLibre",
            )
            mapa_var = st.segmented_control(
                "Camada climática",
                options=["balanco_hidrico_mm", "tmax_media_c", "rs_media"],
                default="balanco_hidrico_mm",
                format_func=lambda x: {
                    "balanco_hidrico_mm": "Balanço Hídrico",
                    "tmax_media_c": "Tmax (°C)",
                    "rs_media": "Radiação (Rs)",
                }[x],
                key="p3_mapa_var",
                label_visibility="collapsed",
            ) or "balanco_hidrico_mm"
            mapa_labels = {
                "balanco_hidrico_mm": "Balanço Hídrico (mm)",
                "tmax_media_c": "Tmax Média (°C)",
                "rs_media": "Radiação Solar (Rs)",
            }
            df_mcli = get_p3_mapa_clima(filters)
            if df_mcli.empty:
                render_chart_empty()
            else:
                st.plotly_chart(
                    build_fig_mapa_clima(df_mcli, var_col=mapa_var, var_label=mapa_labels[mapa_var]),
                    width="stretch",
                    config={"displayModeBar": True, "scrollZoom": True},
                )
