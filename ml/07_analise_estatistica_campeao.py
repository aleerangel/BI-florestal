"""Etapa 5 & 6 — Consolidação estatística, testes pareados, Pareto, relatório e eleição do campeão."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from experimental_ml.core.storage import read_json
from experimental_ml.metrics.types import MetricDirection
from experimental_ml.orchestration import load_cell_artifacts, load_execution_state, load_oof_predictions
from experimental_ml.reporting import (
    PackageMode,
    ReportAudience,
    ReportContentSelection,
    ResearcherDeclarations,
    build_reproducibility_package,
    load_experiment_artifacts_readonly,
    render_full_report,
    select_report_content,
)
from experimental_ml.stages.stage_gates import (
    PARTITION_PLAN_REL_PATH,
    verify_runs_gate,
)
from experimental_ml.statistics import (
    ComparisonScope,
    ComparisonSpec,
    IncompleteComparisonPolicy,
    MultiObjectiveSpec,
    MultiplicityMethod,
    ObjectiveSpec,
    compute_pareto_frontier,
    consolidate_descriptive,
    evaluate_method_suitability,
    run_statistical_comparisons,
    save_statistics_artifacts,
    synthesize_conclusions,
    validate_stage5_entry,
)
from experimental_ml.validation.codecs import partition_plan_from_dict

from ml.config import EXP_DIR, OUT_DIR

METRICAS_DIRECOES: dict[str, MetricDirection] = {
    "rmse": MetricDirection.MINIMIZE,
    "rmse_rel_pct": MetricDirection.MINIMIZE,
    "mae": MetricDirection.MINIMIZE,
    "mbe": MetricDirection.MINIMIZE,
    "r2": MetricDirection.MAXIMIZE,
    "pearson": MetricDirection.MAXIMIZE,
}


def main() -> None:
    verify_runs_gate(EXP_DIR)
    run_dir = EXP_DIR / "runs"
    exec_state = load_execution_state(run_dir)
    validate_stage5_entry(exec_state)

    partition_plan = partition_plan_from_dict(read_json(EXP_DIR / PARTITION_PLAN_REL_PATH))

    cell_results = []
    configs: set[tuple[str, str]] = set()
    for cid in sorted(exec_state.cell_statuses.keys()):
        cell, _ = load_cell_artifacts(cid, run_dir)
        cell_results.append(cell)
        configs.add((cell.model_id, cell.scenario_id))

    oof_records = []
    oof_dir = run_dir / "oof"
    if oof_dir.is_dir():
        for m_id, sc_id in sorted(configs):
            if (oof_dir / f"oof_{m_id}__{sc_id}.json").is_file():
                oof_records.append(load_oof_predictions(m_id, sc_id, run_dir))

    n_folds = max(1, len(partition_plan.folds))
    consol = consolidate_descriptive(
        cell_results,
        total_folds_per_config=n_folds,
        oof_predictions=oof_records or None,
        experiment_id=str(exec_state.experiment_id),
        partition_plan_id=partition_plan.plan_id,
    )
    suit = evaluate_method_suitability(partition_plan, consol)

    comp_spec = ComparisonSpec(
        metrics_of_interest=("rmse_rel_pct", "rmse", "mae", "r2"),
        metric_directions={k: METRICAS_DIRECOES[k] for k in ("rmse_rel_pct", "rmse", "mae", "r2")},
        comparison_scope=ComparisonScope.AGAINST_BASELINE,
        baseline_config=("clutter_log_ridge", "florestal_classico_originais"),
        alpha=0.05,
        multiplicity_method=MultiplicityMethod.HOLM_BONFERRONI,
    )
    comp_bundle = run_statistical_comparisons(
        consol,
        partition_plan,
        comp_spec,
        suit,
        policy=IncompleteComparisonPolicy.STRICT_COMPLETE_ONLY,
    )

    pareto = compute_pareto_frontier(
        consol,
        MultiObjectiveSpec(
            objectives=(
                ObjectiveSpec("rmse_rel_pct", MetricDirection.MINIMIZE),
                ObjectiveSpec("r2", MetricDirection.MAXIMIZE),
            )
        ),
    )
    conclusion = synthesize_conclusions(
        consol,
        suit,
        comp_bundle,
        "rmse_rel_pct",
        MetricDirection.MINIMIZE,
        multi_objective_summary=pareto,
    )

    stats_dir = EXP_DIR / "statistics"
    save_statistics_artifacts(
        stats_dir,
        consol,
        suit,
        comp_bundle,
        conclusion,
        pareto=pareto,
        force=True,
    )

    # Exporta matriz consolidada de todas as 63 configurações para BI / relatório
    linhas_csv: list[dict[str, object]] = []
    for cfg in consol.configurations.values():
        row: dict[str, object] = {
            "model_id": cfg.model_id,
            "scenario_id": cfg.scenario_id,
            "n_folds": cfg.completed_folds,
        }
        for m in ("rmse_rel_pct", "rmse", "mae", "mbe", "r2", "pearson"):
            st = cfg.aggregated_metrics.get(m)
            oof_mv = cfg.pooled_oof_metrics.get(m) if cfg.pooled_oof_metrics else None
            row[m] = round(float(st.mean), 4) if st is not None and st.mean is not None else None
            row[f"{m}_std"] = round(float(st.std), 4) if st is not None and st.std is not None else None
            row[f"{m}_oof"] = round(float(oof_mv.value), 4) if oof_mv is not None else None
        linhas_csv.append(row)

    linhas_csv.sort(key=lambda r: float(r["rmse_rel_pct"]) if r["rmse_rel_pct"] is not None else 9999.0)
    csv_out = OUT_DIR / "ml_resultados_matriz.csv"
    campos = list(linhas_csv[0].keys())
    with csv_out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(linhas_csv)

    # Identifica campeão (menor RMSE% médio entre folds; desempate por maior R2)
    campeao = linhas_csv[0]
    m_camp = str(campeao["model_id"])
    sc_camp = str(campeao["scenario_id"])

    # Calcula ganho climático para o modelo campeão (Clássico vs Campeão)
    classico_camp = next(
        (r for r in linhas_csv if r["model_id"] == m_camp and r["scenario_id"] == "florestal_classico_originais"),
        None,
    )
    clutter_base = next(
        (r for r in linhas_csv if r["model_id"] == "clutter_log_ridge" and r["scenario_id"] == "florestal_classico_originais"),
        None,
    )

    info_campeao = {
        "model_id": m_camp,
        "scenario_id": sc_camp,
        "metricas_campeao": campeao,
        "mesmo_modelo_florestal_classico": classico_camp,
        "baseline_clutter_classico": clutter_base,
        "pareto_configs": [
            {"model_id": p.config_id[0], "scenario_id": p.config_id[1]}
            for p in pareto.pareto_frontier
        ]
        if hasattr(pareto, "pareto_frontier")
        else [],
        "n_configuracoes": len(linhas_csv),
    }
    (OUT_DIR / "modelo_campeao.json").write_text(
        json.dumps(info_campeao, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Gera relatórios oficiais da Etapa 6 do framework (MD + HTML)
    loaded = load_experiment_artifacts_readonly(EXP_DIR)
    sel = select_report_content(loaded, ReportContentSelection(audience=ReportAudience.FULL_LAB))
    decl = ResearcherDeclarations(
        scientific_objective=(
            "Avaliar o ganho preditivo de algoritmos de Machine Learning integrados a variáveis "
            "agroclimáticas (BR-DWGD) frente ao paradigma biométrico clássico na prognose de volume comercial de eucalipto."
        )
    )
    reports_dir = EXP_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    for fmt, fname in (("markdown", "report.md"), ("html", "report.html")):
        (reports_dir / fname).write_text(
            render_full_report(loaded, fmt=fmt, selection=sel, declarations=decl),
            encoding="utf-8",
        )

    manifest = build_reproducibility_package(
        loaded,
        output_dir=EXP_DIR,
        mode=PackageMode.FULL_PACKAGE,
        selection=sel,
        declarations=decl,
        source_experiment_dir=EXP_DIR,
        force=True,
    )
    print(f"Pacote de reprodutibilidade exportado ({len(manifest.exported_files)} arquivos, figuras + tabelas) em: {EXP_DIR}")

    print("=== TOP 15 CONFIGURAÇÕES (Média 5-fold GroupKFold + OOF) ===")
    print(f"{'Modelo':24s} {'Cenário':32s} {'RMSE%':>7s} {'RMSE%_OOF':>9s} {'MAE':>7s} {'MBE':>7s} {'R2':>7s}")
    for r in linhas_csv[:15]:
        oof_str = f"{r['rmse_rel_pct_oof']:9.2f}" if r["rmse_rel_pct_oof"] is not None else "      N/A"
        print(
            f"{str(r['model_id']):24s} {str(r['scenario_id']):32s} "
            f"{r['rmse_rel_pct']:7.2f} {oof_str} "
            f"{r['mae']:7.2f} {r['mbe']:7.2f} {r['r2']:7.4f}"
        )
    print(f"\nCampeão selecionado: {m_camp} | Cenário: {sc_camp} (RMSE%={campeao['rmse_rel_pct']:.2f}%, R2={campeao['r2']:.4f})")
    if clutter_base:
        ganho_clutter = float(clutter_base["rmse_rel_pct"]) - float(campeao["rmse_rel_pct"])
        print(f"Ganho sobre Baseline Clutter Clássico: {ganho_clutter:+.2f} p.p. em RMSE%")
    print(f"Relatórios do framework salvos em: {reports_dir}")


if __name__ == "__main__":
    main()
