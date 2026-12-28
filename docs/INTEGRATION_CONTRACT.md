# ExPi Internal Integration Contract — v2

This document defines the stable boundary between Mahi's FastAPI/application layer and Faizan's AI/ML experiment engine. The application must call the public facade; API route handlers and workers must not import deep engine implementation modules.

## 1. Ownership and boundary

- Faizan owns engine implementation under `backend/app/services/`.
- Mahi owns FastAPI routes, HTTP schemas, database implementation, repositories, application startup and worker scheduling.
- `backend/app/contracts/persistence.py` is a shared protocol. Changes require agreement from both owners.
- `backend/app/services/facade.py` is the supported application-to-engine boundary.
- The engine must not import FastAPI, SQLite implementation details, ORM models or application repositories.

## 2. Public facade — existing API

Module: `backend/app/services/facade.py`

The following eight public signatures are preserved:

```python
from pathlib import Path
from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import (
    CreateExperimentInput,
    ExperimentSnapshot,
    ExperimentPlan,
    PlanValidationResult,
)
from app.contracts.runs import RunResult
from app.contracts.reports import ExperimentReport

def profile_dataset(dataset_path: Path) -> DatasetProfile: ...

def create_experiment_plan(
    request: CreateExperimentInput,
    dataset_path: Path,
    profile: DatasetProfile,
) -> ExperimentSnapshot: ...

def validate_experiment_plan(
    plan: ExperimentPlan,
    profile: DatasetProfile,
) -> PlanValidationResult: ...

def approve_and_execute_experiment(
    experiment_id: str,
) -> ExperimentSnapshot: ...

def reject_experiment(
    experiment_id: str,
    reason: str,
) -> ExperimentSnapshot: ...

def get_experiment_snapshot(experiment_id: str) -> ExperimentSnapshot: ...

def get_experiment_runs(experiment_id: str) -> list[RunResult]: ...

def generate_experiment_report(experiment_id: str) -> ExperimentReport: ...
```

When a persistence adapter is configured, `approve_and_execute_experiment()` approves and atomically enqueues an execution attempt; it does not train models in the API request. The application worker executes the claimed attempt separately. The legacy no-adapter path remains synchronous for local/backward-compatible use and is not the durable application execution path.

## 3. Persistence-aware facade

The following engine/application lifecycle functions are also available:

```python
from app.contracts.persistence import ExecutionAttempt
from app.contracts.experiments import ExperimentSnapshot

def configure_persistence(adapter: ExperimentPersistence) -> None: ...

def configure_execution_lease(lease_seconds: int) -> None: ...

def execute_claimed_experiment(
    experiment_id: str,
    execution_id: str,
    worker_id: str,
) -> ExperimentSnapshot: ...

def renew_execution_lease(
    experiment_id: str,
    execution_id: str,
    worker_id: str,
) -> ExecutionAttempt: ...

def retry_experiment(experiment_id: str) -> ExperimentSnapshot: ...

def recover_expired_executions() -> list[ExperimentSnapshot]: ...
```

Application startup must construct the concrete adapter and call `configure_persistence(adapter)` before invoking persistence-backed facade operations. The default lease duration is 60 seconds; it can be changed with `configure_execution_lease()`. The application worker owns heartbeat scheduling. The agreed starting heartbeat interval is 20 seconds, comfortably below the default lease duration.

## 4. Persistence protocol

The shared protocol is defined in `backend/app/contracts/persistence.py`. The application adapter must implement every method on `ExperimentPersistence`:

| Method | Purpose |
|---|---|
| `create_experiment`, `get_experiment` | Create and retrieve durable experiment state |
| `get_execution_attempt` | Retrieve one execution attempt |
| `transition_status` | Version-checked experiment status transition |
| `enqueue_execution` | Atomically queue an approved experiment and create its attempt |
| `list_queued_executions` | Find attempts available for workers |
| `claim_execution` | Atomically claim an attempt and establish worker lease |
| `renew_execution_lease` | Extend a worker-owned lease |
| `save_runs`, `get_runs` | Persist and retrieve model run results |
| `complete_execution`, `fail_execution` | Finalize experiment and attempt together |
| `list_expired_executions` | Find attempts whose leases expired |
| `mark_execution_interrupted` | Revoke expired attempt and preserve existing runs |
| `retry_execution` | Create a new attempt for a failed experiment |

### Adapter invariants

1. Enforce optimistic concurrency using the version arguments.
2. Operations updating both experiment and attempt must validate and return both updated records.
3. Attempt-only operations must validate and return the updated attempt version.
4. A run ID is idempotent for identical run data; conflicting reuse must raise `PersistenceConflictError`.
5. Every persisted run must retain its `execution_id`.
6. Queueing/claiming and status transitions must be atomic at the database transaction boundary.
7. Expired execution recovery must not delete already-persisted partial runs.

## 5. Required execution lifecycle

1. The API profiles the dataset and calls `create_experiment_plan()`.
2. The facade stores the experiment, plan, validation result and dataset SHA-256 fingerprint through the configured adapter.
3. A human approves the plan. `approve_and_execute_experiment()` atomically enqueues an attempt and returns a queued snapshot.
4. The application worker obtains queued attempts, claims one with a unique `worker_id` and lease, then calls `execute_claimed_experiment()`.
5. The worker renews the lease by calling `renew_execution_lease()` on its heartbeat schedule.
6. The engine reconstructs the prepared experiment from persisted plan/validation data. It must not re-plan or regenerate the approved plan.
7. The engine verifies the dataset fingerprint before model execution.
8. Each completed model run is sent to the persistence adapter immediately through the engine callback.
9. The engine checks lease ownership between candidate models and stops safely after lease loss. A currently running model may not be immediately interruptible.
10. If at least one model run completes successfully, the experiment is finalized as completed. If no candidate completes successfully, it is finalized as failed. Failed and partial run records remain available.
11. The worker/application invokes `recover_expired_executions()` during recovery. Expired attempts are marked interrupted; their partial runs are retained.
12. A failed experiment may be retried through `retry_experiment()`, which creates a new execution ID. Previous attempts and runs remain historical records.

## 6. Error and state expectations

- Experiment statuses: `planning`, `awaiting_approval`, `queued`, `running`, `completed`, `failed`, `rejected`.
- Attempt statuses: `queued`, `running`, `completed`, `failed`, `interrupted`.
- An invalid plan currently uses the string status `validation_failed`; it is intentionally not part of the `ExperimentStatus` constants in the current persistence contract.
- A worker must not write runs or finalize an attempt after losing ownership. Stale/expired ownership errors must be treated as a revoked claim, not as permission to write failure state.
- Reports may be generated only after the experiment is completed or failed.

### Rejection-reason limitation

The public `reject_experiment(experiment_id, reason)` function validates a non-empty reason. However, the current shared persistence protocol's `transition_status()` does not accept a rejection-reason field, and `ExperimentRecord` has no dedicated rejection-reason field. In persistence-backed mode, the current facade therefore changes the status to rejected but cannot durably store the supplied reason. The application must not claim the reason was persisted. Mahi and Faizan should agree on an application-owned field or a shared-contract extension before requiring durable rejection-reason storage.

## 7. Shared Pydantic/domain contracts

Location: `backend/app/contracts/`

- `datasets.py`: `DatasetColumnProfile`, `DatasetProfile`.
- `experiments.py`: `CreateExperimentInput`, `ExperimentPlan`, `PlanValidationResult`, `ExperimentSnapshot`.
- `runs.py`: `RunResult`.
- `reports.py`: `ExperimentReport` and report section models.
- `persistence.py`: persistence protocol, records, statuses and persistence exceptions.

Both owners review shared contract changes. Do not duplicate the same concept with different field names.

## 8. Safety and research integrity

- LLM output is a structured proposal only. The engine validates it and maps model IDs to fixed, allow-listed Python functions.
- Never execute LLM-generated Python, shell commands or arbitrary code.
- Preprocessing must be fitted inside training folds/pipelines.
- Split selection must reflect data structure (stratified, group-aware or time-aware when required).
- The holdout test set must not be repeatedly used for model selection.
- Reports distinguish measured metrics, heuristic warnings, limitations and LLM-generated interpretation.
