
"""Diagnostic summaries for classification and regression predictions."""

from typing import Literal

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix


TaskType = Literal["classification", "regression"]


def generate_diagnostics(
    y_true,
    y_pred,
    task_type: TaskType,
) -> dict[str, object]:
    """Generate structured diagnostics from actual and predicted values."""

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
        # Preserve first-seen order and support non-numeric class labels.
        labels = list(dict.fromkeys(
            actual.tolist() + predicted.tolist()
        ))

        matrix = confusion_matrix(
            actual,
            predicted,
            labels=labels,
        )

        actual_counts = {
            str(label): int(np.sum(actual == label))
            for label in labels
        }

        predicted_counts = {
            str(label): int(np.sum(predicted == label))
            for label in labels
        }

        return {
            "task_type": "classification",
            "class_labels": labels,
            "confusion_matrix": matrix.tolist(),
            "actual_class_counts": actual_counts,
            "predicted_class_counts": predicted_counts,
        }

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

    residuals = actual - predicted

    return {
        "task_type": "regression",
        "mean_residual": float(np.mean(residuals)),
        "residual_std": float(np.std(residuals)),
        "mean_absolute_error": float(np.mean(np.abs(residuals))),
        "maximum_absolute_error": float(np.max(np.abs(residuals))),
    }
