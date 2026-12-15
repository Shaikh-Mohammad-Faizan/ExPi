
"""Cross-validation method selection for ML experiments."""

from typing import Literal


TaskType = Literal["classification", "regression"]

CLASSIFICATION_VALIDATION = "stratified_k_fold"
REGRESSION_VALIDATION = "k_fold"


def select_validation_method(task_type: TaskType) -> str:
    """Select an appropriate cross-validation method."""

    if task_type == "classification":
        return CLASSIFICATION_VALIDATION

    if task_type == "regression":
        return REGRESSION_VALIDATION

    raise ValueError(
        f"Unsupported task type: {task_type}"
    )
