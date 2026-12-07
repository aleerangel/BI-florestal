"""Protótipo — Dashboard 3: Monitoramento Agroclimático e Resiliência Hídrica."""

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
from dashboards.core.queries import get_p3_kpis


def render(filters: GlobalFilters) -> None:
    """Renderiza o esqueleto funcional do Dashboard 3."""
    render_page_header(
        tag="Dashboard 03 • Clima (BR-DWGD)",
        title="Monitoramento Agroclimático e Resiliência Hídrica (2006–2012)",
        question=(
            "Como os eventos de déficit hídrico severo (2007, 2010 e 2012) e o estresse "
            "térmico/VPD afetaram o incremento volumétrico (ICA) dos povoamentos?"
        ),
        sources="Fato_Clima (7.980 reg.), vw_clima_anual_projeto, Fato_Crescimento_Parcela",
        grain="Mensal / Anual (2006–2012) → Projeto (95) → Intervalo exato [t1, t2]",
    )

    k = get_p3_kpis(filters)
    render_kpi_row(
        [
            KpiItem("Precipitação Anual", f"{k['pr_anual_media']:,.1f} mm", "Média entre projetos (BR-DWGD)"),
            KpiItem("Evapotranspiração (ET)", f"{k['et_anual_media']:,.1f} mm", "Demanda atmosférica anual"),
            KpiItem("Balanço Hídrico Médio", f"{k['balanco_medio']:+,.1f} mm", "Saldo pr − ET anual"),
            KpiItem("Anos em Seca Severa", f"{k['anos_seca']}", "Saldo médio < -200 mm"),
            KpiItem("VPD Médio (t₁→t₂)", f"{k['vpd_medio']:.3f} kPa", "Déficit de pressão de vapor"),
        ]
    )

    st.markdown("<br>", unsafe_allow_html=True)
    render_prototype_notice(3)

    render_prototype_slot(
        title="Série Temporal 2006–2012: Precipitação (pr), Evapotranspiração (ET) e Balanço Hídrico",
        chart_type="Plotly Combo (Barras Divergentes pr−ET + Linhas pr/ET + Sazonalidade Mensal)",
        description=(
            "Visão anual e mensal (com toggle de granularidade) destacando visualmente as secas "
            "de 2007 (-552 mm), 2010 (-293 mm) e 2012 (-328 mm)."
        ),
        min_height_px=280,
    )

    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        render_prototype_slot(
            title="Resposta Fisiológica: Balanço Hídrico & VPD vs. Incremento (ICA)",
            chart_type="Plotly Dual-Axis Temporal + Scatter com Tendência",
            description=(
                "Cruzamento direto entre o balanço hídrico acumulado no intervalo [t1, t2] e o "
                "ICA médio observado (evidenciando a queda após 2007 e o vale de 2010–2011)."
            ),
            min_height_px=270,
        )
    with c2:
        render_prototype_slot(
            title="Mapa Espacial de Aridez e Regime Térmico por Projeto",
            chart_type="Plotly Scatter Mapbox (vw_clima_anual_projeto)",
            description=(
                "Variação espacial de saldo hídrico, Tmax e radiação solar (Rs) entre os 95 "
                "projetos da região de Virginópolis/MG."
            ),
            min_height_px=270,
        )
