"""Orchestrate model execution for a validated experiment plan."""

from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pandas as pd
from sklearn.model_selection import train_test_split

from app.contracts.experiments import ExperimentPlan
from app.contracts.runs import RunResult
from app.services.data.loader import load_csv
from app.services.data.validation import validate_loaded_csv
from app.services.ml.evaluation import evaluate_model


TEST_SIZE = 0.2


class ExecutionStoppedError(RuntimeError):
    """Raised when an execution must stop before all candidates are run."""

    def __init__(self, message: str, completed_runs: list[RunResult]) -> None:
        super().__init__(message)
        self.completed_runs = tuple(completed_runs)


def _load_experiment_dataframe(dataset_path: Path) -> pd.DataFrame:
    """Load a structurally validated CSV into a typed DataFrame."""

    loaded = load_csv(dataset_path)
    validate_loaded_csv(loaded)

    dataframe = pd.DataFrame(
        loaded.rows,
        columns=loaded.headers,
    )

    dataframe = dataframe.replace(r"^\\s*$", pd.NA, regex=True)

    for column in dataframe.columns:
        try:
            dataframe[column] = pd.to_numeric(
                dataframe[column],
                errors="raise",
            )
        except (ValueError, TypeError):
            pass

    return dataframe


def _split_dataset(
    features: pd.DataFrame,
    target: pd.Series,
    task_type: str,
    split_strategy: str,
    random_seed: int,
):
    """Create one reproducible training and test split."""

    if split_strategy == "stratified":
        if task_type != "classification":
            raise ValueError(
                "Stratified splitting is only supported for classification."
            )
        stratify = target
    elif split_strategy == "random":
        if task_type != "regression":
            raise ValueError(
                "Random splitting is currently reserved for regression."
            )
        stratify = None
    else:
        raise ValueError(
            f"Unsupported split strategy: {split_strategy}"
        )

    return train_test_split(
        features,
        target,
        test_size=TEST_SIZE,
        random_state=random_seed,
        stratify=stratify,
    )


def execute_experiment(
    experiment_id: str,
    dataset_path: Path,
    plan: ExperimentPlan,
    on_run_completed: Callable[[RunResult], None] | None = None,
    should_continue: Callable[[], bool] | None = None,
) -> list[RunResult]:
    """Execute candidates and optionally publish each result immediately.

    Existing callers can omit the callbacks and retain the original
    list-returning behavior. A persistence callback runs after each model
    result is constructed and before the next candidate starts.
    """

    if not experiment_id.strip():
        raise ValueError("Experiment ID cannot be empty.")

    dataframe = _load_experiment_dataframe(Path(dataset_path))

    if plan.target_column not in dataframe.columns:
        raise ValueError(
            f"Target column '{plan.target_column}' does not exist."
        )

    if dataframe[plan.target_column].isna().any():
        raise ValueError(
            f"Target column '{plan.target_column}' contains missing values."
        )

    features = dataframe.drop(columns=[plan.target_column])
    target = dataframe[plan.target_column]

    if features.empty or features.shape[1] == 0:
        raise ValueError("Dataset must contain at least one feature column.")

    if plan.task_type not in {"classification", "regression"}:
        raise ValueError(f"Unsupported task type: {plan.task_type}")

    X_train, X_test, y_train, y_test = _split_dataset(
        features=features,
        target=target,
        task_type=plan.task_type,
        split_strategy=plan.split_strategy,
        random_seed=plan.random_seed,
    )

    candidate_models = plan.candidate_models[:plan.max_runs]
    results: list[RunResult] = []

    for model_id in candidate_models:
        if should_continue is not None and not should_continue():
            raise ExecutionStoppedError(
                "Execution stopped because its lease is no longer valid.",
                results,
            )

        started_at = datetime.now(timezone.utc).isoformat()
        parameters = {
            "random_seed": plan.random_seed,
            "split_strategy": plan.split_strategy,
            "test_size": TEST_SIZE,
            "training_rows": len(X_train),
            "test_rows": len(X_test),
        }

        try:
            metrics = evaluate_model(
                model_id=model_id,
                task_type=plan.task_type,
                X_train=X_train,
                y_train=y_train,
                X_test=X_test,
                y_test=y_test,
                random_seed=plan.random_seed,
            )
            result = RunResult(
                run_id=str(uuid4()),
                experiment_id=experiment_id,
                model_id=model_id,
                status="completed",
                metrics=metrics,
                parameters=parameters,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc).isoformat(),
                error_message=None,
            )
        except Exception as exc:
            result = RunResult(
                run_id=str(uuid4()),
                experiment_id=experiment_id,
                model_id=model_id,
                status="failed",
                metrics={},
                parameters=parameters,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc).isoformat(),
                error_message=str(exc),
            )

        results.append(result)

        if on_run_completed is not None:
            on_run_completed(result)

    return results
