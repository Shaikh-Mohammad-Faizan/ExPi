
"""Coordinate the structured ExPi experiment workflow."""

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import (
    CreateExperimentInput,
    ExperimentPlan,
    PlanValidationResult,
)
from app.contracts.runs import RunResult
from app.services.agent.planner import create_experiment_plan
from app.services.protocol.plan_validator import validate_experiment_plan
from app.services.tracking.tracker import execute_and_track_experiment


@dataclass(frozen=True)
class PreparedExperiment:
    """An experiment plan awaiting human approval."""

    experiment_id: str
    plan: ExperimentPlan
    validation: PlanValidationResult
    status: str


def prepare_experiment(
    request: CreateExperimentInput,
    dataset_path: Path,
    profile: DatasetProfile,
) -> PreparedExperiment:
    """Create and validate an experiment without executing it."""

    plan = create_experiment_plan(
        request=request,
        dataset_path=dataset_path,
        profile=profile,
    )

    validation = validate_experiment_plan(
        plan=plan,
        profile=profile,
    )

    status = (
        "awaiting_approval"
        if validation.is_valid
        else "validation_failed"
    )

    return PreparedExperiment(
        experiment_id=str(uuid4()),
        plan=plan,
        validation=validation,
        status=status,
    )


def approve_and_execute_experiment(
    prepared: PreparedExperiment,
    dataset_path: Path,
    storage_directory: Path,
) -> list[RunResult]:
    """Execute a prepared experiment after explicit human approval.

    Calling this function represents the approval action.
    Invalid plans cannot be executed.
    """

    if prepared.status != "awaiting_approval":
        raise ValueError(
            "Experiment is not awaiting approval."
        )

    if not prepared.validation.is_valid:
        raise ValueError(
            "Experiment plan failed validation and cannot execute."
        )

    return execute_and_track_experiment(
        experiment_id=prepared.experiment_id,
        dataset_path=dataset_path,
        plan=prepared.plan,
        storage_directory=storage_directory,
    )
