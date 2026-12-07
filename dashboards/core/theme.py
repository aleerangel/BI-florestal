"""Identidade visual botânica/florestal e helpers de estilo para Streamlit e Plotly."""

from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

PALETTE = {
    "bg": "#0b1310",
    "surface": "#12201a",
    "surface_2": "#182b23",
    "border": "#274437",
    "text": "#eef5f0",
    "muted": "#9eb7aa",
    "accent": "#34d399",
    "accent_2": "#38bdf8",
    "warn": "#fbbf24",
    "danger": "#f87171",
}


def inject_global_css() -> None:
    """Injeta CSS global alinhado à identidade visual da Etapa 3."""
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {PALETTE["bg"]};
            color: {PALETTE["text"]};
        }}
        section[data-testid="stSidebar"] {{
            background-color: {PALETTE["surface"]};
            border-right: 1px solid {PALETTE["border"]};
        }}
        .bi-header-tag {{
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: {PALETTE["accent"]};
            background: rgba(52, 211, 153, 0.12);
            border: 1px solid rgba(52, 211, 153, 0.35);
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 6px;
        }}
        .bi-question-banner {{
            background: linear-gradient(135deg, {PALETTE["surface"]} 0%, {PALETTE["surface_2"]} 100%);
            border: 1px solid {PALETTE["border"]};
            border-left: 4px solid {PALETTE["accent"]};
            border-radius: 10px;
            padding: 12px 16px;
            margin: 8px 0 16px 0;
        }}
        .bi-question-title {{
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {PALETTE["accent"]};
            font-weight: 700;
            margin-bottom: 4px;
        }}
        .bi-question-text {{
            font-size: 0.98rem;
            color: {PALETTE["text"]};
            margin: 0;
        }}
        .bi-meta-row {{
            font-size: 0.80rem;
            color: {PALETTE["muted"]};
            margin-top: 6px;
        }}
        .bi-kpi-card {{
            background-color: {PALETTE["surface"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 12px 14px;
            height: 100%;
        }}
        .bi-kpi-label {{
            font-size: 0.76rem;
            color: {PALETTE["muted"]};
            text-transform: uppercase;
            letter-spacing: 0.04em;
            margin-bottom: 4px;
        }}
        .bi-kpi-value {{
            font-size: 1.48rem;
            font-weight: 700;
            color: {PALETTE["text"]};
            line-height: 1.15;
        }}
        .bi-kpi-sub {{
            font-size: 0.78rem;
            color: {PALETTE["accent"]};
            margin-top: 4px;
        }}
        .bi-slot-card {{
            background: rgba(18, 32, 26, 0.72);
            border: 1.5px dashed {PALETTE["border"]};
            border-radius: 12px;
            padding: 18px 20px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            margin-bottom: 12px;
        }}
        .bi-slot-badge {{
            display: inline-block;
            font-size: 0.70rem;
            font-weight: 700;
            color: {PALETTE["accent_2"]};
            background: rgba(56, 189, 248, 0.12);
            border: 1px solid rgba(56, 189, 248, 0.3);
            padding: 2px 8px;
            border-radius: 6px;
            margin-bottom: 8px;
        }}
        .bi-slot-title {{
            font-size: 1.02rem;
            font-weight: 600;
            color: {PALETTE["text"]};
            margin-bottom: 6px;
        }}
        .bi-slot-desc {{
            font-size: 0.86rem;
            color: {PALETTE["muted"]};
            line-height: 1.45;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure) -> go.Figure:
    """Aplica o tema escuro florestal padrão a figuras Plotly."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=PALETTE["surface"],
        font=dict(color=PALETTE["text"], family="Inter, Segoe UI, sans-serif"),
        xaxis=dict(gridcolor=PALETTE["border"], zerolinecolor=PALETTE["border"]),
        yaxis=dict(gridcolor=PALETTE["border"], zerolinecolor=PALETTE["border"]),
        legend=dict(bgcolor="rgba(18, 32, 26, 0.7)", bordercolor=PALETTE["border"], borderwidth=1),
        margin=dict(l=40, r=20, t=48, b=40),
    )
    return fig
