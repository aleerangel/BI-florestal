"""Helpers centralizados de formatação numérica no padrão brasileiro (PT-BR)."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd

_MODEL_DISPLAY_NAMES: dict[str, str] = {
    "hist_gradient_boosting": "HistGradientBoosting",
    "gradient_boosting": "GradientBoosting",
    "random_forest": "RandomForest",
    "extra_trees": "ExtraTrees",
    "ridge": "Ridge",
    "ridge_linear": "Ridge Linear",
    "lasso": "Lasso",
    "elastic_net": "ElasticNet",
    "elasticnet_linear": "ElasticNet Linear",
    "svr": "SVR",
    "svr_rbf": "SVR (RBF)",
    "mlp": "MLP",
    "mlp_ann": "MLP (RNA)",
    "clutter_log_ridge": "Clutter (Log-Ridge)",
    "dummy_mean": "Dummy (Média)",
}

_SCENARIO_DISPLAY_NAMES: dict[str, str] = {
    "florestal_climatico_originais": "Florestal + Clima Direto",
    "florestal_climatico_calculadas": "Florestal + Clima (FAO-56)",
    "florestal_classico_originais": "Florestal Clássico",
    "top_15_intra_fold": "Top 15 (Intra-fold)",
    "top_15_eda_fixo": "Top 15 (EDA Fixo)",
    "top_5_intra_fold": "Top 5 (Intra-fold)",
    "top_5_eda_fixo": "Top 5 (EDA Fixo)",
}


def _is_missing(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    return bool(pd.isna(val))


def _pt_format(value: float, decimals: int) -> str:
    raw = f"{value:,.{decimals}f}"
    return raw.replace(",", "X").replace(".", ",").replace("X", ".")


def fmt_num(
    val: float | int | None,
    *,
    decimals: int = 2,
    suffix: str = "",
) -> str:
    """Formata número decimal no padrão PT-BR (ex.: 227,10 m³/ha)."""
    if _is_missing(val):
        return "—"
    formatted = _pt_format(float(val), decimals)
    return f"{formatted}{suffix}"


def fmt_int(val: float | int | None, *, suffix: str = "") -> str:
    """Formata número inteiro com separador de milhar por ponto (ex.: 5.135)."""
    if _is_missing(val):
        return "—"
    formatted = f"{int(round(float(val))):,d}".replace(",", ".")
    return f"{formatted}{suffix}"


def fmt_pct(val: float | int | None, *, decimals: int = 1) -> str:
    """Formata percentual no padrão PT-BR (ex.: 98,6%)."""
    if _is_missing(val):
        return "—"
    return f"{_pt_format(float(val), decimals)}%"


def fmt_delta(
    val: float | int | None,
    *,
    decimals: int = 2,
    suffix: str = "",
) -> str:
    """Formata variação com sinal explícito (+/-) no padrão PT-BR."""
    if _is_missing(val):
        return "—"
    num = float(val)
    sign = "+" if num > 0 else ("-" if num < 0 else "")
    formatted = _pt_format(abs(num), decimals)
    return f"{sign}{formatted}{suffix}"


def fmt_model_name(model_id: str) -> str:
    """Converte identificadores técnicos de modelo para nomes legíveis."""
    if not model_id:
        return "—"
    key = model_id.strip().lower()
    if key in _MODEL_DISPLAY_NAMES:
        return _MODEL_DISPLAY_NAMES[key]
    return model_id.replace("_", " ").title()


def fmt_scenario_name(scenario_id: str) -> str:
    """Converte identificadores técnicos de cenário de ML para nomes legíveis."""
    if not scenario_id:
        return "—"
    key = scenario_id.strip().lower()
    if key in _SCENARIO_DISPLAY_NAMES:
        return _SCENARIO_DISPLAY_NAMES[key]
    return scenario_id.replace("_", " ").title()
