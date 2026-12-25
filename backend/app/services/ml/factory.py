
"""Factory for creating approved scikit-learn estimators."""

from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)

from app.services.ml.registry import get_model_spec


def create_model(
    model_id: str,
    task_type: str,
    random_seed: int = 42,
):
    """Create an approved estimator for classification or regression."""

    model_spec = get_model_spec(model_id)

    if task_type not in model_spec.supported_tasks:
        raise ValueError(
            f"Model '{model_id}' does not support task '{task_type}'."
        )

    if task_type not in {"classification", "regression"}:
        raise ValueError(f"Unsupported task type: {task_type}")

    if random_seed < 0:
        raise ValueError("Random seed must be zero or greater.")

    if model_id == "dummy_baseline":
        if task_type == "classification":
            return DummyClassifier(strategy="prior")

        return DummyRegressor(strategy="mean")

    if model_id == "random_forest":
        if task_type == "classification":
            return RandomForestClassifier(
                n_estimators=100,
                random_state=random_seed,
                n_jobs=-1,
            )

        return RandomForestRegressor(
            n_estimators=100,
            random_state=random_seed,
            n_jobs=-1,
        )

    if model_id == "hist_gradient_boosting":
        if task_type == "classification":
            return HistGradientBoostingClassifier(
                random_state=random_seed,
            )

        return HistGradientBoostingRegressor(
            random_state=random_seed,
        )

    raise ValueError(f"Unsupported model ID: {model_id}")
