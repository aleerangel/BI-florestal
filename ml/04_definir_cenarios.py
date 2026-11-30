"""Etapa 3 — Definição e validação dos cenários de features para modelagem."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from experimental_ml.data import create_preparation_plan, profile_dataset, sanitize_dataset
from experimental_ml.features import (
    FeatureScenario,
    ScenarioMode,
    load_scenarios,
    save_scenarios,
    validate_scenarios,
)

from ml.config import OUT_DIR, PREPARATION_RULES, carregar_bundle

FLORESTAIS_ORIGINAIS: tuple[str, ...] = (
    "PROJETO",
    "ROT",
    "CICLO",
    "MG",
    "ESPACAMENTO",
    "idade1",
    "idade2",
    "dap_medio1",
    "dap_std1",
    "dap_min1",
    "dap_max1",
    "alt_media1",
    "ht_min1",
    "ht_max1",
    "hd1",
    "ba1",
    "nha1",
    "volumeha1",
)

CLIMATICAS_ORIGINAIS: tuple[str, ...] = (
    "pr_acum",
    "et_acum",
    "tmax_media",
    "tmin_media",
    "rh_media",
    "rs_media",
    "u2_media",
)


def _carregar_top_k_eda(k: int) -> tuple[str, ...]:
    """Lê as Top-K features do ranking gerado na Etapa 2 (exploratory_target_associations.csv)."""
    csv_path = OUT_DIR / "exploratory_target_associations.csv"
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Ranking EDA não encontrado em {csv_path}. Execute ml/03_explorar_features.py antes."
        )
    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        features = [row["feature"] for row in reader]
    return tuple(features[:k])


def main() -> None:
    bundle = carregar_bundle()
    profile = profile_dataset(bundle)
    plan = create_preparation_plan(profile, PREPARATION_RULES)
    if plan.status != "READY":
        raise SystemExit(f"PreparationPlan não está READY: {plan.unresolved_findings}")

    view = sanitize_dataset(bundle, profile, plan)
    top_15_eda = _carregar_top_k_eda(15)
    top_5_eda = top_15_eda[:5]

    cenarios_definidos = [
        FeatureScenario(
            scenario_id="florestal_classico_originais",
            name="Florestal Clássico (Originais)",
            description="Variáveis dendrométricas e cadastrais originais do inventário em t1 + idade2",
            scientific_justification="Baseline biométrico clássico sem variáveis derivadas ou climáticas",
            mode=ScenarioMode.FIXED,
            selected_features=FLORESTAIS_ORIGINAIS,
        ),
        FeatureScenario(
            scenario_id="florestal_climatico_originais",
            name="Florestal + Climático (Originais)",
            description="Variáveis florestais originais acrescidas das 7 variáveis climáticas diretas no intervalo [t1, t2]",
            scientific_justification="Avalia o ganho preditivo do clima bruto sobre o baseline florestal",
            mode=ScenarioMode.FIXED,
            selected_features=FLORESTAIS_ORIGINAIS + CLIMATICAS_ORIGINAIS,
        ),
        FeatureScenario(
            scenario_id="florestal_climatico_calculadas",
            name="Florestal + Climático (Com Calculadas)",
            description="Conjunto completo de variáveis florestais, climáticas e índices derivados (log, razão, VPD, DTR, deltas)",
            scientific_justification="Avalia o impacto do enriquecimento biométrico e agroclimático completo",
            mode=ScenarioMode.FIXED,
            selected_features=view.candidate_feature_cols,
        ),
        FeatureScenario(
            scenario_id="top_15_eda_fixo",
            name="Top 15 do Ranking EDA (Fixo)",
            description="As 15 features com maior associação ao alvo no ranking exploratório (Etapa 2)",
            scientific_justification="Subconjunto fixo curado a partir da análise exploratória (para comparação com seleção dinâmica)",
            mode=ScenarioMode.FIXED,
            selected_features=top_15_eda,
        ),
        FeatureScenario(
            scenario_id="top_5_eda_fixo",
            name="Top 5 do Ranking EDA (Fixo)",
            description="As 5 features com maior associação ao alvo no ranking exploratório (Etapa 2)",
            scientific_justification="Subconjunto fixo parcimonioso a partir da análise exploratória (para comparação com seleção dinâmica)",
            mode=ScenarioMode.FIXED,
            selected_features=top_5_eda,
        ),
        FeatureScenario(
            scenario_id="top_15_intra_fold",
            name="Top 15 (Dinâmico Intra-Fold)",
            description="Seleção supervisionada das 15 features mais relevantes exclusivamente no treino de cada dobra",
            scientific_justification="Redução de dimensionalidade e mitigação de multicolinearidade sem data leakage",
            mode=ScenarioMode.DYNAMIC,
            strategy_name="TOP_K_RELEVANCE",
            strategy_params={"k": 15},
        ),
        FeatureScenario(
            scenario_id="top_5_intra_fold",
            name="Top 5 (Dinâmico Intra-Fold)",
            description="Seleção supervisionada das 5 features mais relevantes exclusivamente no treino de cada dobra",
            scientific_justification="Avalia parcimônia extrema com os 5 preditores mais fortes sem data leakage",
            mode=ScenarioMode.DYNAMIC,
            strategy_name="TOP_K_RELEVANCE",
            strategy_params={"k": 5},
        ),
    ]

    catalogo_cenarios = validate_scenarios(cenarios_definidos, view)
    print(f"Cenários validados: {len(catalogo_cenarios.scenarios)}")
    for sc in catalogo_cenarios.scenarios:
        detalhe = (
            f"{len(sc.selected_features)} features fixas"
            if sc.mode == ScenarioMode.FIXED
            else f"dinâmico ({sc.strategy_name}, {dict(sc.strategy_params)})"
        )
        print(f"  - [{sc.scenario_id}] {sc.name}: {detalhe}")

    scenarios_path = OUT_DIR / "scenarios.json"
    save_scenarios(catalogo_cenarios, scenarios_path, overwrite=True)
    catalogo_carregado = load_scenarios(scenarios_path)
    print(f"Catálogo salvo e recarregado com sucesso ({len(catalogo_carregado.scenarios)} cenários): {scenarios_path}")


if __name__ == "__main__":
    main()
