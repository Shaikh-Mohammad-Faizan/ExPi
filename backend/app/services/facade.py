
"""Public facade connecting ExPi's AI/ML services."""

from dataclasses import dataclass, field
from pathlib import Path
from threading import RLock

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import (
    CreateExperimentInput,
    ExperimentPlan,
    ExperimentSnapshot,
    PlanValidationResult,
)
from app.contracts.reports import ExperimentReport
from app.contracts.runs import RunResult
from app.services.agent.workflow import (
    PreparedExperiment,
    prepare_experiment,
    approve_and_execute_experiment as execute_prepared_experiment,
)
from app.services.data.profiler import profile_dataset as run_dataset_profile
from app.services.protocol.plan_validator import (
    validate_experiment_plan as run_plan_validation,
)
from app.services.reporting.report_generator import (
    generate_experiment_report as build_report,
)
from app.services.tracking.tracker import ExperimentTracker


# Local storage root for experiment runs and metadata.
EXPERIMENT_STORAGE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "experiments"
)


@dataclass
class _ExperimentRecord:
    """Internal state required to coordinate an experiment."""

    prepared: PreparedExperiment
    dataset_path: Path
    profile: DatasetProfile
    status: str
    warnings: list[str] = field(default_factory=list)


_EXPERIMENTS: dict[str, _ExperimentRecord] = {}
_EXPERIMENTS_LOCK = RLock()


def _to_snapshot(
    experiment_id: str,
    record: _ExperimentRecord,
) -> ExperimentSnapshot:
    """Convert internal experiment state into the public contract."""

    return ExperimentSnapshot(
        experiment_id=experiment_id,
        status=record.status,
        stage=record.status,
        plan=record.prepared.plan,
        warnings=list(record.warnings)
        + list(record.prepared.validation.warnings),
    )


def profile_dataset(dataset_path: Path) -> DatasetProfile:
    """Profile an uploaded CSV dataset."""

    return run_dataset_profile(Path(dataset_path))


def create_experiment_plan(
    request: CreateExperimentInput,
    dataset_path: Path,
    profile: DatasetProfile,
) -> ExperimentSnapshot:
    """Create and validate an experiment awaiting human approval."""

    dataset_path = Path(dataset_path)

    prepared = prepare_experiment(
        request=request,
        dataset_path=dataset_path,
        profile=profile,
    )

    record = _ExperimentRecord(
        prepared=prepared,
        dataset_path=dataset_path,
        profile=profile,
        status=prepared.status,
    )

    with _EXPERIMENTS_LOCK:
        _EXPERIMENTS[prepared.experiment_id] = record

    return _to_snapshot(prepared.experiment_id, record)


def validate_experiment_plan(
    plan: ExperimentPlan,
    profile: DatasetProfile,
) -> PlanValidationResult:
    """Validate a proposed experiment plan against its dataset."""

    return run_plan_validation(
        plan=plan,
        profile=profile,
    )


def approve_and_execute_experiment(
    experiment_id: str,
) -> ExperimentSnapshot:
    """Approve and execute a previously prepared experiment."""

    with _EXPERIMENTS_LOCK:
        record = _EXPERIMENTS.get(experiment_id)

        if record is None:
            raise KeyError(
                f"Experiment '{experiment_id}' was not found."
            )

        if record.status != "awaiting_approval":
            raise ValueError(
                f"Experiment cannot be approved from status "
                f"'{record.status}'."
            )

        # Reserve the experiment to prevent duplicate execution.
        record.status = "executing"

    try:
        execute_prepared_experiment(
            prepared=record.prepared,
            dataset_path=record.dataset_path,
            storage_directory=EXPERIMENT_STORAGE / experiment_id,
        )

        tracker = ExperimentTracker(
            EXPERIMENT_STORAGE / experiment_id
        )
        runs = tracker.get_experiment_runs(experiment_id)

        if any(run.status == "completed" for run in runs):
            final_status = "completed"
        else:
            final_status = "execution_failed"

        with _EXPERIMENTS_LOCK:
            record.status = final_status

        return _to_snapshot(experiment_id, record)

    except Exception as exc:
        with _EXPERIMENTS_LOCK:
            record.status = "execution_failed"
            record.warnings.append(
                f"Experiment execution failed: {exc}"
            )

        raise


def reject_experiment(
    experiment_id: str,
    reason: str,
) -> ExperimentSnapshot:
    """Reject an experiment awaiting human approval."""

    if not reason or not reason.strip():
        raise ValueError("A rejection reason is required.")

    with _EXPERIMENTS_LOCK:
        record = _EXPERIMENTS.get(experiment_id)

        if record is None:
            raise KeyError(
                f"Experiment '{experiment_id}' was not found."
            )

        if record.status != "awaiting_approval":
            raise ValueError(
                f"Experiment cannot be rejected from status "
                f"'{record.status}'."
            )

        record.status = "rejected"
        record.warnings.append(
            f"Experiment rejected: {reason.strip()}"
        )

        return _to_snapshot(experiment_id, record)


def get_experiment_snapshot(
    experiment_id: str,
) -> ExperimentSnapshot:
    """Retrieve the current in-memory experiment snapshot."""

    with _EXPERIMENTS_LOCK:
        record = _EXPERIMENTS.get(experiment_id)

        if record is None:
            raise KeyError(
                f"Experiment '{experiment_id}' was not found."
            )

        return _to_snapshot(experiment_id, record)


def get_experiment_runs(
    experiment_id: str,
) -> list[RunResult]:
    """Retrieve persisted model runs for an experiment."""

    if not experiment_id or not experiment_id.strip():
        raise ValueError("Experiment ID cannot be empty.")

    tracker = ExperimentTracker(
        EXPERIMENT_STORAGE / experiment_id
    )

    return tracker.get_experiment_runs(experiment_id)


def generate_experiment_report(
    experiment_id: str,
) -> ExperimentReport:
    """Generate a research report from an experiment's recorded runs."""

    with _EXPERIMENTS_LOCK:
        record = _EXPERIMENTS.get(experiment_id)

        if record is None:
            raise KeyError(
                f"Experiment '{experiment_id}' was not found."
            )

        if record.status not in {
            "completed",
            "execution_failed",
        }:
            raise ValueError(
                "A report can only be generated after execution."
            )

        primary_metric = record.prepared.plan.primary_metric

    runs = get_experiment_runs(experiment_id)

    return build_report(
        experiment_id=experiment_id,
        runs=runs,
        primary_metric=primary_metric,
    )
