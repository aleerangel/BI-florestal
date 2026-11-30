"""Etapa 1C + Etapa 2 — Plano de preparação, visão saneada e exploração de features."""

from __future__ import annotations

import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from experimental_ml.data import create_preparation_plan, profile_dataset, sanitize_dataset
from experimental_ml.features import (
    explore_features,
    render_exploratory_redundancy_csv,
    render_exploratory_redundancy_heatmap,
    render_exploratory_report,
    render_exploratory_target_chart,
    render_exploratory_target_csv,
)

from ml.config import FIG_DIR, OUT_DIR, PREPARATION_RULES, carregar_bundle


def main() -> None:
    bundle = carregar_bundle()
    profile = profile_dataset(bundle)
    plan = create_preparation_plan(profile, PREPARATION_RULES)

    if plan.status != "READY":
        print("Atenção: há achados pendentes no PreparationPlan. Revise antes de prosseguir:")
        for item in plan.unresolved_findings:
            print(f"  - {item}")
        raise SystemExit(1)

    view = sanitize_dataset(bundle, profile, plan)
    report = explore_features(view, redundancy_threshold=0.85)
    print(report.summary(top_n=15))

    (OUT_DIR / "exploratory_target_associations.csv").write_text(
        render_exploratory_target_csv(report), encoding="utf-8"
    )
    (OUT_DIR / "exploratory_redundancy_matrix.csv").write_text(
        render_exploratory_redundancy_csv(report), encoding="utf-8"
    )
    (FIG_DIR / "exploratory_target_associations.png").write_bytes(
        render_exploratory_target_chart(report, top_n=15)
    )
    (FIG_DIR / "exploratory_redundancy_heatmap.png").write_bytes(
        render_exploratory_redundancy_heatmap(report)
    )
    (OUT_DIR / "exploratory_features.md").write_text(
        render_exploratory_report(
            report,
            fmt="markdown",
            top_n=15,
            figure_paths=(
                "figures/exploratory_target_associations.png",
                "figures/exploratory_redundancy_heatmap.png",
            ),
        ),
        encoding="utf-8",
    )
    print(f"\nRelatórios e figuras da exploração salvos em: {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
