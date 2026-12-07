"""Catálogo científico de modelos de prognose florestal (Etapa 3).

Define funções fábrica top-level serializáveis pelo `experimental-ml-framework`
e especificações completas (`ModelSpec`) alinhadas à fundamentação teórica em
`referencias/fundamentacao_modelos_prognose.md`.
"""

from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import (
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVR

from experimental_ml.models import (
    DummyBaselineModel,
    ModelCapabilities,
    ModelFamily,
    ModelSpec,
    ModelsCatalog,
    validate_models_catalog,
)


class IntraFoldMixedEncoder(BaseEstimator, TransformerMixin):
    """Codifica colunas categóricas (One-Hot) e escalona numéricas estritamente intra-fold."""

    def __init__(self, scale_numeric: bool = False) -> None:
        self.scale_numeric = scale_numeric

    def fit(self, X: np.ndarray, y: np.ndarray | None = None) -> IntraFoldMixedEncoder:
        X_arr = np.asarray(X, dtype=object)
        n_cols = X_arr.shape[1]
        self.cat_idx_: list[int] = []
        self.num_idx_: list[int] = []
        for j in range(n_cols):
            col = X_arr[:, j]
            if any(isinstance(v, str) for v in col[:50] if v is not None):
                self.cat_idx_.append(j)
            else:
                self.num_idx_.append(j)

        if self.cat_idx_:
            self.ohe_: OneHotEncoder | None = OneHotEncoder(
                handle_unknown="ignore", sparse_output=False
            )
            self.ohe_.fit(X_arr[:, self.cat_idx_].astype(str))
        else:
            self.ohe_ = None

        if self.num_idx_ and self.scale_numeric:
            self.scaler_: StandardScaler | None = StandardScaler()
            self.scaler_.fit(X_arr[:, self.num_idx_].astype(float))
        else:
            self.scaler_ = None
        return self

    def transform(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.asarray(X, dtype=object)
        parts: list[np.ndarray] = []
        if self.num_idx_:
            X_num = X_arr[:, self.num_idx_].astype(float)
            if self.scaler_ is not None:
                X_num = self.scaler_.transform(X_num)
            parts.append(X_num)
        if self.cat_idx_ and self.ohe_ is not None:
            parts.append(self.ohe_.transform(X_arr[:, self.cat_idx_].astype(str)))
        return np.hstack(parts) if parts else np.empty((X_arr.shape[0], 0), dtype=float)


def _com_prep(estimador: object, *, scale_numeric: bool) -> Pipeline:
    """Empacota o estimador com codificação intra-fold para dados mistos."""
    return Pipeline([("prep", IntraFoldMixedEncoder(scale_numeric=scale_numeric)), ("est", estimador)])


def criar_dummy_mean(seed: int | None = None) -> Pipeline:
    """Baseline nulo que prediz a média do volume na dobra de treino."""
    return _com_prep(DummyBaselineModel(strategy="mean"), scale_numeric=False)


def criar_clutter_log_ridge(seed: int | None = None) -> Pipeline:
    """Referência biométrica log-linear inspirada em Clutter (1963)."""
    return _com_prep(
        TransformedTargetRegressor(
            regressor=Ridge(alpha=1.0, random_state=seed),
            func=np.log1p,
            inverse_func=np.expm1,
        ),
        scale_numeric=True,
    )


def criar_ridge_linear(seed: int | None = None) -> Pipeline:
    """Regressão linear com penalização L2 para mitigar colinearidade."""
    return _com_prep(Ridge(alpha=10.0, random_state=seed), scale_numeric=True)


def criar_elasticnet_linear(seed: int | None = None) -> Pipeline:
    """Regressão linear esparsa (L1 + L2) para seleção implícita de atributos."""
    return _com_prep(
        ElasticNet(alpha=0.5, l1_ratio=0.5, max_iter=5000, random_state=seed),
        scale_numeric=True,
    )


def criar_svr_rbf(seed: int | None = None) -> Pipeline:
    """Support Vector Regression com kernel RBF para superfícies não-lineares."""
    return _com_prep(SVR(kernel="rbf", C=100.0, epsilon=2.0), scale_numeric=True)


def criar_mlp_ann(seed: int | None = None) -> Pipeline:
    """Rede Neural Artificial MLP (arquitetura 64-32 com early stopping)."""
    return _com_prep(
        MLPRegressor(
            hidden_layer_sizes=(64, 32),
            activation="relu",
            alpha=0.01,
            early_stopping=True,
            validation_fraction=0.1,
            n_iter_no_change=15,
            max_iter=500,
            random_state=seed,
        ),
        scale_numeric=True,
    )


def criar_random_forest(seed: int | None = None) -> Pipeline:
    """Ensemble Random Forest (bagging) robusto a colinearidade e outliers."""
    return _com_prep(
        RandomForestRegressor(n_estimators=300, min_samples_leaf=2, random_state=seed, n_jobs=-1),
        scale_numeric=False,
    )


def criar_extra_trees(seed: int | None = None) -> Pipeline:
    """Ensemble Extremely Randomized Trees para redução de variância."""
    return _com_prep(
        ExtraTreesRegressor(n_estimators=300, min_samples_leaf=2, random_state=seed, n_jobs=-1),
        scale_numeric=False,
    )


def criar_hist_gradient_boosting(seed: int | None = None) -> Pipeline:
    """Gradient Boosting baseado em histogramas para interações dendro-climáticas."""
    return _com_prep(
        HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.05, min_samples_leaf=10, random_state=seed
        ),
        scale_numeric=False,
    )


def construir_catalogo_modelos() -> ModelsCatalog:
    """Constrói e valida o catálogo completo de 9 modelos experimentais."""
    cap_padrao = ModelCapabilities(
        requires_fit=True,
        supports_predict=True,
        expected_input_types=("dense_numeric", "mixed"),
    )

    specs = [
        ModelSpec(
            model_id="dummy_mean",
            display_name="Dummy Baseline (Média)",
            family=ModelFamily.BASELINE,
            estimator_factory=criar_dummy_mean,
            capabilities=cap_padrao,
            description="Prediz a média de volumeha2 observada no treino da dobra.",
            scientific_justification="Piso nulo de referência para mensurar o ganho real dos modelos.",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="clutter_log_ridge",
            display_name="Biométrico Log-Linear (Clutter/Ridge)",
            family=ModelFamily.CLASSICAL_ML,
            estimator_factory=criar_clutter_log_ridge,
            capabilities=cap_padrao,
            description="Regressão linear regularizada sobre ln(1 + volumeha2) com retransformação exponencial.",
            scientific_justification="Referência biométrica clássica inspirada em Clutter (1963) para relações alométricas.",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="ridge_linear",
            display_name="Ridge Regression (L2)",
            family=ModelFamily.CLASSICAL_ML,
            estimator_factory=criar_ridge_linear,
            capabilities=cap_padrao,
            description="Regressão linear aditiva com penalização L2 (alpha=10).",
            scientific_justification="Controla a variância dos 233 pares colineares detectados na EDA.",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="elasticnet_linear",
            display_name="ElasticNet (L1+L2)",
            family=ModelFamily.CLASSICAL_ML,
            estimator_factory=criar_elasticnet_linear,
            capabilities=cap_padrao,
            description="Regressão linear com penalização combinada L1 e L2.",
            scientific_justification="Avalia esparsidade frente à alta cardinalidade pós-one-hot de MG e PROJETO.",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="svr_rbf",
            display_name="SVR (Kernel RBF)",
            family=ModelFamily.CLASSICAL_ML,
            estimator_factory=criar_svr_rbf,
            capabilities=cap_padrao,
            description="Support Vector Regression com kernel gaussiano RBF.",
            scientific_justification="Literatura florestal (Corte et al., 2020) para superfícies não-lineares suaves.",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="mlp_ann",
            display_name="Rede Neural Artificial (MLP)",
            family=ModelFamily.NEURAL_NETWORK,
            estimator_factory=criar_mlp_ann,
            capabilities=cap_padrao,
            description="Multilayer Perceptron (64-32 neurônios) com ReLU e early stopping.",
            scientific_justification="Referência de IA na silvicultura brasileira (Castro et al., 2013; Binoti et al., 2015).",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="random_forest",
            display_name="Random Forest",
            family=ModelFamily.CLASSICAL_ML,
            estimator_factory=criar_random_forest,
            capabilities=cap_padrao,
            description="Ensemble bagging de 300 árvores de decisão.",
            scientific_justification="Top literatura florestal com clima (Freitas et al., 2020); imune à colinearidade.",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="extra_trees",
            display_name="Extra Trees",
            family=ModelFamily.CLASSICAL_ML,
            estimator_factory=criar_extra_trees,
            capabilities=cap_padrao,
            description="Ensemble de 300 árvores extremamente aleatorizadas.",
            scientific_justification="Reduz variância em espaços mistos de variáveis contínuas e categóricas one-hot.",
            preprocessing=None,
        ),
        ModelSpec(
            model_id="hist_gradient_boosting",
            display_name="HistGradientBoosting",
            family=ModelFamily.CLASSICAL_ML,
            estimator_factory=criar_hist_gradient_boosting,
            capabilities=cap_padrao,
            description="Gradient Boosting baseado em histogramas (300 iterações, lr=0.05).",
            scientific_justification="Captura interações de alta ordem e efeito climático residual sobre o incremento.",
            preprocessing=None,
        ),
    ]

    validate_models_catalog(specs)
    return ModelsCatalog(
        models=tuple(specs),
        metadata={"n_models": len(specs), "projeto": "BI-florestal"},
    )
