
"""Train and evaluate approved ML models."""

from typing import Literal

import numpy as np
import pandas as pd

from app.services.ml.metrics import calculate_metrics
from app.services.ml.pipeline import build_ml_pipeline


TaskType = Literal["classification", "regression"]


def evaluate_model(
    model_id: str,
    task_type: TaskType,
    X_train: pd.DataFrame,
    y_train,
    X_test: pd.DataFrame,
    y_test,
    random_seed: int = 42,
) -> dict[str, float]:
    """Train an approved model and evaluate it on held-out test data."""

    if not isinstance(X_train, pd.DataFrame):
        raise TypeError("Training features must be a pandas DataFrame.")

    if not isinstance(X_test, pd.DataFrame):
        raise TypeError("Test features must be a pandas DataFrame.")

    if X_train.empty or X_test.empty:
        raise ValueError("Training and test features cannot be empty.")

    if list(X_train.columns) != list(X_test.columns):
        raise ValueError(
            "Training and test features must have identical columns "
            "in the same order."
        )

    train_targets = np.asarray(y_train)
    test_targets = np.asarray(y_test)

    if train_targets.ndim != 1 or test_targets.ndim != 1:
        raise ValueError("Training and test targets must be one-dimensional.")

    if len(X_train) != len(train_targets):
        raise ValueError(
            "Training features and targets must have matching lengths."
        )

    if len(X_test) != len(test_targets):
        raise ValueError(
            "Test features and targets must have matching lengths."
        )

    if len(train_targets) == 0 or len(test_targets) == 0:
        raise ValueError("Training and test targets cannot be empty.")

    pipeline = build_ml_pipeline(
        model_id=model_id,
        task_type=task_type,
        feature_data=X_train,
        random_seed=random_seed,
    )

    pipeline.fit(X_train, train_targets)

    predictions = pipeline.predict(X_test)

    return calculate_metrics(
        y_true=test_targets,
        y_pred=predictions,
        task_type=task_type,
    )
