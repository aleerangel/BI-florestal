"""Protótipo — Dashboard 5: Auditoria Científica dos Modelos de Prognose (ML)."""

from __future__ import annotations

import streamlit as st

from dashboards.core.components import (
    KpiItem,
    render_kpi_row,
    render_page_header,
    render_prototype_notice,
    render_prototype_slot,
)
from dashboards.core.filters import GlobalFilters
from dashboards.core.queries import get_p5_kpis


def render(filters: GlobalFilters) -> None:
    """Renderiza o esqueleto funcional do Dashboard 5."""
    _ = filters  # Auditoria global do benchmark; filtros locais serão aplicados na aba OOF.
    render_page_header(
        tag="Dashboard 05 • Auditoria ML (GroupKFold)",
        title="Auditoria Científica dos Modelos de Prognose (ML)",
        question=(
            "Qual a acurácia preditiva fora da amostra (5-fold GroupKFold por TALHAO) dos modelos "
            "de prognose e qual o ganho real de incorporar variáveis climáticas?"
        ),
        sources="ml_resultados_matriz.csv, modelo_campeao.json, importancia_variaveis_campeao.csv, Fato_Prognose (OOF)",
        grain="63 Configs (9 Modelos × 7 Cenários) • 3.262 Pares OOF Históricos • 25 Variáveis",
    )

    k = get_p5_kpis()
    render_kpi_row(
        [
            KpiItem("RMSE% Campeão", f"{k['rmse_pct']:.2f}%", f"{k['model_id']} ({k['n_configs']} configs)"),
            KpiItem("R² (GroupKFold)", f"{k['r2']:.4f}", f"MAE = {k['mae']:.2f} m³/ha"),
            KpiItem("Viés Médio (MBE)", f"{k['mbe']:+.2f} m³/ha", "Praticamente não-viesado"),
            KpiItem("Ganho vs. Clutter", f"-{k['ganho_clutter_pp']:.2f} p.p.", "Redução de RMSE% sobre clássico"),
            KpiItem("Ganho Climático", f"-{k['ganho_clima_pp']:.2f} p.p.", f"Base OOF: {k['n_oof']:,d} pares"),
        ]
    )

    st.markdown("<br>", unsafe_allow_html=True)
    render_prototype_notice(5)

    c1, c2 = st.columns([1.35, 1.0])
    with c1:
        render_prototype_slot(
            title="Heatmap Benchmark: 9 Modelos × 7 Cenários de Atributos",
            chart_type="Plotly Annotated Heatmap + Seletor de Métrica (RMSE%, R², MAE, MBE)",
            description=(
                "Matriz completa das 63 configurações avaliadas sob 5-fold GroupKFold por talhão, "
                "permitindo inspecionar o desempenho de modelos lineares, kernels, MLP e ensembles."
            ),
            min_height_px=300,
        )
    with c2:
        render_prototype_slot(
            title="Ganho Climático & Top Configurações",
            chart_type="Plotly Grouped Bar + Tabela Top 10",
            description=(
                "Comparação direta entre cenário Florestal Clássico, Florestal + Clima Direto "
                "e Calculadas FAO-56, além da referência biométrica de Clutter."
            ),
            min_height_px=300,
        )

    c3, c4, c5 = st.columns(3)
    with c3:
        render_prototype_slot(
            title="Realizado × Previsto (OOF)",
            chart_type="Plotly Scatter + Linha 1:1",
            description="Aderência dos 3.262 pares OOF históricos (Fato_Prognose) com filtro opcional por talhão/MG.",
            min_height_px=240,
        )
    with c4:
        render_prototype_slot(
            title="Análise de Resíduos (erro_pct)",
            chart_type="Plotly Residual Plot + Histograma",
            description="Distribuição dos erros relativos (%) por classe de volume e idade alvo.",
            min_height_px=240,
        )
    with c5:
        render_prototype_slot(
            title="Permutation Importance (Top 15)",
            chart_type="Plotly Horizontal Bar + Erro Padrão",
            description="Destaca o peso dendrométrico (volumeha1, ba1) e climático (et_acum, rs_media, u2_media).",
            min_height_px=240,
        )
