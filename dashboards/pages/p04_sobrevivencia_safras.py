"""Protótipo — Dashboard 4: Sobrevivência, Mortalidade, Qualidade de Fuste e Safras."""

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
from dashboards.core.queries import get_p4_kpis


def render(filters: GlobalFilters) -> None:
    """Renderiza o esqueleto funcional do Dashboard 4."""
    render_page_header(
        tag="Dashboard 04 • Sobrevivência & Safras",
        title="Sobrevivência, Mortalidade, Qualidade de Fuste e Safras",
        question=(
            "Como evoluem a densidade de árvores (nha), a sobrevivência entre safras na mesma "
            "idade biológica e o perfil qualitativo/sanitário dos fustes?"
        ),
        sources="Fato_Inventario_Parcela, Fato_Inventario_Fuste, Dim_Localizacao (Ano_Plantio), Dim_Fuste",
        grain="Fuste (Códigos N/F/M/D/B/Q) → Parcela (nha) → Safra (Ano_Plantio) → Rotação",
    )

    k = get_p4_kpis(filters)
    diff_rot = k["sobrev_rot1"] - k["sobrev_rot2"]
    render_kpi_row(
        [
            KpiItem("Sobrevivência Média", f"{k['sobrev_media']:.2f}%", "Por cova (Fato_Inventario_Parcela)"),
            KpiItem("Densidade Média (nha)", f"{k['nha_medio']:,d} árv/ha", "Fustes vivos por hectare"),
            KpiItem("Fustes Normais + Dom.", f"{k['pct_nd']:.1f}%", "Códigos N + D no inventário"),
            KpiItem("Perdas (F + M + Q)", f"{k['pct_perdas']:.1f}%", "Falhas, mortas e quebradas"),
            KpiItem("1ª vs 2ª Rotação", f"{k['sobrev_rot1']:.1f}% vs {k['sobrev_rot2']:.1f}%", f"Diferencial: {diff_rot:+.1f} p.p."),
        ]
    )

    st.markdown("<br>", unsafe_allow_html=True)
    render_prototype_notice(4)

    c1, c2 = st.columns([1.2, 1.0])
    with c1:
        render_prototype_slot(
            title="Curva de Mortalidade: Redução de nha e Sobrevivência por Idade Biológica",
            chart_type="Plotly Line + Faixa Interquartil (ROT=1 vs ROT=2)",
            description=(
                "Evolução de árvores/ha (nha) e taxa de sobrevivência dos 12 aos 108+ meses, "
                "comparando Alto Fuste (1ª Rotação) e Talhadia/Brotação (2ª Rotação)."
            ),
            min_height_px=290,
        )
    with c2:
        render_prototype_slot(
            title="Perfil de Qualidade e Sanidade dos Fustes (N, D, F, M, Q, B)",
            chart_type="Plotly Stacked Bar / Sunburst por Rotação e Projeto",
            description=(
                "Distribuição percentual dos códigos de fuste (Normal, Dominante, Falha, Morta, "
                "Quebrada, Bifurcada) em nível de parcela e fuste."
            ),
            min_height_px=290,
        )

    render_prototype_slot(
        title="Comparação de Produtividade e Sobrevivência entre Safras (Ano_Plantio) na Mesma Idade Biológica",
        chart_type="Plotly Cohort Heatmap / Grouped Bar (36, 60 e 72 meses)",
        description=(
            "Isola o efeito climático da safra do efeito da idade biológica, comparando talhões "
            "plantados em anos distintos quando atingem exatamente 36, 60 e 72 meses."
        ),
        min_height_px=240,
    )
