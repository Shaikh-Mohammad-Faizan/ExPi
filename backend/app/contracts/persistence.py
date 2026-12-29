from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import ExperimentPlan, PlanValidationResult
from app.contracts.runs import RunResult


# Exceptions
class PersistenceContractError(Exception):
    """Base exception for persistence contract failures."""


class ExperimentNotFoundError(PersistenceContractError):
    """Raised when an experiment does not exist."""


class InvalidExperimentStateError(PersistenceContractError):
    """Raised when an operation is invalid for the current experiment state."""


class ConcurrentModificationError(PersistenceContractError):
    """Raised when an optimistic-concurrency version check fails."""


class ExecutionAlreadyClaimedError(PersistenceContractError):
    """Raised when an execution is already owned by another worker."""


class DuplicateExecutionError(PersistenceContractError):
    """Raised when an execution identifier is reused."""


class ExecutionLeaseExpiredError(PersistenceContractError):
    """Raised when an execution lease has expired."""


class StaleExecutionError(PersistenceContractError):
    """Raised when a worker attempts to modify an execution it no longer owns."""


class PersistenceConflictError(PersistenceContractError):
    """Raised when an idempotency key is reused with conflicting data."""


class PersistenceError(PersistenceContractError):
    """Raised for other persistence-layer failures."""


class ExperimentStatus:
    PLANNING = "planning"
    AWAITING_APPROVAL = "awaiting_approval"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


class AttemptStatus:
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


@dataclass(frozen=True)
class ExperimentRecord:
    experiment_id: str
    dataset_id: str
    dataset_path: str
    dataset_sha256: str
    configuration: dict[str, object]
    dataset_profile: DatasetProfile
    plan_validation: PlanValidationResult
    plan: ExperimentPlan
    status: str
    stage: str
    warnings: tuple[str, ...]
    version: int
    created_at: str
    updated_at: str
    current_execution_id: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class ExecutionAttempt:
    experiment_id: str
    execution_id: str
    status: str
    version: int
    worker_id: str | None
    lease_expires_at: str | None
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    error_message: str | None = None


@dataclass(frozen=True)
class PersistedRun:
    experiment_id: str
    execution_id: str
    run: RunResult
    persisted_at: str


@dataclass(frozen=True)
class ExecutionState:
    experiment: ExperimentRecord
    attempt: ExecutionAttempt


@dataclass(frozen=True)
class SaveRunsResult:
    runs: tuple[PersistedRun, ...]
    attempt: ExecutionAttempt


class ExperimentPersistence(Protocol):
    """Storage interface shared by the engine facade and application adapter.

    Implementations must enforce optimistic concurrency using the supplied
    versions. Operations that update both experiment and attempt records
    must validate and return both updated versions. Attempt-only operations
    must validate and return the updated attempt version.
    """

    def create_experiment(self, record: ExperimentRecord) -> ExperimentRecord: ...

    def get_experiment(self, experiment_id: str) -> ExperimentRecord: ...

    def get_execution_attempt(
        self, experiment_id: str, execution_id: str
    ) -> ExecutionAttempt: ...

    def transition_status(
        self,
        experiment_id: str,
        expected_status: str,
        new_status: str,
        expected_experiment_version: int,
        updated_at: str,
        stage: str | None = None,
    ) -> ExperimentRecord: ...

    def enqueue_execution(
        self,
        experiment_id: str,
        execution_id: str,
        expected_experiment_version: int,
        created_at: str,
    ) -> ExecutionState: ...

    def list_queued_executions(
        self, limit: int = 10
    ) -> tuple[ExecutionState, ...]: ...

    def claim_execution(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        lease_expires_at: str,
        expected_experiment_version: int,
        expected_attempt_version: int,
    ) -> ExecutionState: ...

    def renew_execution_lease(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        lease_expires_at: str,
        expected_attempt_version: int,
        renewed_at: str,
    ) -> ExecutionAttempt: ...

    def save_runs(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        expected_attempt_version: int,
        runs: Sequence[RunResult],
        persisted_at: str,
    ) -> SaveRunsResult: ...

    def update_execution_progress(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        progress_data: dict,
        updated_at: str,
    ) -> dict: ...

    def get_execution_progress(
        self, experiment_id: str
    ) -> dict | None: ...

    def get_runs(self, experiment_id: str) -> tuple[PersistedRun, ...]: ...

    def complete_execution(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        expected_experiment_version: int,
        expected_attempt_version: int,
        finished_at: str,
    ) -> ExecutionState: ...

    def fail_execution(
        self,
        experiment_id: str,
        execution_id: str,
        worker_id: str,
        expected_experiment_version: int,
        expected_attempt_version: int,
        finished_at: str,
        error_message: str,
    ) -> ExecutionState: ...

    def list_expired_executions(
        self, now: str, limit: int = 10
    ) -> tuple[ExecutionState, ...]: ...

    def mark_execution_interrupted(
        self,
        experiment_id: str,
        execution_id: str,
        expected_experiment_version: int,
        expected_attempt_version: int,
        interrupted_at: str,
        reason: str,
    ) -> ExecutionState: ...

    def retry_execution(
        self,
        experiment_id: str,
        expected_experiment_version: int,
        new_execution_id: str,
        created_at: str,
    ) -> ExecutionState: ...
