"""Protótipo — Dashboard 6: Planejamento Tático de Colheita & Simulador Climático."""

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
from dashboards.core.queries import get_p6_kpis


def render(filters: GlobalFilters) -> None:
    """Renderiza o esqueleto funcional do Dashboard 6."""
    render_page_header(
        tag="Dashboard 06 • Planejamento Tático (+12m)",
        title="Planejamento Tático de Colheita & Simulador Climático (+12 meses)",
        question=(
            "Quais talhões devem ser priorizados para colheita nos próximos 12 meses e qual a "
            "sensibilidade do estoque projetado a cenários extremos de seca ou chuva?"
        ),
        sources="Fato_Prognose (PROJECAO_FUTURA), Dim_Cenario_Prognose, Dim_Localizacao, Dim_Silvicultura",
        grain="Carteira Atual (1.812 parcelas) × 3 Regimes Climáticos (NORMAL, SECA_P10, CHUVOSO_P90)",
    )

    cenario = st.radio(
        "Regime Climático Simulado (+12 meses):",
        options=["NORMAL", "SECA_P10", "CHUVOSO_P90"],
        horizontal=True,
        key="p6_cenario_radio",
    )

    k = get_p6_kpis(filters, cenario)
    render_kpi_row(
        [
            KpiItem("Parcelas na Carteira", f"{k['n_parcelas']:,d}", f"Cenário ativo: {cenario}"),
            KpiItem("Estoque Atual Médio", f"{k['vol_atual_medio']:,.2f} m³/ha", "Última medição válida"),
            KpiItem("Estoque Projetado (+12m)", f"{k['vol_prev_medio']:,.2f} m³/ha", "Prognose modelo campeão"),
            KpiItem("Ganho Líquido Esperado", f"{k['ganho_medio']:+,.2f} m³/ha", "Incremento em 12 meses"),
            KpiItem("Corte Prioritário (ICA < IMA)", f"{k['pct_corte']:.1f}%", "Povoamentos pós-ponto de corte"),
        ]
    )

    st.markdown("<br>", unsafe_allow_html=True)
    render_prototype_notice(6)

    c1, c2 = st.columns([1.25, 1.0])
    with c1:
        render_prototype_slot(
            title="Matriz de Decisão Tática (Idade Alvo × Margem ICA − IMA)",
            chart_type="Plotly Quadrant Scatter colorido por prioridade_colheita",
            description=(
                "Posiciona cada parcela/talhão segundo idade_alvo e (ica_previsto − ima_previsto), "
                "separando visualmente Corte Prioritário, Janela de Maturação e Manter em Crescimento."
            ),
            min_height_px=300,
        )
    with c2:
        render_prototype_slot(
            title="Mapa Geográfico de Prioridade de Colheita (Virginópolis/MG)",
            chart_type="Plotly Scatter Mapbox por Talhão/Projeto",
            description=(
                "Localização dos talhões com maior volume projetado e urgência de corte sob o "
                "regime climático selecionado."
            ),
            min_height_px=300,
        )

    c3, c4 = st.columns([1.0, 1.3])
    with c3:
        render_prototype_slot(
            title="Simulador Comparativo: NORMAL × SECA_P10 × CHUVOSO_P90",
            chart_type="Plotly Grouped Bar / Delta Chart",
            description=(
                "Compara lado a lado o volume projetado médio e a redistribuição das classes de "
                "prioridade entre os 3 cenários climáticos."
            ),
            min_height_px=240,
        )
    with c4:
        render_prototype_slot(
            title="Plano Operacional de Colheita (Tabela Ranqueada por Talhão)",
            chart_type="Dataframe Interativo + Download CSV",
            description=(
                "Lista ordenada por prioridade_colheita e volume projetado com Projeto, Talhão, MG, "
                "Idade Alvo, Volume Atual, Volume Previsto, ICA/IMA Previstos."
            ),
            min_height_px=240,
        )
