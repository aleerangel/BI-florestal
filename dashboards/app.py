"""Entrypoint principal da camada de Business Intelligence (Streamlit + Plotly + DuckDB)."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from dashboards.core.filters import render_global_sidebar
from dashboards.core.theme import inject_global_css
from dashboards.pages import (
    p01_estoque_geografico,
    p02_crescimento_ica_ima,
    p03_clima_resiliencia,
    p04_sobrevivencia_safras,
    p05_auditoria_ml,
    p06_colheita_simulacao,
)


def main() -> None:
    """Configura a navegação multipágina, tema visual e barra de filtros globais."""
    st.set_page_config(
        page_title="BI Florestal · Prognose de Eucalipto (UFES)",
        page_icon=":material/forest:",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_global_css()

    with st.sidebar:
        st.markdown(
            """
            <div class="bi-brand">
                <div class="bi-brand-title">BI Florestal · UFES</div>
                <div class="bi-brand-sub">COM11075 · Inventário, Clima &amp; Prognose ML</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    filters = render_global_sidebar()

    pages = {
        "Monitoramento & Clima": [
            st.Page(
                lambda: p01_estoque_geografico.render(filters),
                title="1. Estoque & Mapa Geográfico",
                icon=":material/map:",
                url_path="estoque-geografico",
                default=True,
            ),
            st.Page(
                lambda: p02_crescimento_ica_ima.render(filters),
                title="2. Crescimento (ICA × IMA)",
                icon=":material/monitoring:",
                url_path="crescimento-ica-ima",
            ),
            st.Page(
                lambda: p03_clima_resiliencia.render(filters),
                title="3. Clima & Resiliência (BR-DWGD)",
                icon=":material/water_drop:",
                url_path="clima-resiliencia",
            ),
            st.Page(
                lambda: p04_sobrevivencia_safras.render(filters),
                title="4. Sobrevivência, Fuste & Safras",
                icon=":material/eco:",
                url_path="sobrevivencia-safras",
            ),
        ],
        "Ciência de Dados & Decisão": [
            st.Page(
                lambda: p05_auditoria_ml.render(filters),
                title="5. Auditoria Científica (ML)",
                icon=":material/science:",
                url_path="auditoria-ml",
            ),
            st.Page(
                lambda: p06_colheita_simulacao.render(filters),
                title="6. Colheita Tática & Simulador",
                icon=":material/target:",
                url_path="colheita-simulacao",
            ),
        ],
    }

    pg = st.navigation(pages)
    pg.run()


if __name__ == "__main__":
    main()
