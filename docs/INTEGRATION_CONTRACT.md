# ExPi Internal Integration Contract — v1

This document defines the stable boundary between Mahi's FastAPI layer and Faizan's experiment engine. Mahi must call the public facade; API route handlers must not import deep implementation modules such as `services.ml.runner` directly.

## Public facade

Module: `backend/app/services/facade.py`

The facade exposes these functions (names and intent are fixed):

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

The first implementation may use local persistence/checkpointing. If a function needs to become asynchronous or return a job handle, both owners update this contract before coding the change.

## Shared Pydantic contracts

Location: `backend/app/contracts/`

- `datasets.py`: `DatasetColumnProfile`, `DatasetProfile`.
- `experiments.py`: `CreateExperimentInput`, `ExperimentPlan`, `PlanValidationResult`, `ExperimentSnapshot`.
- `runs.py`: `RunResult`.
- `reports.py`: `ExperimentReport`, report section models.

Both owners review these models. Faizan implements/uses engine outputs. Mahi maps them to HTTP response schemas. Do not duplicate the same concept with different field names.

## Required fields (v1)

`DatasetProfile`:

- `dataset_id: str`
- `filename: str`
- `row_count: int`
- `column_count: int`
- `duplicate_row_count: int`
- `columns: list[DatasetColumnProfile]`
- `warnings: list[str]`

`DatasetColumnProfile`:

- `name: str`
- `data_type: str`
- `missing_count: int`
- `unique_count: int`

`CreateExperimentInput`:

- `dataset_id: str`
- `target_column: str`
- `task_type: Literal["classification", "regression"]`
- `research_question: str`
- `candidate_models: list[str]`

`ExperimentPlan`:

- `target_column: str`
- `task_type: str`
- `split_strategy: str`
- `validation_method: str`
- `primary_metric: str`
- `candidate_models: list[str]`
- `random_seed: int`
- `max_runs: int`

`PlanValidationResult`:

- `is_valid: bool`
- `warnings: list[str]`
- `errors: list[str]`

`ExperimentSnapshot`:

- `experiment_id: str`
- `status: str`
- `stage: str`
- `plan: ExperimentPlan | None`
- `warnings: list[str]`

`RunResult`:

- `run_id: str`
- `experiment_id: str`
- `model_id: str`
- `status: str`
- `metrics: dict[str, float]`
- `parameters: dict[str, object]`
- `started_at: str | None`
- `finished_at: str | None`
- `error_message: str | None`

`ExperimentReport`:

- `experiment_id: str`
- `summary: str`
- `measured_results: list[dict[str, object]]`
- `warnings: list[str]`
- `limitations: list[str]`
- `interpretation: str`
- `next_experiment_hypotheses: list[str]`

## Ownership

- Faizan owns implementation under `backend/app/services/` and the correctness of engine outputs.
- Mahi owns HTTP endpoints, request/response schemas under `backend/app/schemas/`, persistence and API mapping.
- Shared contract files under `backend/app/contracts/` are modified only after both owners agree.
- `services/facade.py` is the only supported bridge from API layer to engine internals.

## Safety

The LLM returns structured proposals. The engine validates them and maps model IDs to fixed, allow-listed Python functions. Never execute LLM-generated Python, shell commands or arbitrary code.
