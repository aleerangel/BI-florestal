"""Componentes reutilizáveis de interface do Design System para os 6 dashboards."""

from __future__ import annotations

import html
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

import streamlit as st

from dashboards.core.filters import GlobalFilters, get_active_filter_chips, reset_filters
from dashboards.core.formatting import (
    fmt_delta,
    fmt_int,
    fmt_model_name,
    fmt_num,
    fmt_pct,
    fmt_scenario_name,
)
from dashboards.core.theme import SLOT_HEIGHTS

__all__ = [
    "KpiItem",
    "fmt_delta",
    "fmt_int",
    "fmt_model_name",
    "fmt_num",
    "fmt_pct",
    "fmt_scenario_name",
    "render_active_filters_bar",
    "render_chart_card_header",
    "render_chart_empty",
    "render_chart_slot",
    "render_empty_state",
    "render_kpi_row",
    "render_page_header",
    "render_scope_note",
]


@dataclass(frozen=True)
class KpiItem:
    """Representa um cartão de indicador (KPI) com hierarquia semântica."""

    label: str
    value: str
    subtitle: str
    delta: str | None = None
    tone: Literal["neutral", "positive", "warning", "danger"] = "neutral"
    scope_tag: str | None = None


def render_page_header(
    *,
    breadcrumb: str,
    title: str,
    question: str,
    sources: str,
    grain: str,
    page_num: int,
    sample_badge: str | None = None,
    show_proto_tag: bool = False,
) -> None:
    """Renderiza cabeçalho compacto (~72-90px) com popover de linhagem técnica."""
    _ = page_num
    col_head, col_pop = st.columns([1.0, 0.24], vertical_alignment="top")
    with col_head:
        proto_html = (
            f'<span class="bi-proto-tag">Protótipo · {page_num}/6</span>'
            if show_proto_tag
            else ""
        )
        badge_html = (
            f'<span class="bi-sample-badge">{html.escape(sample_badge)}</span>'
            if sample_badge
            else ""
        )
        st.markdown(
            f'<div class="bi-header-wrap">'
            f'<div class="bi-breadcrumb-row">'
            f'<span class="bi-breadcrumb">{html.escape(breadcrumb)}</span>'
            f'{proto_html}{badge_html}'
            f'</div>'
            f'<h1 class="bi-page-title">{html.escape(title)}</h1>'
            f'<p class="bi-page-subtitle">{html.escape(question)}</p>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with col_pop:
        with st.popover("Linhagem & Fontes", icon=":material/database:", width="stretch"):
            st.markdown("**Fontes no Data Warehouse**")
            st.caption(sources)
            st.markdown("**Grão & Agregação**")
            st.caption(grain)
            st.divider()
            st.caption(
                "Conexão: `dw/bi_florestal.duckdb` (`read_only=True`). "
                "Indicadores e visualizações reativos aos filtros globais."
            )


def render_active_filters_bar(
    filters: GlobalFilters,
    *,
    key_suffix: str,
) -> None:
    """Renderiza barra compacta de filtros ativos (chips) com ação de limpeza."""
    chips = get_active_filter_chips(filters)
    if not chips:
        st.markdown(
            """
            <div class="bi-filter-bar">
                <span class="bi-filter-bar-label">Recorte ativo:</span>
                <span class="bi-filter-none">Base completa (nenhum filtro restritivo aplicado)</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    chips_html = "".join(
        f'<span class="bi-filter-chip"><strong>{html.escape(k)}:</strong> {html.escape(v)}</span>'
        for k, v in chips
    )
    col_chips, col_clear = st.columns([1.0, 0.16], vertical_alignment="center")
    with col_chips:
        st.markdown(
            f"""
            <div class="bi-filter-bar">
                <span class="bi-filter-bar-label">Filtros ativos:</span>
                {chips_html}
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_clear:
        st.button(
            "Limpar filtros",
            key=f"clear_filters_{key_suffix}",
            on_click=reset_filters,
            icon=":material/close:",
            width="stretch",
        )


def render_scope_note(text: str, *, warning: bool = False) -> None:
    """Exibe nota discreta de escopo de filtros ou nota metodológica."""
    cls = "bi-scope-note is-warning" if warning else "bi-scope-note"
    st.markdown(f'<div class="{cls}">{text}</div>', unsafe_allow_html=True)


def render_kpi_row(items: list[KpiItem]) -> None:
    """Renderiza linha de KPI Cards (padrão 4 colunas) com delta semântico opcional."""
    cols = st.columns(len(items))
    for col, item in zip(cols, items):
        scope_html = (
            f'<span class="bi-kpi-scope">{html.escape(item.scope_tag)}</span>'
            if item.scope_tag
            else ""
        )
        delta_html = (
            f'<span class="bi-kpi-delta tone-{item.tone}">{html.escape(item.delta)}</span>'
            if item.delta
            else ""
        )
        val_tone_cls = (
            f" tone-{item.tone}"
            if (not item.delta and item.tone != "neutral")
            else ""
        )
        with col:
            st.markdown(
                f'<div class="bi-kpi-card">'
                f'<div class="bi-kpi-top">'
                f'<span class="bi-kpi-label">{html.escape(item.label)}</span>'
                f'{scope_html}'
                f'</div>'
                f'<div class="bi-kpi-value-row">'
                f'<span class="bi-kpi-value{val_tone_cls}">{html.escape(item.value)}</span>'
                f'{delta_html}'
                f'</div>'
                f'<div class="bi-kpi-sub">{html.escape(item.subtitle)}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )


def render_empty_state(
    title: str = "Nenhum registro encontrado para o recorte selecionado",
    description: str = (
        "A combinação atual de filtros não possui observações no Data Warehouse. "
        "Ajuste os critérios na barra lateral ou restaure os filtros padrão."
    ),
    on_reset: Callable[[], None] | None = None,
    *,
    key: str = "empty_state_reset",
) -> None:
    """Renderiza estado vazio padronizado com botão direto de reset."""
    st.markdown(
        f"""
        <div class="bi-empty-state">
            <div class="bi-empty-title">{html.escape(title)}</div>
            <p class="bi-empty-desc">{html.escape(description)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _, col_btn, _ = st.columns([1.2, 0.8, 1.2])
    with col_btn:
        st.button(
            "Resetar filtros",
            key=key,
            type="primary",
            icon=":material/restart_alt:",
            on_click=on_reset or reset_filters,
            width="stretch",
        )


def render_chart_card_header(
    title: str,
    *,
    subtitle: str | None = None,
    badge: str | None = None,
) -> None:
    """Renderiza cabeçalho padronizado dentro de um card de gráfico ou tabela."""
    badge_html = (
        f'<span class="bi-slot-type">{html.escape(badge)}</span>' if badge else ""
    )
    sub_html = (
        f'<div class="bi-kpi-sub" style="margin-top:2px;margin-bottom:6px;">{html.escape(subtitle)}</div>'
        if subtitle
        else ""
    )
    st.markdown(
        f'<div class="bi-slot-head" style="margin-bottom:6px;">'
        f'<div class="bi-slot-title">{html.escape(title)}</div>'
        f'{badge_html}'
        f'</div>'
        f'{sub_html}',
        unsafe_allow_html=True,
    )


def render_chart_empty(message: str = "Sem dados suficientes para exibir esta visualização no recorte atual.") -> None:
    """Renderiza mensagem discreta quando um gráfico/tabela não tem registros."""
    st.info(message, icon=":material/info:")


def render_chart_slot(
    *,
    title: str,
    chart_type: str,
    description: str,
    height: Literal["sm", "md", "lg"] = "md",
    slot_id: str | None = None,
) -> None:
    """Renderiza container estrutural com contrato claro de altura e tipo de gráfico."""
    height_px = SLOT_HEIGHTS[height]
    tier_label = f"{height} · {height_px}px"
    meta_text = f"Contrato: {slot_id} · height={height_px}px" if slot_id else f"height={height_px}px"
    st.markdown(
        f"""
        <div class="bi-slot-card" style="min-height: {height_px}px;">
            <div class="bi-slot-head">
                <div class="bi-slot-title">{html.escape(title)}</div>
                <div class="bi-slot-badges">
                    <span class="bi-slot-type">{html.escape(chart_type)}</span>
                    <span class="bi-slot-tier">{html.escape(tier_label)}</span>
                </div>
            </div>
            <div class="bi-slot-body">
                <p class="bi-slot-desc">{html.escape(description)}</p>
                <div class="bi-slot-meta">{html.escape(meta_text)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
