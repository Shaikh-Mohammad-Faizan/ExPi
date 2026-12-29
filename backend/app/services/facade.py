"""Public facade connecting ExPi's AI/ML services."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import (
    CreateExperimentInput,
    ExperimentPlan,
    ExperimentSnapshot,
    PlanValidationResult,
)
from app.contracts.persistence import (
    AttemptStatus,
    ConcurrentModificationError,
    ExecutionAttempt,
    ExecutionLeaseExpiredError,
    ExecutionState,
    ExperimentPersistence,
    ExperimentRecord,
    ExperimentStatus,
    InvalidExperimentStateError,
    StaleExecutionError,
)
from app.contracts.reports import ExperimentReport
from app.contracts.runs import RunResult
from app.services.agent.workflow import (
    PreparedExperiment,
    prepare_experiment,
    reconstruct_prepared_experiment,
    execute_claimed_prepared_experiment,
    approve_and_execute_experiment as execute_prepared_experiment,
)
from app.services.data.profiler import profile_dataset as run_dataset_profile
from app.services.ml.executor import ExecutionStoppedError
from app.services.protocol.plan_validator import (
    validate_experiment_plan as run_plan_validation,
)
from app.services.reporting.report_generator import (
    generate_experiment_report as build_report,
)
from app.services.tracking.metadata import calculate_dataset_fingerprint
from app.services.tracking.tracker import ExperimentTracker


EXPERIMENT_STORAGE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "experiments"
)

DEFAULT_LEASE_SECONDS = 60


@dataclass
class _ExperimentRecord:
    """Legacy in-process state retained for unconfigured/local use."""

    prepared: PreparedExperiment
    dataset_path: Path
    profile: DatasetProfile
    status: str
    warnings: list[str] = field(default_factory=list)


@dataclass
class _ExecutionRuntime:
    """Serialize lease renewal and run persistence for one worker attempt."""

    lock: RLock = field(default_factory=RLock)
    experiment_version: int = 0
    attempt_version: int = 0
    lease_expires_at: str | None = None
    lease_lost: bool = False


_EXPERIMENTS: dict[str, _ExperimentRecord] = {}
_EXPERIMENTS_LOCK = RLock()
_PERSISTENCE: ExperimentPersistence | None = None
_EXECUTION_RUNTIMES: dict[tuple[str, str], _ExecutionRuntime] = {}
_LEASE_SECONDS = DEFAULT_LEASE_SECONDS


def configure_persistence(
    adapter: ExperimentPersistence,
) -> None:
    """Configure the durable application-owned persistence adapter."""

    global _PERSISTENCE
    if adapter is None:
        raise ValueError("A persistence adapter is required.")
    with _EXPERIMENTS_LOCK:
        _PERSISTENCE = adapter


def configure_execution_lease(lease_seconds: int) -> None:
    """Set the initial and renewed execution lease duration."""

    global _LEASE_SECONDS
    if lease_seconds <= 0:
        raise ValueError("Lease duration must be greater than zero.")
    _LEASE_SECONDS = lease_seconds


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _timestamp(value: datetime | None = None) -> str:
    return (value or _now()).isoformat()


def _parse_timestamp(value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _to_snapshot(
    experiment_id: str,
    record: _ExperimentRecord,
) -> ExperimentSnapshot:
    return ExperimentSnapshot(
        experiment_id=experiment_id,
        status=record.status,
        stage=record.status,
        plan=record.prepared.plan,
        warnings=list(record.warnings)
        + list(record.prepared.validation.warnings),
    )


def _snapshot_from_record(record: ExperimentRecord) -> ExperimentSnapshot:
    return ExperimentSnapshot(
        experiment_id=record.experiment_id,
        status=record.status,
        stage=record.stage,
        plan=record.plan,
        warnings=list(record.warnings)
        + list(record.plan_validation.warnings)
        + list(record.plan_validation.errors),
    )


def _require_persistence() -> ExperimentPersistence:
    if _PERSISTENCE is None:
        raise RuntimeError(
            "Persistence has not been configured. Call configure_persistence(adapter) first."
        )
    return _PERSISTENCE


def _runtime_key(experiment_id: str, execution_id: str) -> tuple[str, str]:
    return experiment_id, execution_id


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

    if _PERSISTENCE is not None:
        now = _timestamp()
        record = ExperimentRecord(
            experiment_id=prepared.experiment_id,
            dataset_id=profile.dataset_id,
            dataset_path=str(dataset_path.resolve()),
            dataset_sha256=calculate_dataset_fingerprint(dataset_path),
            configuration=request.model_dump(mode="json"),
            dataset_profile=profile,
            plan_validation=prepared.validation,
            plan=prepared.plan,
            status=(
                ExperimentStatus.AWAITING_APPROVAL
                if prepared.validation.is_valid
                else "validation_failed"
            ),
            stage=(
                ExperimentStatus.AWAITING_APPROVAL
                if prepared.validation.is_valid
                else "validation_failed"
            ),
            warnings=tuple(prepared.validation.warnings),
            version=0,
            created_at=now,
            updated_at=now,
        )
        return _snapshot_from_record(_PERSISTENCE.create_experiment(record))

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

    return run_plan_validation(plan=plan, profile=profile)


def approve_and_execute_experiment(
    experiment_id: str,
) -> ExperimentSnapshot:
    """Approve and enqueue an experiment; workers execute it separately."""

    if _PERSISTENCE is not None:
        adapter = _PERSISTENCE
        record = adapter.get_experiment(experiment_id)
        if record.status != ExperimentStatus.AWAITING_APPROVAL:
            raise InvalidExperimentStateError(
                f"Experiment cannot be approved from status '{record.status}'."
            )
        state = adapter.enqueue_execution(
            experiment_id=experiment_id,
            execution_id=str(uuid4()),
            expected_experiment_version=record.version,
            created_at=_timestamp(),
        )
        return _snapshot_from_record(state.experiment)

    with _EXPERIMENTS_LOCK:
        record = _EXPERIMENTS.get(experiment_id)
        if record is None:
            raise KeyError(f"Experiment '{experiment_id}' was not found.")
        if record.status != "awaiting_approval":
            raise ValueError(
                f"Experiment cannot be approved from status '{record.status}'."
            )
        record.status = "executing"

    try:
        execute_prepared_experiment(
            prepared=record.prepared,
            dataset_path=record.dataset_path,
            storage_directory=EXPERIMENT_STORAGE / experiment_id,
        )
        tracker = ExperimentTracker(EXPERIMENT_STORAGE / experiment_id)
        runs = tracker.get_experiment_runs(experiment_id)
        with _EXPERIMENTS_LOCK:
            record.status = (
                "completed"
                if any(run.status == "completed" for run in runs)
                else "execution_failed"
            )
        return _to_snapshot(experiment_id, record)
    except Exception as exc:
        with _EXPERIMENTS_LOCK:
            record.status = "execution_failed"
            record.warnings.append(f"Experiment execution failed: {exc}")
        raise


def execute_claimed_experiment(
    experiment_id: str,
    execution_id: str,
    worker_id: str,
) -> ExperimentSnapshot:
    """Execute an attempt already claimed by the application worker."""

    adapter = _require_persistence()
    key = _runtime_key(experiment_id, execution_id)
    # Serialize initial state reads/runtime registration with pre-runtime
    # heartbeat renewals. Otherwise a renewal can advance the attempt version
    # after it is read but before the runtime is registered, leaving the
    # runtime with a stale version for its first run write.
    with _EXPERIMENTS_LOCK:
        state = adapter.get_execution_attempt(experiment_id, execution_id)
        experiment = adapter.get_experiment(experiment_id)

        if state.status != AttemptStatus.RUNNING or state.worker_id != worker_id:
            raise StaleExecutionError(
                "The supplied worker does not own this running execution."
            )
        if experiment.current_execution_id != execution_id:
            raise StaleExecutionError("Execution is no longer current.")

        runtime = _ExecutionRuntime(
            experiment_version=experiment.version,
            attempt_version=state.version,
            lease_expires_at=state.lease_expires_at,
        )
        _EXECUTION_RUNTIMES[key] = runtime

    dataset_path = Path(experiment.dataset_path)
    try:
        prepared = reconstruct_prepared_experiment(
            experiment_id=experiment_id,
            plan=experiment.plan,
            validation=experiment.plan_validation,
            status=experiment.status,
        )

        from app.services.tracking.metadata import verify_dataset_fingerprint
        verify_dataset_fingerprint(dataset_path, experiment.dataset_sha256)

        def lease_is_valid() -> bool:
            with runtime.lock:
                if runtime.lease_lost:
                    return False
                expiry = _parse_timestamp(runtime.lease_expires_at)
                if expiry is None or expiry <= _now():
                    runtime.lease_lost = True
                    return False
                return True

        def persist_run(run: RunResult) -> None:
            with runtime.lock:
                if runtime.lease_lost:
                    raise StaleExecutionError(
                        "Execution lease was lost; refusing to persist another run."
                    )
                expiry = _parse_timestamp(runtime.lease_expires_at)
                if expiry is None or expiry <= _now():
                    runtime.lease_lost = True
                    raise ExecutionLeaseExpiredError(
                        "Execution lease expired before run persistence."
                    )
                try:
                    saved = adapter.save_runs(
                        experiment_id=experiment_id,
                        execution_id=execution_id,
                        worker_id=worker_id,
                        expected_attempt_version=runtime.attempt_version,
                        runs=[run],
                        persisted_at=_timestamp(),
                    )
                except (StaleExecutionError, ExecutionLeaseExpiredError):
                    runtime.lease_lost = True
                    raise
                runtime.attempt_version = saved.attempt.version

        def persist_progress(progress: dict) -> None:
            with runtime.lock:
                if runtime.lease_lost:
                    raise StaleExecutionError(
                        "Execution lease was lost; refusing to persist progress."
                    )

                expiry = _parse_timestamp(runtime.lease_expires_at)
                if expiry is None or expiry <= _now():
                    runtime.lease_lost = True
                    raise ExecutionLeaseExpiredError(
                        "Execution lease expired before progress persistence."
                    )

                try:
                    adapter.update_execution_progress(
                        experiment_id=experiment_id,
                        execution_id=execution_id,
                        worker_id=worker_id,
                        progress_data={
                            **progress,
                            "recorded_at": _timestamp(),
                        },
                        updated_at=_timestamp(),
                    )
                except (StaleExecutionError, ExecutionLeaseExpiredError):
                    runtime.lease_lost = True
                    raise

        try:
            runs = execute_claimed_prepared_experiment(
                prepared=prepared,
                dataset_path=dataset_path,
                on_run_completed=persist_run,
                should_continue=lease_is_valid,
                on_fold_completed=persist_progress,
            )
        except ExecutionStoppedError:
            runtime.lease_lost = True
            raise

        with runtime.lock:
            if runtime.lease_lost or not lease_is_valid():
                raise StaleExecutionError(
                    "Execution ownership was lost before finalization."
                )

            finished_at = _timestamp()
            if any(run.status == "completed" for run in runs):
                finalized = adapter.complete_execution(
                    experiment_id=experiment_id,
                    execution_id=execution_id,
                    worker_id=worker_id,
                    expected_experiment_version=runtime.experiment_version,
                    expected_attempt_version=runtime.attempt_version,
                    finished_at=finished_at,
                )
            else:
                finalized = adapter.fail_execution(
                    experiment_id=experiment_id,
                    execution_id=execution_id,
                    worker_id=worker_id,
                    expected_experiment_version=runtime.experiment_version,
                    expected_attempt_version=runtime.attempt_version,
                    finished_at=finished_at,
                    error_message="No candidate model completed successfully.",
                )

            runtime.experiment_version = finalized.experiment.version
            runtime.attempt_version = finalized.attempt.version
            return _snapshot_from_record(finalized.experiment)

    except (StaleExecutionError, ExecutionLeaseExpiredError, ExecutionStoppedError):
        raise
    except Exception as exc:
        with runtime.lock:
            if runtime.lease_lost:
                raise StaleExecutionError(
                    "Execution ownership was lost; failure was not written by this worker."
                ) from exc
            try:
                failed = adapter.fail_execution(
                    experiment_id=experiment_id,
                    execution_id=execution_id,
                    worker_id=worker_id,
                    expected_experiment_version=runtime.experiment_version,
                    expected_attempt_version=runtime.attempt_version,
                    finished_at=_timestamp(),
                    error_message=str(exc),
                )
                runtime.experiment_version = failed.experiment.version
                runtime.attempt_version = failed.attempt.version
            except (StaleExecutionError, ExecutionLeaseExpiredError):
                runtime.lease_lost = True
                raise StaleExecutionError(
                    "Execution ownership was lost; failure could not be finalized."
                ) from exc
        raise
    finally:
        with _EXPERIMENTS_LOCK:
            _EXECUTION_RUNTIMES.pop(key, None)


def renew_execution_lease(
    experiment_id: str,
    execution_id: str,
    worker_id: str,
) -> ExecutionAttempt:
    """Renew the lease for a worker-owned execution."""

    adapter = _require_persistence()
    key = _runtime_key(experiment_id, execution_id)
    with _EXPERIMENTS_LOCK:
        runtime = _EXECUTION_RUNTIMES.get(key)
        if runtime is None:
            # Keep the pre-runtime read + renewal atomic with respect to
            # execute_claimed_experiment() registering its runtime.
            attempt = adapter.get_execution_attempt(experiment_id, execution_id)
            if attempt.status != AttemptStatus.RUNNING or attempt.worker_id != worker_id:
                raise StaleExecutionError(
                    "The supplied worker does not own this execution."
                )
            lease_until = _timestamp(_now() + timedelta(seconds=_LEASE_SECONDS))
            return adapter.renew_execution_lease(
                experiment_id=experiment_id,
                execution_id=execution_id,
                worker_id=worker_id,
                lease_expires_at=lease_until,
                expected_attempt_version=attempt.version,
                renewed_at=_timestamp(),
            )

    with runtime.lock:
        if runtime.lease_lost:
            raise StaleExecutionError("Execution lease has already been lost.")
        try:
            renewed = adapter.renew_execution_lease(
                experiment_id=experiment_id,
                execution_id=execution_id,
                worker_id=worker_id,
                lease_expires_at=_timestamp(_now() + timedelta(seconds=_LEASE_SECONDS)),
                expected_attempt_version=runtime.attempt_version,
                renewed_at=_timestamp(),
            )
        except (StaleExecutionError, ExecutionLeaseExpiredError):
            runtime.lease_lost = True
            raise
        runtime.attempt_version = renewed.version
        runtime.lease_expires_at = renewed.lease_expires_at
        return renewed


def retry_experiment(experiment_id: str) -> ExperimentSnapshot:
    """Create a new queued attempt for a failed experiment."""

    adapter = _require_persistence()
    record = adapter.get_experiment(experiment_id)
    state = adapter.retry_execution(
        experiment_id=experiment_id,
        expected_experiment_version=record.version,
        new_execution_id=str(uuid4()),
        created_at=_timestamp(),
    )
    return _snapshot_from_record(state.experiment)


def recover_expired_executions() -> list[ExperimentSnapshot]:
    """Mark expired worker attempts interrupted without deleting partial runs."""

    adapter = _require_persistence()
    recovered: list[ExperimentSnapshot] = []
    for state in adapter.list_expired_executions(now=_timestamp()):
        try:
            interrupted = adapter.mark_execution_interrupted(
                experiment_id=state.experiment.experiment_id,
                execution_id=state.attempt.execution_id,
                expected_experiment_version=state.experiment.version,
                expected_attempt_version=state.attempt.version,
                interrupted_at=_timestamp(),
                reason="Execution lease expired; worker ownership was revoked.",
            )
        except (
            StaleExecutionError,
            ExecutionLeaseExpiredError,
            ConcurrentModificationError,
        ):
            continue
        recovered.append(_snapshot_from_record(interrupted.experiment))
    return recovered


def reject_experiment(
    experiment_id: str,
    reason: str,
) -> ExperimentSnapshot:
    """Reject an experiment awaiting human approval."""

    if not reason or not reason.strip():
        raise ValueError("A rejection reason is required.")

    if _PERSISTENCE is not None:
        record = _PERSISTENCE.get_experiment(experiment_id)
        rejected = _PERSISTENCE.transition_status(
            experiment_id=experiment_id,
            expected_status=ExperimentStatus.AWAITING_APPROVAL,
            new_status=ExperimentStatus.REJECTED,
            expected_experiment_version=record.version,
            updated_at=_timestamp(),
            stage=ExperimentStatus.REJECTED,
        )
        return _snapshot_from_record(rejected)

    with _EXPERIMENTS_LOCK:
        record = _EXPERIMENTS.get(experiment_id)
        if record is None:
            raise KeyError(f"Experiment '{experiment_id}' was not found.")
        if record.status != "awaiting_approval":
            raise ValueError(
                f"Experiment cannot be rejected from status '{record.status}'."
            )
        record.status = "rejected"
        record.warnings.append(f"Experiment rejected: {reason.strip()}")
        return _to_snapshot(experiment_id, record)


def get_experiment_snapshot(
    experiment_id: str,
) -> ExperimentSnapshot:
    """Retrieve the current experiment snapshot from its source of truth."""

    if _PERSISTENCE is not None:
        return _snapshot_from_record(_PERSISTENCE.get_experiment(experiment_id))

    with _EXPERIMENTS_LOCK:
        record = _EXPERIMENTS.get(experiment_id)
        if record is None:
            raise KeyError(f"Experiment '{experiment_id}' was not found.")
        return _to_snapshot(experiment_id, record)


def get_execution_progress(experiment_id: str) -> dict | None:
    """Retrieve the latest persisted execution progress."""
    if not experiment_id or not experiment_id.strip():
        raise ValueError("Experiment ID cannot be empty.")

    return _require_persistence().get_execution_progress(experiment_id)


def get_experiment_runs(
    experiment_id: str,
) -> list[RunResult]:
    """Retrieve recorded model runs for an experiment."""

    if not experiment_id or not experiment_id.strip():
        raise ValueError("Experiment ID cannot be empty.")

    if _PERSISTENCE is not None:
        return [persisted.run for persisted in _PERSISTENCE.get_runs(experiment_id)]

    tracker = ExperimentTracker(EXPERIMENT_STORAGE / experiment_id)
    return tracker.get_experiment_runs(experiment_id)


def generate_experiment_report(
    experiment_id: str,
) -> ExperimentReport:
    """Generate a research report from persisted experiment runs."""

    if _PERSISTENCE is not None:
        record = _PERSISTENCE.get_experiment(experiment_id)
        if record.status not in {
            ExperimentStatus.COMPLETED,
            ExperimentStatus.FAILED,
        }:
            raise ValueError("A report can only be generated after execution.")
        primary_metric = record.plan.primary_metric
    else:
        with _EXPERIMENTS_LOCK:
            record = _EXPERIMENTS.get(experiment_id)
            if record is None:
                raise KeyError(f"Experiment '{experiment_id}' was not found.")
            if record.status not in {"completed", "execution_failed"}:
                raise ValueError("A report can only be generated after execution.")
            primary_metric = record.prepared.plan.primary_metric

    return build_report(
        experiment_id=experiment_id,
        runs=get_experiment_runs(experiment_id),
        primary_metric=primary_metric,
    )
