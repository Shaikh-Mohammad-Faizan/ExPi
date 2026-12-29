"""Coordinate the structured ExPi experiment workflow."""

from collections.abc import Callable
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
from app.services.ml.executor import execute_experiment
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


def reconstruct_prepared_experiment(
    experiment_id: str,
    plan: ExperimentPlan,
    validation: PlanValidationResult,
    status: str,
) -> PreparedExperiment:
    """Rebuild execution input from persisted values without replanning."""

    if not experiment_id or not experiment_id.strip():
        raise ValueError("Experiment ID cannot be empty.")
    if status not in {"queued", "running", "approved"}:
        raise ValueError(
            f"Persisted experiment cannot execute from status '{status}'."
        )
    if not validation.is_valid:
        raise ValueError("Experiment plan failed validation and cannot execute.")

    return PreparedExperiment(
        experiment_id=experiment_id,
        plan=plan,
        validation=validation,
        status="awaiting_approval",
    )


def execute_claimed_prepared_experiment(
    prepared: PreparedExperiment,
    dataset_path: Path,
    on_run_completed: Callable[[RunResult], None],
    should_continue: Callable[[], bool],
    on_fold_completed: Callable[[dict], None] | None = None,
) -> list[RunResult]:
    """Execute a claimed persisted experiment with per-run callbacks."""

    if not prepared.validation.is_valid:
        raise ValueError("Experiment plan failed validation and cannot execute.")

    return execute_experiment(
        experiment_id=prepared.experiment_id,
        dataset_path=Path(dataset_path),
        plan=prepared.plan,
        on_run_completed=on_run_completed,
        on_fold_completed=on_fold_completed,
        should_continue=should_continue,
    )


def approve_and_execute_experiment(
    prepared: PreparedExperiment,
    dataset_path: Path,
    storage_directory: Path,
) -> list[RunResult]:
    """Execute a prepared experiment through the legacy local tracker."""

    if prepared.status != "awaiting_approval":
        raise ValueError("Experiment is not awaiting approval.")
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
