
"""Data-splitting strategy selection for ML experiments."""

from typing import Literal


TaskType = Literal["classification", "regression"]

CLASSIFICATION_SPLIT = "stratified"
REGRESSION_SPLIT = "random"


def select_split_strategy(task_type: TaskType) -> str:
    """Select an appropriate train-test splitting strategy."""

    if task_type == "classification":
        return CLASSIFICATION_SPLIT

    if task_type == "regression":
        return REGRESSION_SPLIT

    raise ValueError(
        f"Unsupported task type: {task_type}"
    )
