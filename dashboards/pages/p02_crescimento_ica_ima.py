"""Protótipo — Dashboard 2: Dinâmica de Crescimento e Ponto Técnico de Corte."""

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
from dashboards.core.queries import get_p2_kpis


def render(filters: GlobalFilters) -> None:
    """Renderiza o esqueleto funcional do Dashboard 2."""
    render_page_header(
        tag="Dashboard 02 • Crescimento (ICA × IMA)",
        title="Dinâmica de Crescimento e Ponto Técnico de Corte (ICA × IMA)",
        question=(
            "Em que idade biológica ocorre o cruzamento técnico entre ICA e IMA (ponto ótimo de corte) "
            "e como essa curva varia por material genético, espaçamento, rotação e ciclo?"
        ),
        sources="Fato_Crescimento_Parcela, vw_curvas_ica_ima, Dim_Idade, Dim_Silvicultura",
        grain="Transições t1 → t2 (3.262 pares) • Idade Biológica (Anos/Meses) • MG / Espaçamento / ROT",
    )

    k = get_p2_kpis(filters)
    render_kpi_row(
        [
            KpiItem("IMA Médio (t₂)", f"{k['ima_medio']:,.2f} m³/ha/ano", "Incremento Médio Anual"),
            KpiItem("ICA Médio (t₁→t₂)", f"{k['ica_medio']:,.2f} m³/ha/ano", "Incremento Corrente Anual"),
            KpiItem("Cruzamento Técnico", str(k["cruzamento"]), "Ponto estimado ICA = IMA"),
            KpiItem("Pares Pós-Pico", f"{k['pct_pos_pico']:.1f}%", "Transições com ICA < IMA"),
            KpiItem("Transições Válidas", f"{k['n_pares']:,d}", "Intervalo 6–24 meses"),
        ]
    )

    st.markdown("<br>", unsafe_allow_html=True)
    render_prototype_notice(2)

    c1, c2 = st.columns([1.4, 1.0])
    with c1:
        render_prototype_slot(
            title="Curvas Clássicas ICA × IMA por Idade Biológica",
            chart_type="Plotly Dual-Line + Anotação do Ponto de Cruzamento",
            description=(
                "Evolução de ICA e IMA dos 2 aos 9+ anos (vw_curvas_ica_ima), destacando a janela "
                "técnica de corte (~7 anos / 84 meses no agregado global) e curva de Volume Médio/ha."
            ),
            min_height_px=310,
        )
    with c2:
        render_prototype_slot(
            title="Comparativo por Material Genético (MG) e Espaçamento",
            chart_type="Plotly Multi-Line / Faceted Comparison",
            description=(
                "Seletor para comparar lado a lado até 5 clones (MG) ou diferentes espaçamentos "
                "de plantio quanto ao pico de IMA e velocidade de queda do ICA."
            ),
            min_height_px=310,
        )

    render_prototype_slot(
        title="Comparativo Estrutural: 1ª Rotação (Alto Fuste) vs. 2ª Rotação (Talhadia) e Ciclos",
        chart_type="Plotly Grouped Box/Violin + Tabela por Classe de Idade",
        description=(
            "Distribuição de ICA, IMA e Volume/ha entre ROT=1 e ROT=2 por faixa etária, "
            "com tabela resumo auditável."
        ),
        min_height_px=230,
    )
