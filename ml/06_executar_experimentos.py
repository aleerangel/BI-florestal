"""Etapa 4B — Execução da matriz experimental (9 Modelos x 7 Cenários = 63 configurações)."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from experimental_ml.core.enums import ErrorPolicy
from experimental_ml.core.storage import read_json
from experimental_ml.features import load_scenarios
from experimental_ml.models import load_models_catalog
from experimental_ml.orchestration import load_cell_artifacts, run_experiment_matrix
from experimental_ml.stages.stage_gates import (
    MODELS_CATALOG_REL_PATH,
    PARTITION_PLAN_REL_PATH,
    SCENARIOS_CATALOG_REL_PATH,
    reconstruct_sanitized_view,
    verify_models_gate,
    verify_partition_gate,
    verify_preparation_gate,
    verify_runs_gate,
    verify_scenarios_gate,
)
from experimental_ml.validation.codecs import partition_plan_from_dict

from ml.config import EXP_DIR, OUT_DIR

METRICAS_AVALIACAO: tuple[str, ...] = (
    "rmse",
    "rmse_rel_pct",
    "mae",
    "mbe",
    "r2",
    "pearson",
)


def main() -> None:
    verify_preparation_gate(EXP_DIR)
    verify_partition_gate(EXP_DIR)
    verify_scenarios_gate(EXP_DIR)
    verify_models_gate(EXP_DIR)

    sanitized_view = reconstruct_sanitized_view(EXP_DIR)
    partition_plan = partition_plan_from_dict(read_json(EXP_DIR / PARTITION_PLAN_REL_PATH))
    scenarios_catalog = load_scenarios(EXP_DIR / SCENARIOS_CATALOG_REL_PATH)
    models_catalog = load_models_catalog(EXP_DIR / MODELS_CATALOG_REL_PATH)

    run_dir = EXP_DIR / "runs"
    print(
        f"[Etapa 4B] Executando matriz: {len(models_catalog.models)} modelos x "
        f"{len(scenarios_catalog.scenarios)} cenários = "
        f"{len(models_catalog.models) * len(scenarios_catalog.scenarios)} células..."
    )

    state = run_experiment_matrix(
        model_specs=models_catalog.models,
        scenarios=scenarios_catalog.scenarios,
        partition_plan=partition_plan,
        sanitized_view=sanitized_view,
        run_dir=run_dir,
        metrics=METRICAS_AVALIACAO,
        master_seed=42,
        outer_n_jobs=1,
        error_policy=ErrorPolicy.FAULT_TOLERANT,
        experiment_id="bi_florestal_etapa3",
        run_id="matriz_7_cenarios_9_modelos",
        overwrite=True,
        auto_consolidate_oof=True,
    )

    print(
        f"[Etapa 4B] Concluído! Total={state.total_cells} | "
        f"Sucesso={state.completed_cells} | Falhas={state.failed_cells}"
    )
    if state.failed_cells > 0:
        raise RuntimeError(f"Houve {state.failed_cells} células com falha na matriz experimental.")

    verify_runs_gate(EXP_DIR)

    # Consolida resumo tabular por (modelo, cenário) agregando os 5 folds
    agrupado: dict[tuple[str, str], list[dict[str, float]]] = {}
    tempos: dict[tuple[str, str], float] = {}
    for cid in sorted(state.cell_statuses.keys()):
        cell, _ = load_cell_artifacts(cid, run_dir)
        chave = (cell.model_id, cell.scenario_id)
        agrupado.setdefault(chave, [])
        fold_vals: dict[str, float] = {}
        for m in METRICAS_AVALIACAO:
            mv = cell.metrics.get(m)
            if mv is not None:
                fold_vals[m] = float(mv.value)
        agrupado[chave].append(fold_vals)
        tempos[chave] = tempos.get(chave, 0.0) + (
            float(cell.timing.fit_time_s) if cell.timing else 0.0
        )

    linhas: list[dict[str, object]] = []
    for (m_id, sc_id), lista_folds in agrupado.items():
        row: dict[str, object] = {
            "model_id": m_id,
            "scenario_id": sc_id,
            "n_folds": len(lista_folds),
            "fit_time_s": round(tempos[(m_id, sc_id)], 3),
        }
        for m in METRICAS_AVALIACAO:
            vals = [fv[m] for fv in lista_folds if m in fv]
            row[m] = round(sum(vals) / len(vals), 4) if vals else None
        linhas.append(row)

    linhas.sort(key=lambda r: float(r["rmse_rel_pct"]) if r["rmse_rel_pct"] is not None else 9999.0)

    csv_out = OUT_DIR / "ml_resultados_matriz.csv"
    campos = ["model_id", "scenario_id", *METRICAS_AVALIACAO, "n_folds", "fit_time_s"]
    with csv_out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(linhas)

    print(f"\nResumo salvo em: {csv_out}")
    print("\n=== TOP 15 CONFIGURAÇÕES (ordenadas por RMSE%) ===")
    print(f"{'Modelo':24s} {'Cenário':32s} {'RMSE%':>8s} {'RMSE':>8s} {'MAE':>8s} {'MBE':>8s} {'R2':>8s}")
    for r in linhas[:15]:
        print(
            f"{str(r['model_id']):24s} {str(r['scenario_id']):32s} "
            f"{r['rmse_rel_pct']:8.2f} {r['rmse']:8.2f} {r['mae']:8.2f} {r['mbe']:8.2f} {r['r2']:8.4f}"
        )


if __name__ == "__main__":
    main()
