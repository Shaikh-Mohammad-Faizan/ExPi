"""SQLAlchemy implementation of the shared experiment persistence contract."""

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import ExperimentPlan, PlanValidationResult
from app.contracts.persistence import (
    AttemptStatus,
    ConcurrentModificationError,
    DuplicateExecutionError,
    ExecutionAlreadyClaimedError,
    ExecutionLeaseExpiredError,
    ExecutionState,
    ExperimentNotFoundError,
    ExperimentRecord,
    ExperimentStatus,
    ExecutionAttempt as AttemptDTO,
    ExperimentPersistence,
    InvalidExperimentStateError,
    PersistedRun as PersistedRunDTO,
    PersistenceConflictError,
    SaveRunsResult,
    StaleExecutionError,
)
from app.contracts.runs import RunResult
from app.db.session import SessionLocal
from app.models.experiment import Experiment
from app.models.execution_attempt import ExecutionAttempt
from app.models.execution_progress import ExecutionProgress
from app.models.persisted_run import PersistedRun


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_time(value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _as_utc(value: datetime | None) -> datetime | None:
    """Normalize database datetimes to timezone-aware UTC."""
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _time_string(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def _json_model(value):
    if value is None:
        return None
    return value.model_dump(mode="json")


def _experiment_dto(row: Experiment) -> ExperimentRecord:
    if not all((row.dataset_profile, row.plan, row.plan_validation)):
        raise ValueError(
            f"Experiment {row.experiment_id} is missing its profile, plan, "
            "or validation data."
        )

    return ExperimentRecord(
        experiment_id=row.experiment_id,
        dataset_id=row.dataset_id,
        dataset_path=row.configuration["dataset_path"],
        dataset_sha256=row.dataset_sha256 or "",
        configuration=row.configuration,
        dataset_profile=DatasetProfile.model_validate(row.dataset_profile),
        plan_validation=PlanValidationResult.model_validate(row.plan_validation),
        plan=ExperimentPlan.model_validate(row.plan),
        status=row.status,
        stage=row.stage,
        warnings=tuple(row.warnings or []),
        version=row.version,
        created_at=_time_string(row.created_at),
        updated_at=_time_string(row.updated_at),
        current_execution_id=row.current_execution_id,
        started_at=_time_string(row.started_at),
        finished_at=_time_string(row.finished_at),
        error_message=row.error_message,
    )


def _attempt_dto(row: ExecutionAttempt) -> AttemptDTO:
    return AttemptDTO(
        experiment_id=row.experiment_id,
        execution_id=row.execution_id,
        status=row.status,
        version=row.version,
        worker_id=row.worker_id,
        lease_expires_at=_time_string(row.lease_expires_at),
        created_at=_time_string(row.created_at),
        started_at=_time_string(row.started_at),
        finished_at=_time_string(row.finished_at),
        error_message=row.error_message,
    )


def _state(session: Session, experiment_id: str, execution_id: str):
    experiment = session.get(Experiment, experiment_id)
    attempt = session.get(ExecutionAttempt, execution_id)

    if experiment is None:
        raise ExperimentNotFoundError(experiment_id)
    if attempt is None or attempt.experiment_id != experiment_id:
        raise ExperimentNotFoundError(
            f"Execution {execution_id} for experiment {experiment_id}"
        )

    return ExecutionState(
        experiment=_experiment_dto(experiment),
        attempt=_attempt_dto(attempt),
    )


class SQLiteExperimentPersistence(ExperimentPersistence):
    """Persistent adapter implementing ExperimentPersistence."""

    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def create_experiment(self, record: ExperimentRecord) -> ExperimentRecord:
        with self.session_factory() as session:
            with session.begin():
                if session.get(Experiment, record.experiment_id):
                    raise PersistenceConflictError(
                        f"Experiment already exists: {record.experiment_id}"
                    )

                session.add(
                    Experiment(
                        experiment_id=record.experiment_id,
                        dataset_id=record.dataset_id,
                        dataset_sha256=record.dataset_sha256,
                        configuration={
                            **record.configuration,
                            "dataset_path": record.dataset_path,
                        },
                        dataset_profile=_json_model(record.dataset_profile),
                        plan=_json_model(record.plan),
                        plan_validation=_json_model(record.plan_validation),
                        status=record.status,
                        stage=record.stage,
                        warnings=list(record.warnings),
                        version=record.version,
                        current_execution_id=record.current_execution_id,
                        created_at=_parse_time(record.created_at),
                        updated_at=_parse_time(record.updated_at),
                        started_at=_parse_time(record.started_at),
                        finished_at=_parse_time(record.finished_at),
                        error_message=record.error_message,
                    )
                )

            return _experiment_dto(
                session.get(Experiment, record.experiment_id)
            )

    def get_experiment(self, experiment_id: str) -> ExperimentRecord:
        with self.session_factory() as session:
            row = session.get(Experiment, experiment_id)
            if row is None:
                raise ExperimentNotFoundError(experiment_id)
            return _experiment_dto(row)

    def get_execution_attempt(
        self, experiment_id: str, execution_id: str
    ) -> AttemptDTO:
        with self.session_factory() as session:
            row = session.get(ExecutionAttempt, execution_id)
            if row is None or row.experiment_id != experiment_id:
                raise ExperimentNotFoundError(execution_id)
            return _attempt_dto(row)

    def transition_status(
        self,
        experiment_id: str,
        expected_status: str,
        new_status: str,
        expected_experiment_version: int,
        updated_at: str,
        stage: str | None = None,
    ) -> ExperimentRecord:
        with self.session_factory() as session:
            with session.begin():
                result = session.execute(
                    update(Experiment)
                    .where(
                        Experiment.experiment_id == experiment_id,
                        Experiment.status == expected_status,
                        Experiment.version == expected_experiment_version,
                    )
                    .values(
                        status=new_status,
                        stage=stage or new_status,
                        version=Experiment.version + 1,
                        updated_at=_parse_time(updated_at),
                    )
                )
                if result.rowcount != 1:
                    row = session.get(Experiment, experiment_id)
                    if row is None:
                        raise ExperimentNotFoundError(experiment_id)
                    if row.version != expected_experiment_version:
                        raise ConcurrentModificationError(experiment_id)
                    raise InvalidExperimentStateError(
                        f"Expected {expected_status}, found {row.status}"
                    )

            return _experiment_dto(session.get(Experiment, experiment_id))

    def enqueue_execution(
        self,
        experiment_id: str,
        execution_id: str,
        expected_experiment_version: int,
        created_at: str,
    ) -> ExecutionState:
        with self.session_factory() as session:
            with session.begin():
                experiment = session.get(Experiment, experiment_id)
                if experiment is None:
                    raise ExperimentNotFoundError(experiment_id)
                if experiment.version != expected_experiment_version:
                    raise ConcurrentModificationError(experiment_id)
                if experiment.status != ExperimentStatus.AWAITING_APPROVAL:
                    raise InvalidExperimentStateError(experiment.status)
                if session.get(ExecutionAttempt, execution_id):
                    raise DuplicateExecutionError(execution_id)

                result = session.execute(
                    update(Experiment)
                    .where(
                        Experiment.experiment_id == experiment_id,
                        Experiment.version == expected_experiment_version,
                        Experiment.status == ExperimentStatus.AWAITING_APPROVAL,
                    )
                    .values(
                        status=ExperimentStatus.QUEUED,
                        stage=ExperimentStatus.QUEUED,
                        current_execution_id=execution_id,
                        version=Experiment.version + 1,
                        updated_at=_parse_time(created_at),
                    )
                )
                if result.rowcount != 1:
                    raise ConcurrentModificationError(experiment_id)

                session.add(
                    ExecutionAttempt(
                        experiment_id=experiment_id,
                        execution_id=execution_id,
                        status=AttemptStatus.QUEUED,
                        version=0,
                        created_at=_parse_time(created_at),
                    )
                )

            return _state(session, experiment_id, execution_id)

    def list_queued_executions(
        self, limit: int = 10
    ) -> tuple[ExecutionState, ...]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(ExecutionAttempt)
                .where(ExecutionAttempt.status == AttemptStatus.QUEUED)
                .order_by(ExecutionAttempt.created_at)
                .limit(max(1, limit))
            ).all()

            return tuple(
                _state(session, row.experiment_id, row.execution_id)
                for row in rows
            )

    def claim_execution(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        lease_expires_at: str,
        expected_experiment_version: int,
        expected_attempt_version: int,
    ) -> ExecutionState:
        with self.session_factory() as session:
            with session.begin():
                experiment = session.get(Experiment, experiment_id)
                attempt = session.get(ExecutionAttempt, execution_id)

                if experiment is None:
                    raise ExperimentNotFoundError(experiment_id)
                if attempt is None or attempt.experiment_id != experiment_id:
                    raise ExperimentNotFoundError(execution_id)

                if experiment.version != expected_experiment_version:
                    raise ConcurrentModificationError(experiment_id)
                if attempt.version != expected_attempt_version:
                    raise ConcurrentModificationError(execution_id)
                if attempt.status != AttemptStatus.QUEUED:
                    raise ExecutionAlreadyClaimedError(execution_id)
                if experiment.status != ExperimentStatus.QUEUED:
                    raise InvalidExperimentStateError(experiment.status)

                now = _now()
                result = session.execute(
                    update(ExecutionAttempt).execution_options(synchronize_session="fetch")
                    .where(
                        ExecutionAttempt.execution_id == execution_id,
                        ExecutionAttempt.status == AttemptStatus.QUEUED,
                        ExecutionAttempt.version == expected_attempt_version,
                    )
                    .values(
                        status=AttemptStatus.RUNNING,
                        worker_id=worker_id,
                        lease_expires_at=_parse_time(lease_expires_at),
                        started_at=now,
                        version=ExecutionAttempt.version + 1,
                    )
                )
                if result.rowcount != 1:
                    raise ConcurrentModificationError(execution_id)

                result = session.execute(
                    update(Experiment)
                    .where(
                        Experiment.experiment_id == experiment_id,
                        Experiment.status == ExperimentStatus.QUEUED,
                        Experiment.version == expected_experiment_version,
                    )
                    .values(
                        status=ExperimentStatus.RUNNING,
                        stage=ExperimentStatus.RUNNING,
                        started_at=now,
                        version=Experiment.version + 1,
                        updated_at=now,
                    )
                )
                if result.rowcount != 1:
                    raise ConcurrentModificationError(experiment_id)

            return _state(session, experiment_id, execution_id)

    def renew_execution_lease(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        lease_expires_at: str,
        expected_attempt_version: int,
        renewed_at: str,
    ) -> AttemptDTO:
        with self.session_factory() as session:
            with session.begin():
                attempt = session.get(ExecutionAttempt, execution_id)
                if attempt is None or attempt.experiment_id != experiment_id:
                    raise ExperimentNotFoundError(execution_id)
                if attempt.version != expected_attempt_version:
                    raise ConcurrentModificationError(execution_id)
                if attempt.worker_id != worker_id or attempt.status != AttemptStatus.RUNNING:
                    raise StaleExecutionError(execution_id)
                if attempt.lease_expires_at is None or _as_utc(attempt.lease_expires_at) <= _parse_time(renewed_at):
                    raise ExecutionLeaseExpiredError(execution_id)

                result = session.execute(
                    update(ExecutionAttempt).execution_options(synchronize_session="fetch")
                    .where(
                        ExecutionAttempt.execution_id == execution_id,
                        ExecutionAttempt.worker_id == worker_id,
                        ExecutionAttempt.status == AttemptStatus.RUNNING,
                        ExecutionAttempt.version == expected_attempt_version,
                        ExecutionAttempt.lease_expires_at > _parse_time(renewed_at),
                    )
                    .values(
                        lease_expires_at=_parse_time(lease_expires_at),
                        version=ExecutionAttempt.version + 1,
                    )
                )
                if result.rowcount != 1:
                    raise ConcurrentModificationError(execution_id)

            return _attempt_dto(session.get(ExecutionAttempt, execution_id))

    def save_runs(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        expected_attempt_version: int,
        runs: Sequence[RunResult],
        persisted_at: str,
    ) -> SaveRunsResult:
        with self.session_factory() as session:
            with session.begin():
                attempt = session.get(ExecutionAttempt, execution_id)
                if attempt is None or attempt.experiment_id != experiment_id:
                    raise ExperimentNotFoundError(execution_id)
                now = _parse_time(persisted_at)

                if attempt.version != expected_attempt_version:
                    raise ConcurrentModificationError(execution_id)
                if attempt.worker_id != worker_id or attempt.status != AttemptStatus.RUNNING:
                    raise StaleExecutionError(execution_id)
                if attempt.lease_expires_at is None or _as_utc(attempt.lease_expires_at) <= now:
                    raise ExecutionLeaseExpiredError(execution_id)

                new_rows = []
                persisted = []

                for run in runs:
                    if run.experiment_id != experiment_id:
                        raise PersistenceConflictError(
                            "Run belongs to a different experiment."
                        )

                    data = run.model_dump(mode="json")
                    existing = session.get(PersistedRun, run.run_id)

                    if existing is not None:
                        if (
                            existing.experiment_id != experiment_id
                            or existing.execution_id != execution_id
                            or existing.run_data != data
                        ):
                            raise PersistenceConflictError(
                                f"Conflicting run ID: {run.run_id}"
                            )
                        persisted.append(
                            PersistedRunDTO(
                                experiment_id=experiment_id,
                                execution_id=execution_id,
                                run=run,
                                persisted_at=_time_string(existing.persisted_at),
                            )
                        )
                        continue

                    new_rows.append(
                        PersistedRun(
                            run_id=run.run_id,
                            experiment_id=experiment_id,
                            execution_id=execution_id,
                            run_data=data,
                            persisted_at=now,
                        )
                    )
                    persisted.append(
                        PersistedRunDTO(
                            experiment_id=experiment_id,
                            execution_id=execution_id,
                            run=run,
                            persisted_at=_time_string(now),
                        )
                    )

                if new_rows:
                    result = session.execute(
                        update(ExecutionAttempt).execution_options(synchronize_session="fetch")
                        .where(
                            ExecutionAttempt.execution_id == execution_id,
                            ExecutionAttempt.worker_id == worker_id,
                            ExecutionAttempt.status == AttemptStatus.RUNNING,
                            ExecutionAttempt.version == expected_attempt_version,
                            ExecutionAttempt.lease_expires_at > now,
                        )
                        .values(version=ExecutionAttempt.version + 1)
                    )
                    if result.rowcount != 1:
                        raise StaleExecutionError(execution_id)
                    session.add_all(new_rows)

            updated_attempt = _attempt_dto(
                session.get(ExecutionAttempt, execution_id)
            )
            return SaveRunsResult(
                runs=tuple(persisted),
                attempt=updated_attempt,
            )

    def update_execution_progress(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        progress_data: dict,
        updated_at: str,
    ) -> dict:
        """Persist progress only for the current, lease-owning worker."""
        with self.session_factory() as session:
            with session.begin():
                experiment = session.get(Experiment, experiment_id)
                attempt = session.get(ExecutionAttempt, execution_id)

                if experiment is None:
                    raise ExperimentNotFoundError(experiment_id)
                if attempt is None or attempt.experiment_id != experiment_id:
                    raise ExperimentNotFoundError(execution_id)
                if experiment.current_execution_id != execution_id:
                    raise StaleExecutionError(execution_id)
                if attempt.worker_id != worker_id or attempt.status != AttemptStatus.RUNNING:
                    raise StaleExecutionError(execution_id)

                now = _parse_time(updated_at)
                if attempt.lease_expires_at is None or _as_utc(attempt.lease_expires_at) <= now:
                    raise ExecutionLeaseExpiredError(execution_id)

                row = session.get(ExecutionProgress, execution_id)
                if row is None:
                    row = ExecutionProgress(
                        execution_id=execution_id,
                        experiment_id=experiment_id,
                        progress_data=dict(progress_data),
                        updated_at=now,
                    )
                    session.add(row)
                else:
                    if row.experiment_id != experiment_id:
                        raise PersistenceConflictError(execution_id)
                    row.progress_data = dict(progress_data)
                    row.updated_at = now

            return dict(progress_data)

    def get_execution_progress(self, experiment_id: str) -> dict | None:
        with self.session_factory() as session:
            experiment = session.get(Experiment, experiment_id)
            if experiment is None:
                raise ExperimentNotFoundError(experiment_id)
            execution_id = experiment.current_execution_id
            if not execution_id:
                return None
            row = session.get(ExecutionProgress, execution_id)
            if row is None or row.experiment_id != experiment_id:
                return None
            return dict(row.progress_data or {})

    def get_runs(self, experiment_id: str) -> tuple[PersistedRunDTO, ...]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(PersistedRun)
                .where(PersistedRun.experiment_id == experiment_id)
                .order_by(PersistedRun.persisted_at)
            ).all()

            return tuple(
                PersistedRunDTO(
                    experiment_id=row.experiment_id,
                    execution_id=row.execution_id,
                    run=RunResult.model_validate(row.run_data),
                    persisted_at=_time_string(row.persisted_at),
                )
                for row in rows
            )

    def _finish(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        expected_experiment_version: int,
        expected_attempt_version: int,
        finished_at: str,
        final_status: str,
        error_message: str | None = None,
    ) -> ExecutionState:
        with self.session_factory() as session:
            with session.begin():
                experiment = session.get(Experiment, experiment_id)
                attempt = session.get(ExecutionAttempt, execution_id)
                if experiment is None:
                    raise ExperimentNotFoundError(experiment_id)
                if attempt is None or attempt.experiment_id != experiment_id:
                    raise ExperimentNotFoundError(execution_id)
                if experiment.version != expected_experiment_version:
                    raise ConcurrentModificationError(experiment_id)
                if attempt.version != expected_attempt_version:
                    raise ConcurrentModificationError(execution_id)
                if attempt.worker_id != worker_id or attempt.status != AttemptStatus.RUNNING:
                    raise StaleExecutionError(execution_id)

                finished = _parse_time(finished_at)
                if attempt.lease_expires_at is None or _as_utc(attempt.lease_expires_at) <= finished:
                    raise ExecutionLeaseExpiredError(execution_id)

                attempt_result = session.execute(
                    update(ExecutionAttempt).execution_options(synchronize_session="fetch")
                    .where(
                        ExecutionAttempt.execution_id == execution_id,
                        ExecutionAttempt.worker_id == worker_id,
                        ExecutionAttempt.status == AttemptStatus.RUNNING,
                        ExecutionAttempt.version == expected_attempt_version,
                        ExecutionAttempt.lease_expires_at > finished,
                    )
                    .values(
                        status=final_status,
                        finished_at=finished,
                        error_message=error_message,
                        version=ExecutionAttempt.version + 1,
                    )
                )
                experiment_result = session.execute(
                    update(Experiment)
                    .where(
                        Experiment.experiment_id == experiment_id,
                        Experiment.version == expected_experiment_version,
                        Experiment.status == ExperimentStatus.RUNNING,
                        Experiment.current_execution_id == execution_id,
                    )
                    .values(
                        status=(
                            ExperimentStatus.COMPLETED
                            if final_status == AttemptStatus.COMPLETED
                            else ExperimentStatus.FAILED
                        ),
                        stage=final_status,
                        finished_at=finished,
                        error_message=error_message,
                        version=Experiment.version + 1,
                        updated_at=finished,
                    )
                )
                if attempt_result.rowcount != 1 or experiment_result.rowcount != 1:
                    raise ConcurrentModificationError(experiment_id)

            return _state(session, experiment_id, execution_id)

    def complete_execution(
        self, experiment_id, execution_id, worker_id,
        expected_experiment_version, expected_attempt_version, finished_at
    ) -> ExecutionState:
        return self._finish(
            experiment_id, execution_id, worker_id,
            expected_experiment_version, expected_attempt_version,
            finished_at, AttemptStatus.COMPLETED,
        )

    def fail_execution(
        self, experiment_id, execution_id, worker_id,
        expected_experiment_version, expected_attempt_version,
        finished_at, error_message
    ) -> ExecutionState:
        return self._finish(
            experiment_id, execution_id, worker_id,
            expected_experiment_version, expected_attempt_version,
            finished_at, AttemptStatus.FAILED, error_message,
        )

    def list_expired_executions(
        self, now: str, limit: int = 10
    ) -> tuple[ExecutionState, ...]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(ExecutionAttempt)
                .where(
                    ExecutionAttempt.status == AttemptStatus.RUNNING,
                    ExecutionAttempt.lease_expires_at <= _parse_time(now),
                )
                .order_by(ExecutionAttempt.lease_expires_at)
                .limit(max(1, limit))
            ).all()

            return tuple(
                _state(session, row.experiment_id, row.execution_id)
                for row in rows
            )

    def mark_execution_interrupted(
        self,
        experiment_id: str,
        execution_id: str,
        expected_experiment_version: int,
        expected_attempt_version: int,
        interrupted_at: str,
        reason: str,
    ) -> ExecutionState:
        with self.session_factory() as session:
            with session.begin():
                experiment = session.get(Experiment, experiment_id)
                attempt = session.get(ExecutionAttempt, execution_id)
                if experiment is None:
                    raise ExperimentNotFoundError(experiment_id)
                if attempt is None or attempt.experiment_id != experiment_id:
                    raise ExperimentNotFoundError(execution_id)
                if experiment.version != expected_experiment_version:
                    raise ConcurrentModificationError(experiment_id)
                if attempt.version != expected_attempt_version:
                    raise ConcurrentModificationError(execution_id)

                interrupted = _parse_time(interrupted_at)
                if attempt.status != AttemptStatus.RUNNING:
                    raise InvalidExperimentStateError(attempt.status)
                if attempt.lease_expires_at is None or _as_utc(attempt.lease_expires_at) > interrupted:
                    raise InvalidExperimentStateError(
                        "Execution lease has not expired."
                    )

                attempt.status = AttemptStatus.INTERRUPTED
                attempt.finished_at = interrupted
                attempt.error_message = reason
                attempt.version += 1

                experiment.status = ExperimentStatus.FAILED
                experiment.stage = AttemptStatus.INTERRUPTED
                experiment.finished_at = interrupted
                experiment.error_message = reason
                experiment.version += 1
                experiment.updated_at = interrupted

            return _state(session, experiment_id, execution_id)

    def retry_execution(
        self,
        experiment_id: str,
        expected_experiment_version: int,
        new_execution_id: str,
        created_at: str,
    ) -> ExecutionState:
        with self.session_factory() as session:
            with session.begin():
                experiment = session.get(Experiment, experiment_id)
                if experiment is None:
                    raise ExperimentNotFoundError(experiment_id)
                if experiment.version != expected_experiment_version:
                    raise ConcurrentModificationError(experiment_id)
                if experiment.status != ExperimentStatus.FAILED:
                    raise InvalidExperimentStateError(experiment.status)
                if session.get(ExecutionAttempt, new_execution_id):
                    raise DuplicateExecutionError(new_execution_id)

                created = _parse_time(created_at)
                experiment.status = ExperimentStatus.QUEUED
                experiment.stage = ExperimentStatus.QUEUED
                experiment.current_execution_id = new_execution_id
                experiment.started_at = None
                experiment.finished_at = None
                experiment.error_message = None
                experiment.version += 1
                experiment.updated_at = created

                session.add(
                    ExecutionAttempt(
                        experiment_id=experiment_id,
                        execution_id=new_execution_id,
                        status=AttemptStatus.QUEUED,
                        version=0,
                        created_at=created,
                    )
                )

            return _state(session, experiment_id, new_execution_id)
