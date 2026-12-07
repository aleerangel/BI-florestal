"""Dashboard 5: Auditoria Científica dos Modelos de Prognose (ML)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboards.core.chart_queries import get_p5_oof_data
from dashboards.core.components import (
    KpiItem,
    fmt_delta,
    fmt_int,
    fmt_model_name,
    fmt_num,
    fmt_pct,
    fmt_scenario_name,
    render_active_filters_bar,
    render_chart_card_header,
    render_chart_empty,
    render_kpi_row,
    render_page_header,
    render_scope_note,
)
from dashboards.core.db import load_feature_importance, load_ml_matrix
from dashboards.core.filters import GlobalFilters
from dashboards.core.queries import get_p5_kpis
from dashboards.core.theme import PALETTE, PLOTLY_COLORWAY, SLOT_HEIGHTS, apply_plotly_theme

_FEATURE_LABELS: dict[str, str] = {
    "volumeha1": "Volume Inicial (t₁)",
    "ba1": "Área Basal Inicial (t₁)",
    "idade1": "Idade Inicial (t₁)",
    "idade2": "Idade Alvo (t₂)",
    "dap_medio1": "DAP Médio (t₁)",
    "et_acum": "Evapotranspiração Acum. (ET)",
    "rs_media": "Radiação Solar Média (Rs)",
    "u2_media": "Velocidade do Vento (u₂)",
    "dap_std1": "Desvio Padrão do DAP (t₁)",
    "dap_max1": "DAP Máximo (t₁)",
    "hd1": "Altura Dominante (t₁)",
    "MG": "Material Genético (MG)",
    "ht_min1": "Altura Mínima (t₁)",
    "alt_media1": "Altura Média (t₁)",
    "pr_acum": "Precipitação Acumulada (pr)",
    "ht_max1": "Altura Máxima (t₁)",
    "dap_min1": "DAP Mínimo (t₁)",
    "PROJETO": "Projeto",
    "tmax_media": "Temperatura Máxima (Tmax)",
    "nha1": "Densidade Inicial (nha₁)",
    "tmin_media": "Temperatura Mínima (Tmin)",
    "rh_media": "Umidade Relativa (RH)",
    "ESPACAMENTO": "Espaçamento",
    "ROT": "Rotação",
    "CICLO": "Ciclo",
}

_CLIMATE_FEATURES = {
    "et_acum",
    "rs_media",
    "u2_media",
    "pr_acum",
    "tmax_media",
    "tmin_media",
    "rh_media",
}


def build_fig_heatmap_benchmark(df_mat: pd.DataFrame, *, metric: str) -> go.Figure:
    """Constrói heatmap anotado 9 modelos × 7 cenários."""
    meta = {
        "rmse_rel_pct": ("RMSE% (CV)", "YlGn_r", 2),
        "r2": ("R² (CV)", "YlGn", 4),
        "mae": ("MAE (m³/ha)", "YlGn_r", 2),
        "mbe": ("MBE (m³/ha)", "RdBu", 2),
    }
    label, scale, dec = meta[metric]

    ordem_cen = [
        "florestal_climatico_originais",
        "florestal_climatico_calculadas",
        "florestal_classico_originais",
        "top_15_intra_fold",
        "top_15_eda_fixo",
        "top_5_intra_fold",
        "top_5_eda_fixo",
    ]
    ordem_mod = (
        df_mat[df_mat["scenario_id"] == "florestal_climatico_originais"]
        .sort_values("rmse_rel_pct")["model_id"]
        .tolist()
    )

    piv = df_mat.pivot(index="model_id", columns="scenario_id", values=metric)
    piv = piv.reindex([m for m in ordem_mod if m in piv.index])
    piv = piv.reindex([c for c in ordem_cen if c in piv.columns], axis=1)

    y_labels = [fmt_model_name(m) for m in piv.index]
    x_labels = [fmt_scenario_name(c) for c in piv.columns]
    text_mat = [
        [fmt_num(v, decimals=dec) if pd.notna(v) else "" for v in row]
        for row in piv.to_numpy()
    ]

    fig = go.Figure(
        go.Heatmap(
            z=piv.to_numpy(),
            x=x_labels,
            y=y_labels,
            text=text_mat,
            texttemplate="%{text}",
            textfont=dict(size=10),
            colorscale=scale,
            zmid=0.0 if metric == "mbe" else None,
            colorbar=dict(title=dict(text=label, font=dict(size=11)), thickness=12),
            hovertemplate="Modelo: %{y}<br>Cenário: %{x}<br>" + label + ": %{z}<extra></extra>",
        )
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(tickangle=-22),
        yaxis=dict(autorange="reversed"),
        margin=dict(l=16, r=16, t=20, b=64),
    )
    return fig


def build_fig_ganho_climatico(df_mat: pd.DataFrame) -> go.Figure:
    """Constrói barras agrupadas comparando cenários clássico, clima direto e FAO-56."""
    cenarios = [
        ("florestal_classico_originais", "Florestal Clássico", PALETTE["neutral"]),
        ("florestal_climatico_originais", "Florestal + Clima Direto", PALETTE["accent"]),
        ("florestal_climatico_calculadas", "Calculadas FAO-56", PLOTLY_COLORWAY[1]),
    ]
    sub = df_mat[df_mat["model_id"] != "dummy_mean"].copy()
    ordem = (
        sub[sub["scenario_id"] == "florestal_climatico_originais"]
        .sort_values("rmse_rel_pct")["model_id"]
        .tolist()
    )

    clutter_val = float(
        df_mat.loc[
            (df_mat["model_id"] == "clutter_log_ridge")
            & (df_mat["scenario_id"] == "florestal_classico_originais"),
            "rmse_rel_pct",
        ].iloc[0]
    )

    fig = go.Figure()
    for scen_id, scen_name, color in cenarios:
        s_df = sub[sub["scenario_id"] == scen_id].set_index("model_id").reindex(ordem)
        fig.add_trace(
            go.Bar(
                x=[fmt_model_name(m) for m in ordem],
                y=s_df["rmse_rel_pct"],
                name=scen_name,
                marker_color=color,
                hovertemplate=f"<b>%{{x}}</b><br>{scen_name}<br>RMSE%: %{{y:.2f}}%<extra></extra>",
            )
        )

    fig.add_hline(
        y=clutter_val,
        line_dash="dash",
        line_color=PALETTE["danger"],
        annotation_text=f"Baseline Clutter ({fmt_pct(clutter_val, decimals=2)})",
        annotation_position="top right",
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        barmode="group",
        xaxis=dict(tickangle=-22),
        yaxis=dict(title="RMSE% (menor é melhor)"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=48, r=16, t=42, b=58),
    )
    return fig


def build_fig_oof_scatter(df_oof: pd.DataFrame) -> go.Figure:
    """Constrói dispersão Realizado × Previsto (OOF) com linha 1:1."""
    max_val = float(max(df_oof["volumeha_real"].max(), df_oof["volumeha_previsto"].max())) * 1.04
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=df_oof["volumeha_real"],
            y=df_oof["volumeha_previsto"],
            mode="markers",
            name="Pares OOF",
            marker=dict(color=PALETTE["accent"], size=5, opacity=0.42),
            customdata=df_oof[["PROJETO", "TALHAO", "MG", "erro_pct"]].to_numpy(),
            hovertemplate=(
                "Projeto: %{customdata[0]} · Talhão: %{customdata[1]}<br>"
                "MG: %{customdata[2]}<br>"
                "Realizado: %{x:,.1f} m³/ha<br>"
                "Previsto: %{y:,.1f} m³/ha<br>"
                "Erro: %{customdata[3]:+.1f}%"
                "<extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[0, max_val],
            y=[0, max_val],
            mode="lines",
            name="Identidade (1:1)",
            line=dict(color=PALETTE["danger"], width=2, dash="dash"),
        )
    )
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(title="Volume Realizado (m³/ha)", range=[0, max_val]),
        yaxis=dict(title="Volume Previsto OOF (m³/ha)", range=[0, max_val]),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=48, r=16, t=38, b=42),
    )
    return fig


def build_fig_oof_residuos(df_oof: pd.DataFrame, *, modo: str) -> go.Figure:
    """Constrói análise de resíduos (dispersão ou histograma de erro_pct)."""
    fig = go.Figure()
    if modo == "hist":
        fig.add_trace(
            go.Histogram(
                x=df_oof["erro_pct"].dropna(),
                nbinsx=40,
                marker_color=PLOTLY_COLORWAY[1],
                name="Frequência",
                hovertemplate="Erro (%): %{x:.1f}%<br>Parcelas: %{y}<extra></extra>",
            )
        )
        fig.add_vline(x=0, line_dash="dash", line_color=PALETTE["danger"], line_width=1.8)
        apply_plotly_theme(fig)
        fig.update_layout(
            height=SLOT_HEIGHTS["md"],
            xaxis=dict(title="Erro Relativo (%)"),
            yaxis=dict(title="Frequência"),
            margin=dict(l=48, r=16, t=38, b=42),
        )
        return fig

    fig.add_trace(
        go.Scatter(
            x=df_oof["volumeha_previsto"],
            y=df_oof["erro_pct"],
            mode="markers",
            name="Resíduos OOF",
            marker=dict(color=PLOTLY_COLORWAY[1], size=5, opacity=0.4),
            hovertemplate="Previsto: %{x:,.1f} m³/ha<br>Erro: %{y:+.1f}%<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_dash="dash", line_color=PALETTE["danger"], line_width=1.8)
    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        xaxis=dict(title="Volume Previsto OOF (m³/ha)"),
        yaxis=dict(title="Erro Relativo (%)"),
        margin=dict(l=48, r=16, t=38, b=42),
    )
    return fig


def build_fig_feature_importance(df_imp: pd.DataFrame) -> go.Figure:
    """Constrói barras horizontais do Top 15 por Permutation Importance."""
    top15 = df_imp.head(15).iloc[::-1].reset_index(drop=True)
    labels = [_FEATURE_LABELS.get(str(f), str(f)) for f in top15["feature"]]
    grupos = [
        "Climática (BR-DWGD)"
        if str(f) in _CLIMATE_FEATURES
        else ("Cadastral / Manejo" if str(f) in {"MG", "PROJETO", "ESPACAMENTO", "ROT", "CICLO"} else "Dendrométrica (IFC)")
        for f in top15["feature"]
    ]
    color_map = {
        "Dendrométrica (IFC)": PALETTE["accent"],
        "Climática (BR-DWGD)": PLOTLY_COLORWAY[1],
        "Cadastral / Manejo": PALETTE["neutral"],
    }

    fig = go.Figure()
    for grp_name in ["Dendrométrica (IFC)", "Climática (BR-DWGD)", "Cadastral / Manejo"]:
        mask = [g == grp_name for g in grupos]
        if not any(mask):
            continue
        sub = top15[mask]
        sub_labels = [lbl for lbl, m in zip(labels, mask) if m]
        fig.add_trace(
            go.Bar(
                x=sub["importance_mean"],
                y=sub_labels,
                error_x=dict(type="data", array=sub["importance_std"], visible=True),
                orientation="h",
                name=grp_name,
                marker_color=color_map[grp_name],
                hovertemplate="<b>%{y}</b><br>Importância: %{x:.2f} m³/ha<extra></extra>",
            )
        )

    apply_plotly_theme(fig)
    fig.update_layout(
        height=SLOT_HEIGHTS["md"],
        barmode="overlay",
        xaxis=dict(title="Queda no RMSE ao Permutar (m³/ha)"),
        yaxis=dict(title=None, categoryorder="array", categoryarray=labels),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(l=16, r=20, t=42, b=42),
    )
    return fig


def render(filters: GlobalFilters) -> None:
    """Renderiza o Dashboard 5 completo."""
    k = get_p5_kpis()
    model_name = fmt_model_name(str(k["model_id"]))

    render_page_header(
        breadcrumb="Ciência de Dados & Decisão / 05. Auditoria Científica (ML)",
        title="Auditoria Científica dos Modelos de Prognose (ML)",
        question=(
            "Qual a acurácia preditiva fora da amostra (5-fold GroupKFold por TALHAO) dos modelos "
            "de prognose e qual o ganho real de incorporar variáveis climáticas?"
        ),
        sources="ml_resultados_matriz.csv, modelo_campeao.json, importancia_variaveis_campeao.csv, Fato_Prognose (OOF)",
        grain="63 Configs (9 Modelos × 7 Cenários) • 3.262 Pares OOF Históricos • 25 Variáveis",
        page_num=5,
        sample_badge=f"{fmt_int(k['n_configs'])} configs · {fmt_int(k['n_oof'])} pares OOF",
    )

    render_active_filters_bar(filters, key_suffix="p5")
    render_scope_note(
        "<strong>Escopo dos filtros:</strong> O benchmark global (63 configurações sob 5-fold GroupKFold) "
        "<strong>ignora os filtros da sidebar</strong> por ser uma avaliação fixa fora da amostra. "
        "Os filtros globais atuam diretamente sobre a aba <strong>Aderência &amp; Resíduos (OOF)</strong>."
    )

    render_kpi_row(
        [
            KpiItem(
                label="RMSE% Campeão",
                value=fmt_pct(k["rmse_pct"], decimals=2),
                subtitle=f"{model_name} ({fmt_int(k['n_configs'])} configs)",
                delta=f"{fmt_delta(-float(k['ganho_clutter_pp']), decimals=2, suffix=' p.p. vs. Clutter')}",
                tone="positive",
            ),
            KpiItem(
                label="R² (GroupKFold)",
                value=fmt_num(k["r2"], decimals=4),
                subtitle=f"MAE = {fmt_num(k['mae'], decimals=2, suffix=' m³/ha')}",
            ),
            KpiItem(
                label="Viés Médio (MBE)",
                value=fmt_delta(k["mbe"], decimals=2, suffix=" m³/ha"),
                subtitle="Praticamente não-viesado",
            ),
            KpiItem(
                label="Ganho Climático",
                value=fmt_delta(-float(k["ganho_clima_pp"]), decimals=2, suffix=" p.p."),
                subtitle="Redução de RMSE% sobre modelo clássico",
                tone="positive",
            ),
        ]
    )

    df_mat = load_ml_matrix()
    c1, c2 = st.columns([1.3, 1.0])
    with c1:
        with st.container(border=True):
            render_chart_card_header(
                "Heatmap Benchmark: 9 Modelos × 7 Cenários de Atributos",
                subtitle="Avaliação fora da amostra via 5-fold GroupKFold agrupada por talhão.",
                badge="63 Configs",
            )
            metric_opt = st.segmented_control(
                "Métrica do heatmap",
                options=["rmse_rel_pct", "r2", "mae", "mbe"],
                default="rmse_rel_pct",
                format_func=lambda x: {
                    "rmse_rel_pct": "RMSE%",
                    "r2": "R²",
                    "mae": "MAE",
                    "mbe": "MBE",
                }[x],
                key="p5_heat_metric",
                label_visibility="collapsed",
            ) or "rmse_rel_pct"
            st.plotly_chart(build_fig_heatmap_benchmark(df_mat, metric=metric_opt), width="stretch")

    with c2:
        with st.container(border=True):
            render_chart_card_header(
                "Ganho Climático & Top Configurações",
                subtitle="Comparação entre cenário clássico, clima direto e calculadas FAO-56.",
                badge="Clima + ML",
            )
            tab_ganho, tab_top10 = st.tabs(["Comparativo Climático", "Top 10 Configurações"])
            with tab_ganho:
                st.plotly_chart(build_fig_ganho_climatico(df_mat), width="stretch")
            with tab_top10:
                top10 = df_mat.sort_values("rmse_rel_pct").head(10).copy()
                top10["Modelo"] = top10["model_id"].map(fmt_model_name)
                top10["Cenário"] = top10["scenario_id"].map(fmt_scenario_name)
                top10_v = top10[["Modelo", "Cenário", "rmse_rel_pct", "r2", "mae", "mbe"]].rename(
                    columns={
                        "rmse_rel_pct": "RMSE%",
                        "r2": "R²",
                        "mae": "MAE (m³/ha)",
                        "mbe": "MBE",
                    }
                )
                st.dataframe(
                    top10_v,
                    width="stretch",
                    hide_index=True,
                    height=SLOT_HEIGHTS["md"],
                    column_config={
                        "RMSE%": st.column_config.NumberColumn(format="%.2f%%"),
                        "R²": st.column_config.NumberColumn(format="%.4f"),
                        "MAE (m³/ha)": st.column_config.NumberColumn(format="%.2f"),
                        "MBE": st.column_config.NumberColumn(format="%+.2f"),
                    },
                )

    tab_oof, tab_imp = st.tabs(
        ["Aderência & Resíduos (OOF — Reativo aos Filtros)", "Importância das Variáveis (Top 15)"]
    )
    with tab_oof:
        df_oof = get_p5_oof_data(filters)
        if df_oof.empty:
            render_chart_empty("Nenhuma predição OOF encontrada para os filtros selecionados.")
        else:
            rmse_sub = float(np.sqrt(np.mean((df_oof["volumeha_previsto"] - df_oof["volumeha_real"]) ** 2)))
            mean_real = float(df_oof["volumeha_real"].mean())
            rmse_pct_sub = (rmse_sub / mean_real * 100.0) if mean_real > 0 else 0.0
            c3, c4 = st.columns(2)
            with c3:
                with st.container(border=True):
                    render_chart_card_header(
                        "Realizado × Previsto (OOF)",
                        subtitle=f"{fmt_int(len(df_oof))} pares no recorte · RMSE% local: {fmt_pct(rmse_pct_sub, decimals=2)}",
                        badge="OOF",
                    )
                    st.plotly_chart(build_fig_oof_scatter(df_oof), width="stretch")
            with c4:
                with st.container(border=True):
                    render_chart_card_header(
                        "Análise de Resíduos (Erro Relativo %)",
                        subtitle="Distribuição dos erros em relação à linha de referência zero.",
                        badge="Resíduos",
                    )
                    res_modo = st.segmented_control(
                        "Modo resíduos",
                        options=["scatter", "hist"],
                        default="scatter",
                        format_func=lambda x: "Resíduos × Previsto" if x == "scatter" else "Histograma (%)",
                        key="p5_res_modo",
                        label_visibility="collapsed",
                    ) or "scatter"
                    st.plotly_chart(build_fig_oof_residuos(df_oof, modo=res_modo), width="stretch")

    with tab_imp:
        with st.container(border=True):
            render_chart_card_header(
                "Permutation Importance (Top 15 Variáveis)",
                subtitle=f"Impacto no RMSE do modelo campeão ({model_name}) diferenciando blocos dendrométrico e climático.",
                badge="Interpretabilidade",
            )
            df_imp = load_feature_importance()
            st.plotly_chart(build_fig_feature_importance(df_imp), width="stretch")
