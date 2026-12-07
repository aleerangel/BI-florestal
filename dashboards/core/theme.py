"""Design System 'Estação Cartográfica de Precisão' para Streamlit e Plotly."""

from __future__ import annotations

from typing import Literal

import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "bg": "#F6F7F5",
    "surface": "#FFFFFF",
    "sidebar": "#EFF1EE",
    "border": "#D8DDD8",
    "grid": "#E6EAE6",
    "text": "#16201A",
    "muted": "#526058",
    "accent": "#0F5132",
    "positive": "#1E6F4E",
    "warning": "#B45309",
    "danger": "#B91C1C",
    "neutral": "#526058",
}

PLOTLY_COLORWAY = [
    "#0F5132",
    "#2563EB",
    "#C26D1F",
    "#0E7490",
    "#B91C1C",
    "#6D28D9",
    "#4B5563",
]

SLOT_HEIGHTS: dict[Literal["sm", "md", "lg"], int] = {
    "sm": 260,
    "md": 340,
    "lg": 440,
}

FONT_UI = "'IBM Plex Sans', system-ui, -apple-system, sans-serif"
FONT_MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace"


def inject_global_css() -> None:
    """Injeta CSS global do Design System no Streamlit."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');

        :root {{
            --bg-canvas: {PALETTE["bg"]};
            --bg-surface: {PALETTE["surface"]};
            --bg-sidebar: {PALETTE["sidebar"]};
            --border-default: {PALETTE["border"]};
            --border-grid: {PALETTE["grid"]};
            --text-primary: {PALETTE["text"]};
            --text-muted: {PALETTE["muted"]};
            --accent-primary: {PALETTE["accent"]};
            --sem-positive: {PALETTE["positive"]};
            --sem-warning: {PALETTE["warning"]};
            --sem-danger: {PALETTE["danger"]};
            --sem-neutral: {PALETTE["neutral"]};
            --radius-sm: 4px;
            --radius-md: 8px;
            --radius-pill: 999px;
        }}

        html, body, .stApp, [class*="css"] {{
            font-family: {FONT_UI};
            color: var(--text-primary);
        }}

        .stApp {{
            background-color: var(--bg-canvas);
        }}

        .main .block-container {{
            padding-top: 1.15rem;
            padding-bottom: 2rem;
            max-width: 1440px;
        }}

        section[data-testid="stSidebar"] {{
            background-color: var(--bg-sidebar);
            border-right: 1px solid var(--border-default);
        }}

        section[data-testid="stSidebar"] .block-container {{
            padding-top: 1rem;
        }}

        /* Tipografia tabular para números e metadados */
        .bi-tabular, table, td, th, [data-testid="stMetricValue"] {{
            font-variant-numeric: tabular-nums;
        }}

        .bi-mono {{
            font-family: {FONT_MONO};
            font-variant-numeric: tabular-nums;
        }}

        /* Marca da sidebar */
        .bi-brand {{
            padding-bottom: 0.65rem;
            margin-bottom: 0.75rem;
            border-bottom: 1px solid var(--border-default);
        }}
        .bi-brand-title {{
            font-size: 0.98rem;
            font-weight: 700;
            color: var(--text-primary);
            letter-spacing: -0.01em;
            margin: 0;
        }}
        .bi-brand-sub {{
            font-size: 0.74rem;
            color: var(--text-muted);
            margin-top: 2px;
        }}

        /* Cabeçalho compacto acima da dobra */
        .bi-header-wrap {{
            padding-bottom: 0.5rem;
        }}
        .bi-breadcrumb-row {{
            display: flex;
            align-items: center;
            gap: 8px;
            flex-wrap: wrap;
            margin-bottom: 4px;
        }}
        .bi-breadcrumb {{
            font-size: 0.74rem;
            font-weight: 600;
            color: var(--text-muted);
            letter-spacing: 0.02em;
        }}
        .bi-proto-tag {{
            font-family: {FONT_MONO};
            font-size: 0.68rem;
            font-weight: 500;
            color: var(--text-muted);
            background: var(--bg-sidebar);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-sm);
            padding: 1px 6px;
        }}
        .bi-sample-badge {{
            font-family: {FONT_MONO};
            font-size: 0.70rem;
            color: var(--text-muted);
            background: var(--bg-surface);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-sm);
            padding: 1px 7px;
        }}
        h1.bi-page-title {{
            font-size: 1.52rem;
            font-weight: 700;
            line-height: 1.2;
            letter-spacing: -0.015em;
            color: var(--text-primary);
            margin: 0 0 3px 0;
        }}
        .bi-page-subtitle {{
            font-size: 0.88rem;
            line-height: 1.38;
            color: var(--text-muted);
            margin: 0;
        }}

        /* Barra de filtros ativos */
        .bi-filter-bar {{
            display: flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 6px;
            background: var(--bg-surface);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-md);
            padding: 6px 10px;
            margin-bottom: 0.65rem;
        }}
        .bi-filter-bar-label {{
            font-size: 0.73rem;
            font-weight: 600;
            color: var(--text-muted);
            margin-right: 2px;
        }}
        .bi-filter-chip {{
            display: inline-flex;
            align-items: center;
            gap: 4px;
            font-size: 0.74rem;
            color: var(--text-primary);
            background: var(--bg-sidebar);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-pill);
            padding: 2px 9px;
            font-variant-numeric: tabular-nums;
        }}
        .bi-filter-chip strong {{
            color: var(--text-muted);
            font-weight: 600;
        }}
        .bi-filter-none {{
            font-size: 0.76rem;
            color: var(--text-muted);
        }}

        /* Notas de escopo discretas */
        .bi-scope-note {{
            background: var(--bg-surface);
            border: 1px solid var(--border-default);
            border-left: 3px solid var(--accent-primary);
            border-radius: var(--radius-sm);
            padding: 7px 11px;
            font-size: 0.79rem;
            color: var(--text-muted);
            line-height: 1.4;
            margin-bottom: 0.65rem;
        }}
        .bi-scope-note strong {{
            color: var(--text-primary);
        }}
        .bi-scope-note.is-warning {{
            border-left-color: var(--sem-warning);
        }}

        /* KPI Cards */
        .bi-kpi-card {{
            background-color: var(--bg-surface);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-md);
            padding: 11px 14px;
            height: 100%;
            margin-bottom: 0.65rem;
        }}
        .bi-kpi-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 6px;
            margin-bottom: 4px;
        }}
        .bi-kpi-label {{
            font-size: 0.73rem;
            font-weight: 600;
            color: var(--text-muted);
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .bi-kpi-scope {{
            font-family: {FONT_MONO};
            font-size: 0.64rem;
            color: var(--text-muted);
            background: var(--bg-sidebar);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-sm);
            padding: 1px 5px;
            white-space: nowrap;
        }}
        .bi-kpi-value-row {{
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .bi-kpi-value {{
            font-size: 1.42rem;
            font-weight: 700;
            color: var(--text-primary);
            line-height: 1.15;
            font-variant-numeric: tabular-nums;
        }}
        .bi-kpi-value.tone-positive {{
            color: var(--sem-positive);
        }}
        .bi-kpi-value.tone-warning {{
            color: var(--sem-warning);
        }}
        .bi-kpi-value.tone-danger {{
            color: var(--sem-danger);
        }}
        .bi-kpi-delta {{
            font-size: 0.74rem;
            font-weight: 600;
            font-variant-numeric: tabular-nums;
            padding: 1px 6px;
            border-radius: var(--radius-sm);
            border: 1px solid transparent;
        }}
        .bi-kpi-delta.tone-positive {{
            color: var(--sem-positive);
            background: #ECFDF5;
            border-color: #A7F3D0;
        }}
        .bi-kpi-delta.tone-warning {{
            color: var(--sem-warning);
            background: #FFFBEB;
            border-color: #FDE68A;
        }}
        .bi-kpi-delta.tone-danger {{
            color: var(--sem-danger);
            background: #FEF2F2;
            border-color: #FECACA;
        }}
        .bi-kpi-delta.tone-neutral {{
            color: var(--sem-neutral);
            background: var(--bg-sidebar);
            border-color: var(--border-default);
        }}
        .bi-kpi-sub {{
            font-size: 0.76rem;
            color: var(--text-muted);
            margin-top: 4px;
            line-height: 1.3;
        }}

        /* Slots estruturais (containers prontos para Plotly / Dataframe) */
        .bi-slot-card {{
            background-color: var(--bg-surface);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-md);
            padding: 14px 16px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            margin-bottom: 0.75rem;
        }}
        .bi-slot-head {{
            display: flex;
            align-items: flex-start;
            justify-content: space-between;
            gap: 10px;
            padding-bottom: 10px;
            border-bottom: 1px solid var(--border-grid);
        }}
        .bi-slot-title {{
            font-size: 0.96rem;
            font-weight: 600;
            color: var(--text-primary);
            line-height: 1.25;
            margin: 0;
        }}
        .bi-slot-badges {{
            display: flex;
            align-items: center;
            gap: 5px;
            flex-shrink: 0;
        }}
        .bi-slot-type {{
            font-size: 0.69rem;
            font-weight: 600;
            color: var(--accent-primary);
            background: var(--bg-sidebar);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-sm);
            padding: 2px 7px;
            white-space: nowrap;
        }}
        .bi-slot-tier {{
            font-family: {FONT_MONO};
            font-size: 0.68rem;
            color: var(--text-muted);
            background: var(--bg-canvas);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-sm);
            padding: 2px 6px;
            white-space: nowrap;
        }}
        .bi-slot-body {{
            flex: 1;
            display: flex;
            flex-direction: column;
            justify-content: center;
            background: var(--bg-canvas);
            border: 1px dashed var(--border-default);
            border-radius: var(--radius-sm);
            padding: 14px 16px;
            margin-top: 10px;
        }}
        .bi-slot-desc {{
            font-size: 0.82rem;
            color: var(--text-muted);
            line-height: 1.48;
            margin: 0;
        }}
        .bi-slot-meta {{
            font-family: {FONT_MONO};
            font-size: 0.70rem;
            color: var(--text-muted);
            margin-top: 8px;
        }}

        /* Empty State */
        .bi-empty-state {{
            background: var(--bg-surface);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-md);
            padding: 28px 24px;
            text-align: center;
            margin: 0.75rem 0;
        }}
        .bi-empty-title {{
            font-size: 1.02rem;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 6px;
        }}
        .bi-empty-desc {{
            font-size: 0.85rem;
            color: var(--text-muted);
            max-width: 520px;
            margin: 0 auto;
            line-height: 1.45;
        }}

        /* Ajustes finos de widgets Streamlit */
        div[data-testid="stExpander"] {{
            background-color: var(--bg-surface);
            border: 1px solid var(--border-default);
            border-radius: var(--radius-md);
        }}
        div[data-testid="stTabs"] button[role="tab"] {{
            font-size: 0.86rem;
            font-weight: 600;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure) -> go.Figure:
    """Aplica o tema 'Estação Cartográfica de Precisão' a figuras Plotly."""
    fig.update_layout(
        paper_bgcolor=PALETTE["surface"],
        plot_bgcolor=PALETTE["surface"],
        colorway=PLOTLY_COLORWAY,
        separators=",.",
        font=dict(
            family=FONT_UI,
            color=PALETTE["text"],
            size=12,
        ),
        hoverlabel=dict(
            bgcolor=PALETTE["text"],
            bordercolor=PALETTE["text"],
            font=dict(family=FONT_UI, color=PALETTE["surface"], size=12),
        ),
        xaxis=dict(
            showgrid=False,
            linecolor=PALETTE["border"],
            zerolinecolor=PALETTE["border"],
            automargin=True,
        ),
        yaxis=dict(
            showgrid=True,
            gridcolor=PALETTE["grid"],
            linecolor=PALETTE["border"],
            zerolinecolor=PALETTE["border"],
            automargin=True,
        ),
        legend=dict(
            bgcolor="rgba(255, 255, 255, 0.92)",
            bordercolor=PALETTE["border"],
            borderwidth=1,
            font=dict(size=11, color=PALETTE["text"]),
        ),
        margin=dict(l=48, r=20, t=40, b=40),
    )
    return fig
