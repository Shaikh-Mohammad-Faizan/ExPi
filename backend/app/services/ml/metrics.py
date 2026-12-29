"""Evaluation metrics for classification and regression experiments."""

from typing import Literal

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)

TaskType = Literal["classification", "regression"]


def calculate_metrics(
    y_true,
    y_pred,
    task_type: TaskType,
) -> dict[str, float]:
    """Calculate appropriate evaluation metrics for model predictions.

    Classification:
        Accuracy, weighted precision, weighted recall, weighted F1.

    Regression:
        MAE, MSE, RMSE, R2.

    Both inputs must be non-empty, one-dimensional arrays of equal length.
    """

    if task_type not in {"classification", "regression"}:
        raise ValueError(f"Unsupported task type: {task_type}")

    actual = np.asarray(y_true)
    predicted = np.asarray(y_pred)

    if actual.ndim != 1 or predicted.ndim != 1:
        raise ValueError("Targets and predictions must be one-dimensional.")

    if len(actual) == 0 or len(predicted) == 0:
        raise ValueError("Targets and predictions cannot be empty.")

    if len(actual) != len(predicted):
        raise ValueError(
            "Targets and predictions must have the same number of values."
        )

    if pd.isna(actual).any() or pd.isna(predicted).any():
        raise ValueError("Targets and predictions cannot contain missing values.")

    if task_type == "classification":
        metrics = {
            "accuracy": float(accuracy_score(actual, predicted)),
            "precision": float(
                precision_score(
                    actual,
                    predicted,
                    average="weighted",
                    zero_division=0,
                )
            ),
            "recall": float(
                recall_score(
                    actual,
                    predicted,
                    average="weighted",
                    zero_division=0,
                )
            ),
            "f1": float(
                f1_score(
                    actual,
                    predicted,
                    average="weighted",
                    zero_division=0,
                )
            ),
        }

    else:
        try:
            actual = actual.astype(float)
            predicted = predicted.astype(float)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "Regression targets and predictions must be numeric."
            ) from exc

        if not np.isfinite(actual).all() or not np.isfinite(predicted).all():
            raise ValueError(
                "Regression targets and predictions must be finite numbers."
            )

        if len(actual) < 2:
            raise ValueError(
                "Regression evaluation requires at least two observations."
            )

        mse = float(mean_squared_error(actual, predicted))

        metrics = {
            "mae": float(mean_absolute_error(actual, predicted)),
            "mse": mse,
            "rmse": float(np.sqrt(mse)),
            "r2": float(r2_score(actual, predicted)),
        }

    if not all(np.isfinite(value) for value in metrics.values()):
        raise ValueError("Metric calculation produced a non-finite result.")

    return metrics