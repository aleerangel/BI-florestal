"""Protótipo — Dashboard 1: Visão Executiva e Geográfica de Estoque Madeireiro."""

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
from dashboards.core.queries import get_p1_kpis


def render(filters: GlobalFilters) -> None:
    """Renderiza o esqueleto funcional do Dashboard 1."""
    render_page_header(
        tag="Dashboard 01 • Estoque & Geografia",
        title="Visão Executiva e Geográfica de Estoque Madeireiro",
        question=(
            "Qual é o estoque comercial disponível (volume/ha e área basal) e como ele se "
            "distribui espacialmente e diametricamente entre projetos, talhões e materiais genéticos?"
        ),
        sources="Fato_Inventario_Parcela, Fato_Inventario_Fuste, Dim_Localizacao, Dim_Silvicultura, Dim_Idade",
        grain="Global → Projeto (95) → Talhão (897) → Parcela (5.135) → Fuste (180.278)",
    )

    k = get_p1_kpis(filters)
    render_kpi_row(
        [
            KpiItem("Volume Médio/ha", f"{k['volumeha_medio']:,.2f} m³/ha", "Expansão por área basal"),
            KpiItem("Área Basal Média", f"{k['ba_ha_medio']:,.2f} m²/ha", "Parcelas inventariadas"),
            KpiItem("Altura Dominante (hd)", f"{k['hd_medio']:,.2f} m", "Média do estrato dominante"),
            KpiItem("Medições / Talhões", f"{k['n_parcelas']:,d}", f"{k['n_talhoes']:,d} talhões • {k['n_projetos']} projetos"),
            KpiItem("Fustes Vivos", f"{k['n_fustes_vivos']:,d}", "Somatório no recorte"),
        ]
    )

    st.markdown("<br>", unsafe_allow_html=True)
    render_prototype_notice(1)

    c1, c2 = st.columns([1.35, 1.0])
    with c1:
        render_prototype_slot(
            title="Mapa Geográfico Interativo — Virginópolis/MG",
            chart_type="Plotly Scatter Mapbox (Lat/Lon)",
            description=(
                "Distribuição espacial dos 95 projetos em Dim_Localizacao. "
                "Cor = Volume/ha ou IMA médio; tamanho da bolha = número de parcelas; "
                "tooltip com Projeto, Ano_Plantio, MG predominante e Volume/ha."
            ),
            min_height_px=310,
        )
    with c2:
        render_prototype_slot(
            title="Ranking Comparativo por Projeto e Material Genético (MG)",
            chart_type="Plotly Bar Horizontal + Filtro Top N",
            description=(
                "Comparação categórica de Volume Médio/ha e Área Basal entre os principais "
                "materiais genéticos (ex.: 212C99, 046C98, CNB001, 074C83) e projetos."
            ),
            min_height_px=310,
        )

    c3, c4 = st.columns([1.0, 1.2])
    with c3:
        render_prototype_slot(
            title="Distribuição Diamétrica (DAP) & Relação Hipsométrica",
            chart_type="Plotly Histogram + Scatter (Fato_Inventario_Fuste)",
            description=(
                "Análise em grão de fuste individual (180.278 registros): distribuição de DAP (cm) "
                "por classe diamétrica e dispersão DAP × AltObs para o talhão/parcela selecionado."
            ),
            min_height_px=250,
        )
    with c4:
        render_prototype_slot(
            title="Drill-down Hierárquico: Projeto → Talhão → Parcela",
            chart_type="Seletores em Cascata + Tabela Analítica Exportável",
            description=(
                "Navegação hierárquica para inspecionar talhões específicos, comparar ciclos/rotações "
                "e baixar os dados agregados em CSV."
            ),
            min_height_px=250,
        )
