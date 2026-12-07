"""Acesso somente-leitura ao Data Warehouse DuckDB e aos artefatos de ML."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "dw" / "bi_florestal.duckdb"
EDA_DIR = ROOT_DIR / "dados" / "processados" / "eda"


@st.cache_data(ttl=3600, show_spinner=False)
def query_df(sql: str, params: tuple[Any, ...] = ()) -> pd.DataFrame:
    """Executa consulta SQL no DuckDB em modo estritamente read_only=True."""
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Banco DuckDB não encontrado: {DB_PATH}")
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(sql, list(params)).fetchdf()


@st.cache_data(ttl=3600, show_spinner=False)
def load_ml_matrix() -> pd.DataFrame:
    """Carrega a matriz de resultados 9 modelos x 7 cenários."""
    return pd.read_csv(EDA_DIR / "ml_resultados_matriz.csv")


@st.cache_data(ttl=3600, show_spinner=False)
def load_champion_info() -> dict[str, Any]:
    """Carrega os metadados e métricas do modelo campeão de ML."""
    return json.loads((EDA_DIR / "modelo_campeao.json").read_text(encoding="utf-8"))


@st.cache_data(ttl=3600, show_spinner=False)
def load_feature_importance() -> pd.DataFrame:
    """Carrega a Permutation Importance do modelo campeão."""
    return pd.read_csv(EDA_DIR / "importancia_variaveis_campeao.csv")
