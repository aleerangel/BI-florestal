"""Configuração compartilhada das etapas de carregamento, perfilamento e exploração."""

from __future__ import annotations

from pathlib import Path

from experimental_ml.core import TaskType
from experimental_ml.data import (
    CsvFormatSpec,
    DatasetBundle,
    DatasetSchemaSpec,
    PreparationRule,
    load_dataset,
)

RAIZ = Path(__file__).resolve().parent.parent
DATA_PATH = RAIZ / "dados" / "processados" / "dataset_ml_prognose.csv"
OUT_DIR = RAIZ / "dados" / "processados" / "eda"
FIG_DIR = OUT_DIR / "figures"
EXP_DIR = RAIZ / "dados" / "processados" / "ml_exp"

# Colunas ignoradas: identificadores puros e alvos/desfechos futuros em t2 (anti-leakage)
IGNORE_COLS: tuple[str, ...] = (
    "COD_TALHAO",
    "Parcela",
    "grupo_parcela",
    "ln_volumeha2",
    "ima2",
    "ica",
    "sobrevivencia_pct",
)

SCHEMA = DatasetSchemaSpec(
    target_col="volumeha2",
    task_type=TaskType.REGRESSION,
    group_col="TALHAO",
    time_col=None,
    ignore_cols=IGNORE_COLS,
)

CSV_FORMAT = CsvFormatSpec(delimiter=None, decimal=".", encoding="utf-8-sig")

# Regras explícitas para variáveis categóricas tratadas intra-fold na modelagem
PREPARATION_RULES: list[PreparationRule] = [
    PreparationRule(
        finding_code="E1_CATEGORICAL_UNENCODED",
        column=col,
        kind="DEFER_INTRA_FOLD",
        parameters={"encoding_strategy": "one_hot"},
    )
    for col in ("ESPACAMENTO", "MG", "PROJETO")
]


def carregar_bundle() -> DatasetBundle:
    """Carrega o dataset mestre tratado com verificação imutável de schema e hash."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset não encontrado em {DATA_PATH}. Execute o ETL antes (python etl/run_etl.py)."
        )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    return load_dataset(DATA_PATH, SCHEMA, csv_format=CSV_FORMAT)
