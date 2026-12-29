
"""Create structured ML experiment plans from user requests."""

from pathlib import Path

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import (
    CreateExperimentInput,
    ExperimentPlan,
)
from app.services.protocol.splitting import select_split_strategy
from app.services.protocol.validation import select_validation_method


DEFAULT_RANDOM_SEED = 42


def create_experiment_plan(
    request: CreateExperimentInput,
    dataset_path: Path,
    profile: DatasetProfile,
) -> ExperimentPlan:
    """Convert a structured experiment request into an ML plan."""

    dataset_path = Path(dataset_path)

    if request.dataset_id != profile.dataset_id:
        raise ValueError(
            "Request dataset ID does not match the dataset profile."
        )

    if dataset_path.parent.name != request.dataset_id:
        raise ValueError(
            "Dataset path does not match the requested dataset ID."
        )

    if dataset_path.name != profile.filename:
        raise ValueError(
            "Dataset filename does not match the dataset profile."
        )

    if request.target_column not in {
        column.name for column in profile.columns
    }:
        raise ValueError(
            f"Target column '{request.target_column}' "
            "does not exist in the dataset."
        )

    if request.task_type == "classification":
        primary_metric = "accuracy"
    elif request.task_type == "regression":
        primary_metric = "mae"
    else:
        raise ValueError(
            f"Unsupported task type: {request.task_type}"
        )

    return ExperimentPlan(
        target_column=request.target_column,
        task_type=request.task_type,
        split_strategy=select_split_strategy(request.task_type),
        validation_method=select_validation_method(request.task_type),
        primary_metric=primary_metric,
        candidate_models=request.candidate_models,
        random_seed=DEFAULT_RANDOM_SEED,
        max_runs=max(1, len(request.candidate_models)),
    )
