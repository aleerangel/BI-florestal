"""Componentes reutilizáveis de interface para os 6 dashboards."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st


@dataclass(frozen=True)
class KpiItem:
    """Representa um cartão de indicador (KPI) no cabeçalho do painel."""

    label: str
    value: str
    subtitle: str


def render_page_header(
    tag: str,
    title: str,
    question: str,
    sources: str,
    grain: str,
) -> None:
    """Renderiza título, tag do painel e banner com pergunta de negócio e grão."""
    st.markdown(f'<span class="bi-header-tag">{tag}</span>', unsafe_allow_html=True)
    st.title(title)
    st.markdown(
        f"""
        <div class="bi-question-banner">
            <div class="bi-question-title">Pergunta de Negócio</div>
            <p class="bi-question-text">{question}</p>
            <div class="bi-meta-row">
                <strong>Fontes DW:</strong> {sources} &nbsp;|&nbsp;
                <strong>Níveis de Agregação:</strong> {grain}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(items: list[KpiItem]) -> None:
    """Renderiza uma linha responsiva de KPI Cards estilizados."""
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        with col:
            st.markdown(
                f"""
                <div class="bi-kpi-card">
                    <div class="bi-kpi-label">{item.label}</div>
                    <div class="bi-kpi-value">{item.value}</div>
                    <div class="bi-kpi-sub">{item.subtitle}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_prototype_notice(page_num: int) -> None:
    """Exibe aviso de modo protótipo indicando o fluxo de aprovação incremental."""
    st.info(
        f"**Protótipo Estrutural (Dashboard {page_num}/6):** "
        "Os KPIs acima já estão conectados ao `dw/bi_florestal.duckdb` (`read_only=True`) e reagem aos filtros globais. "
        "Os blocos tracejados abaixo representam a disposição planejada dos gráficos Plotly finais para sua aprovação de layout.",
        icon="📐",
    )


def render_prototype_slot(
    title: str,
    chart_type: str,
    description: str,
    min_height_px: int = 230,
) -> None:
    """Renderiza um container wireframe demarcando o espaço do gráfico final."""
    st.markdown(
        f"""
        <div class="bi-slot-card" style="min-height: {min_height_px}px;">
            <div>
                <span class="bi-slot-badge">{chart_type}</span>
                <div class="bi-slot-title">{title}</div>
                <div class="bi-slot-desc">{description}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
