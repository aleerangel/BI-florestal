"""Barra lateral de filtros globais persistentes e construtor SQL seguro."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import streamlit as st

from dashboards.core.db import query_df


@dataclass(frozen=True)
class GlobalFilters:
    """Estado atual dos filtros globais selecionados na barra lateral."""

    anos_ifc: tuple[int, ...]
    projetos: tuple[str, ...]
    rotacoes: tuple[int, ...]
    ciclos: tuple[int, ...]
    mgs: tuple[str, ...]
    espacamentos: tuple[str, ...]
    idade_range: tuple[int, int]


@st.cache_data(ttl=3600, show_spinner=False)
def load_filter_options() -> dict[str, Any]:
    """Consulta os valores distintos válidos diretamente do DuckDB."""
    anos = (
        query_df("SELECT DISTINCT Ano_IFC FROM Dim_Tempo WHERE Ano_IFC IS NOT NULL ORDER BY 1")[
            "Ano_IFC"
        ]
        .astype(int)
        .tolist()
    )
    projetos = (
        query_df("SELECT DISTINCT PROJETO FROM Dim_Localizacao WHERE PROJETO IS NOT NULL ORDER BY 1")[
            "PROJETO"
        ]
        .astype(str)
        .tolist()
    )
    rotacoes = (
        query_df("SELECT DISTINCT ROT FROM Dim_Idade WHERE ROT IS NOT NULL ORDER BY 1")["ROT"]
        .astype(int)
        .tolist()
    )
    ciclos = (
        query_df(
            """
            SELECT DISTINCT CASE WHEN CICLO BETWEEN 1 AND 5 THEN CICLO ELSE 1 END AS CICLO
            FROM Dim_Idade
            WHERE CICLO IS NOT NULL
            ORDER BY 1
            """
        )["CICLO"]
        .astype(int)
        .tolist()
    )
    mgs = (
        query_df("SELECT DISTINCT MG FROM Dim_Silvicultura WHERE MG IS NOT NULL ORDER BY 1")["MG"]
        .astype(str)
        .tolist()
    )
    espacamentos = (
        query_df(
            "SELECT DISTINCT ESPACAMENTO FROM Dim_Silvicultura WHERE ESPACAMENTO IS NOT NULL ORDER BY 1"
        )["ESPACAMENTO"]
        .astype(str)
        .tolist()
    )
    idade_bounds = query_df(
        "SELECT CAST(FLOOR(MIN(IDADE)) AS INTEGER) AS min_i, CAST(CEIL(MAX(IDADE)) AS INTEGER) AS max_i FROM Dim_Idade"
    ).iloc[0]
    return {
        "anos_ifc": anos,
        "projetos": projetos,
        "rotacoes": rotacoes,
        "ciclos": ciclos,
        "mgs": mgs,
        "espacamentos": espacamentos,
        "idade_min": int(idade_bounds["min_i"]),
        "idade_max": int(idade_bounds["max_i"]),
    }


def _init_filter_state(opts: dict[str, Any]) -> None:
    defaults = {
        "flt_anos_ifc": [],
        "flt_projetos": [],
        "flt_rotacoes": [],
        "flt_ciclos": [],
        "flt_mgs": [],
        "flt_espacamentos": [],
        "flt_idade_range": (opts["idade_min"], opts["idade_max"]),
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def reset_filters() -> None:
    """Restaura todos os filtros globais para o estado padrão."""
    opts = load_filter_options()
    st.session_state["flt_anos_ifc"] = []
    st.session_state["flt_projetos"] = []
    st.session_state["flt_rotacoes"] = []
    st.session_state["flt_ciclos"] = []
    st.session_state["flt_mgs"] = []
    st.session_state["flt_espacamentos"] = []
    st.session_state["flt_idade_range"] = (opts["idade_min"], opts["idade_max"])


def _summarize_list(items: tuple[Any, ...], max_items: int = 3) -> str:
    strs = [str(x) for x in items]
    if len(strs) <= max_items:
        return ", ".join(strs)
    return f"{', '.join(strs[:max_items])} (+{len(strs) - max_items})"


def get_active_filter_chips(filters: GlobalFilters) -> list[tuple[str, str]]:
    """Retorna pares (rótulo, resumo) apenas para filtros atualmente ativos."""
    opts = load_filter_options()
    chips: list[tuple[str, str]] = []

    if filters.anos_ifc:
        chips.append(("Ano IFC", _summarize_list(filters.anos_ifc, max_items=4)))
    if filters.projetos:
        chips.append(("Projeto", _summarize_list(filters.projetos, max_items=2)))
    if filters.mgs:
        chips.append(("MG", _summarize_list(filters.mgs, max_items=3)))
    if filters.rotacoes:
        chips.append(("Rotação", ", ".join(f"{r}ª" for r in filters.rotacoes)))
    if filters.ciclos:
        chips.append(("Ciclo", ", ".join(f"C{c}" for c in filters.ciclos)))
    if filters.espacamentos:
        chips.append(("Espaçamento", _summarize_list(filters.espacamentos, max_items=2)))

    default_range = (opts["idade_min"], opts["idade_max"])
    if tuple(filters.idade_range) != default_range:
        chips.append(("Idade", f"{filters.idade_range[0]}–{filters.idade_range[1]} m"))

    return chips


def render_global_sidebar() -> GlobalFilters:
    """Renderiza os filtros globais na sidebar e retorna o estado selecionado."""
    opts = load_filter_options()
    _init_filter_state(opts)

    anos = opts["anos_ifc"]
    ano_placeholder = f"Todos ({min(anos)}–{max(anos)})" if anos else "Todos"
    proj_placeholder = f"Todos ({len(opts['projetos'])} projetos)"
    mg_placeholder = f"Todos ({len(opts['mgs'])} clones)"
    esp_placeholder = f"Todos ({len(opts['espacamentos'])} arranjos)"

    with st.sidebar:
        st.divider()
        st.markdown("**Filtros Globais**")
        st.caption("Sem seleção = todo o inventário.")

        st.multiselect(
            "Ano IFC",
            anos,
            key="flt_anos_ifc",
            placeholder=ano_placeholder,
        )
        st.multiselect(
            "Projeto",
            opts["projetos"],
            key="flt_projetos",
            placeholder=proj_placeholder,
        )
        st.multiselect(
            "Material Genético (MG)",
            opts["mgs"],
            key="flt_mgs",
            placeholder=mg_placeholder,
        )

        with st.expander("Filtros Silviculturais & Idade", expanded=False):
            st.pills(
                "Rotação",
                options=opts["rotacoes"],
                selection_mode="multi",
                format_func=lambda r: f"{r}ª Rotação",
                key="flt_rotacoes",
            )
            st.pills(
                "Ciclo",
                options=opts["ciclos"],
                selection_mode="multi",
                format_func=lambda c: f"Ciclo {c}",
                key="flt_ciclos",
            )
            st.multiselect(
                "Espaçamento",
                opts["espacamentos"],
                key="flt_espacamentos",
                placeholder=esp_placeholder,
            )
            st.slider(
                "Idade Biológica (meses)",
                min_value=opts["idade_min"],
                max_value=opts["idade_max"],
                key="flt_idade_range",
            )

        st.button(
            "Resetar filtros",
            on_click=reset_filters,
            icon=":material/restart_alt:",
            width="stretch",
        )

    return GlobalFilters(
        anos_ifc=tuple(st.session_state["flt_anos_ifc"]),
        projetos=tuple(st.session_state["flt_projetos"]),
        rotacoes=tuple(st.session_state["flt_rotacoes"]),
        ciclos=tuple(st.session_state["flt_ciclos"]),
        mgs=tuple(st.session_state["flt_mgs"]),
        espacamentos=tuple(st.session_state["flt_espacamentos"]),
        idade_range=tuple(st.session_state["flt_idade_range"]),
    )


def build_where_clause(
    filters: GlobalFilters,
    *,
    tempo_alias: str | None = "t",
    loc_alias: str | None = "l",
    idade_alias: str | None = "i",
    silv_alias: str | None = "s",
    ano_col: str = "Ano_IFC",
) -> tuple[str, tuple[Any, ...]]:
    """Constrói cláusula WHERE parametrizada de acordo com os aliases da query."""
    clauses: list[str] = []
    params: list[Any] = []

    if tempo_alias and filters.anos_ifc:
        placeholders = ", ".join(["?"] * len(filters.anos_ifc))
        clauses.append(f"{tempo_alias}.{ano_col} IN ({placeholders})")
        params.extend(filters.anos_ifc)

    if loc_alias and filters.projetos:
        placeholders = ", ".join(["?"] * len(filters.projetos))
        clauses.append(f"{loc_alias}.PROJETO IN ({placeholders})")
        params.extend(filters.projetos)

    if idade_alias:
        if filters.rotacoes:
            placeholders = ", ".join(["?"] * len(filters.rotacoes))
            clauses.append(f"{idade_alias}.ROT IN ({placeholders})")
            params.extend(filters.rotacoes)
        if filters.ciclos:
            placeholders = ", ".join(["?"] * len(filters.ciclos))
            clauses.append(
                f"(CASE WHEN {idade_alias}.CICLO BETWEEN 1 AND 5 THEN {idade_alias}.CICLO ELSE 1 END) IN ({placeholders})"
            )
            params.extend(filters.ciclos)
        lo, hi = filters.idade_range
        clauses.append(f"{idade_alias}.IDADE BETWEEN ? AND ?")
        params.extend([float(lo), float(hi)])

    if silv_alias:
        if filters.mgs:
            placeholders = ", ".join(["?"] * len(filters.mgs))
            clauses.append(f"{silv_alias}.MG IN ({placeholders})")
            params.extend(filters.mgs)
        if filters.espacamentos:
            placeholders = ", ".join(["?"] * len(filters.espacamentos))
            clauses.append(f"{silv_alias}.ESPACAMENTO IN ({placeholders})")
            params.extend(filters.espacamentos)

    where_sql = " AND ".join(clauses) if clauses else "1=1"
    return where_sql, tuple(params)
