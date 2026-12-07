"""Etapa 3 & 4A — Inicialização do workspace experimental, partição GroupKFold e catálogo de modelos."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from experimental_ml.core.storage import write_json_atomic
from experimental_ml.data import (
    create_preparation_plan,
    profile_dataset,
    sanitize_dataset,
)
from experimental_ml.data.descriptors import (
    DatasetDescriptor,
    SanitizedViewDescriptor,
)
from experimental_ml.data.codecs import (
    dataset_descriptor_to_dict,
    dataset_profile_to_dict,
    preparation_plan_to_dict,
    sanitized_view_descriptor_to_dict,
)
from experimental_ml.features import load_scenarios, save_scenarios
from experimental_ml.models import save_models_catalog
from experimental_ml.stages.stage_gates import (
    DATASET_DESCRIPTOR_REL_PATH,
    DATASET_PROFILE_REL_PATH,
    MODELS_CATALOG_REL_PATH,
    PARTITION_PLAN_REL_PATH,
    PREPARATION_PLAN_REL_PATH,
    SANITIZED_VIEW_REL_PATH,
    SCENARIOS_CATALOG_REL_PATH,
    SPLITS_CSV_GZ_REL_PATH,
    SPLITS_SCHEMA_REL_PATH,
    verify_models_gate,
    verify_partition_gate,
    verify_preparation_gate,
    verify_scenarios_gate,
)
from experimental_ml.validation import (
    EvaluationRegime,
    PartitionConfig,
    PartitionStrategy,
    build_partition_plan,
    validate_partition_plan,
)
from experimental_ml.validation.codecs import partition_plan_to_dict
from experimental_ml.validation.storage import write_splits_csv_gz, write_splits_schema

from ml.config import (
    CSV_FORMAT,
    DATA_PATH,
    EXP_DIR,
    OUT_DIR,
    PREPARATION_RULES,
    SCHEMA,
    carregar_bundle,
)
from ml.modelos_catalogo import construir_catalogo_modelos


def _preparar_workspace_dados() -> None:
    """Sincroniza artefatos da Etapa 1 e 2 no diretório de experimento do framework."""
    EXP_DIR.mkdir(parents=True, exist_ok=True)
    schema_path = EXP_DIR / "configuration" / "schema.json"
    schema_payload = {
        "target_col": SCHEMA.target_col,
        "task_type": SCHEMA.task_type.value,
        "group_col": SCHEMA.group_col,
        "time_col": SCHEMA.time_col,
        "ignore_cols": list(SCHEMA.ignore_cols),
        "csv_format": {
            "delimiter": CSV_FORMAT.delimiter,
            "decimal": CSV_FORMAT.decimal,
            "encoding": CSV_FORMAT.encoding,
            "has_header": CSV_FORMAT.has_header,
        },
    }
    write_json_atomic(schema_path, schema_payload, overwrite=True)

    bundle = carregar_bundle()
    profile = profile_dataset(bundle)
    plan = create_preparation_plan(profile, PREPARATION_RULES)
    if plan.status != "READY":
        raise SystemExit(f"PreparationPlan não está READY: {plan.unresolved_findings}")
    view = sanitize_dataset(bundle, profile, plan)

    desc = DatasetDescriptor(
        dataset_hash=bundle.dataset_hash,
        raw_source_hash=getattr(bundle, "raw_source_hash", None),
        raw_source_path=str(DATA_PATH),
        n_observations=len(bundle.observation_ids),
        n_columns=len(bundle.columns),
        column_names=tuple(bundle.columns.keys()),
        column_types={col: str(bundle.columns[col].dtype) for col in bundle.columns},
        target_col=SCHEMA.target_col,
        task_type=SCHEMA.task_type.value,
        group_col=SCHEMA.group_col,
        time_col=SCHEMA.time_col,
        schema_path=str(schema_path),
        csv_format=CSV_FORMAT,
    )
    view_desc = SanitizedViewDescriptor(
        dataset_hash=view.dataset_hash,
        source_dataset_hash=view.source_dataset_hash,
        source_plan_digest=view.source_plan_digest,
        n_observations=len(view.observation_ids),
        candidate_feature_cols=view.candidate_feature_cols,
        dropped_observation_ids=view.dropped_observation_ids,
        target_label_mapping=view.target_label_mapping,
        deferred_rules=view.deferred_rules,
    )

    write_json_atomic(EXP_DIR / DATASET_DESCRIPTOR_REL_PATH, dataset_descriptor_to_dict(desc), overwrite=True)
    write_json_atomic(EXP_DIR / DATASET_PROFILE_REL_PATH, dataset_profile_to_dict(profile), overwrite=True)
    write_json_atomic(EXP_DIR / PREPARATION_PLAN_REL_PATH, preparation_plan_to_dict(plan), overwrite=True)
    write_json_atomic(EXP_DIR / SANITIZED_VIEW_REL_PATH, sanitized_view_descriptor_to_dict(view_desc), overwrite=True)

    scenarios_src = OUT_DIR / "scenarios.json"
    if not scenarios_src.exists():
        raise FileNotFoundError(f"Arquivo de cenários não encontrado: {scenarios_src}. Execute ml/04_definir_cenarios.py antes.")
    catalogo_cenarios = load_scenarios(scenarios_src)
    save_scenarios(catalogo_cenarios, EXP_DIR / SCENARIOS_CATALOG_REL_PATH, overwrite=True)

    return view


def main() -> None:
    print("[Etapa 3/4A] Preparando workspace do experimental-ml-framework...")
    view = _preparar_workspace_dados()
    verify_preparation_gate(EXP_DIR)
    verify_scenarios_gate(EXP_DIR, view=view)

    # Partição agrupada por TALHAO (5 folds) para evitar vazamento espacial/temporal
    part_cfg = PartitionConfig(
        strategy=PartitionStrategy.GROUP_KFOLD,
        regime=EvaluationRegime.CV_ONLY,
        n_splits=5,
        group_col="TALHAO",
        shuffle=True,
        master_seed=42,
    )
    part_plan = build_partition_plan(view, part_cfg)
    validate_partition_plan(part_plan, view)

    write_json_atomic(EXP_DIR / PARTITION_PLAN_REL_PATH, partition_plan_to_dict(part_plan), overwrite=True)
    write_splits_csv_gz(EXP_DIR / SPLITS_CSV_GZ_REL_PATH, part_plan, overwrite=True)
    write_splits_schema(EXP_DIR / SPLITS_SCHEMA_REL_PATH, part_plan, overwrite=True)
    verify_partition_gate(EXP_DIR)

    # Catálogo de 9 modelos
    catalogo_modelos = construir_catalogo_modelos()
    save_models_catalog(catalogo_modelos, EXP_DIR / MODELS_CATALOG_REL_PATH, overwrite=True)
    verify_models_gate(EXP_DIR)

    resumo = {
        "exp_dir": str(EXP_DIR),
        "strategy": part_plan.strategy.value,
        "n_splits": len(part_plan.folds),
        "group_col": part_cfg.group_col,
        "n_observations": len(part_plan.development_ids),
        "models": [m.model_id for m in catalogo_modelos.models],
        "folds": [
            {"fold": f.fold_index, "train": len(f.train_ids), "val": len(f.val_ids)}
            for f in part_plan.folds
        ],
    }
    (OUT_DIR / "stage3_4a_partition_models_summary.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Partição validada: {part_plan.strategy.value} ({len(part_plan.folds)} folds por TALHAO)")
    for f in part_plan.folds:
        print(f"  - Fold {f.fold_index}: treino={len(f.train_ids):,} | val={len(f.val_ids):,}")
    print(f"Catálogo validado ({len(catalogo_modelos.models)} modelos): {', '.join(resumo['models'])}")
    print(f"Stage Gates 1-4A verificados com sucesso em: {EXP_DIR}")


if __name__ == "__main__":
    main()
