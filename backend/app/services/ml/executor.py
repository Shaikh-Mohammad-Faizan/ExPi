
"""Orchestrate model execution using the validation method in the plan."""

from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
from sklearn.model_selection import KFold, StratifiedKFold

from app.contracts.experiments import ExperimentPlan
from app.contracts.runs import RunResult
from app.services.data.loader import load_csv
from app.services.data.validation import validate_loaded_csv
from app.services.ml.evaluation import evaluate_model


N_SPLITS = 5


class ExecutionStoppedError(RuntimeError):
    """Raised when execution must stop before all candidates are run."""

    def __init__(self, message: str, completed_runs: list[RunResult]) -> None:
        super().__init__(message)
        self.completed_runs = tuple(completed_runs)


def _load_experiment_dataframe(dataset_path: Path) -> pd.DataFrame:
    """Load a structurally validated CSV into a typed DataFrame."""
    loaded = load_csv(dataset_path)
    validate_loaded_csv(loaded)

    dataframe = pd.DataFrame(loaded.rows, columns=loaded.headers)
    dataframe = dataframe.replace(r"^\s*$", pd.NA, regex=True)

    for column in dataframe.columns:
        try:
            dataframe[column] = pd.to_numeric(
                dataframe[column], errors="raise"
            )
        except (ValueError, TypeError):
            pass

    return dataframe


def _get_fold_splits(
    features: pd.DataFrame,
    target: pd.Series,
    plan: ExperimentPlan,
):
    """Generate reproducible folds according to the approved plan."""

    if plan.validation_method == "stratified_k_fold":
        if plan.task_type != "classification":
            raise ValueError(
                "Stratified K-fold is only supported for classification."
            )

        if plan.split_strategy != "stratified":
            raise ValueError(
                "Stratified K-fold requires stratified split strategy."
            )

        class_counts = target.value_counts()

        if class_counts.min() < N_SPLITS:
            raise ValueError(
                f"Five-fold stratified validation requires at least "
                f"{N_SPLITS} samples in every class. "
                f"Smallest class has {class_counts.min()} samples."
            )

        splitter = StratifiedKFold(
            n_splits=N_SPLITS,
            shuffle=True,
            random_state=plan.random_seed,
        )

        return list(splitter.split(features, target))

    if plan.validation_method == "k_fold":
        if plan.task_type != "regression":
            raise ValueError(
                "K-fold validation is only supported for regression."
            )

        if plan.split_strategy != "random":
            raise ValueError("K-fold requires random split strategy.")

        if len(features) < N_SPLITS:
            raise ValueError(
                f"K-fold requires at least {N_SPLITS} dataset rows."
            )

        splitter = KFold(
            n_splits=N_SPLITS,
            shuffle=True,
            random_state=plan.random_seed,
        )

        return list(splitter.split(features))

    raise ValueError(
        f"Unsupported validation method: {plan.validation_method}"
    )


def execute_experiment(
    experiment_id: str,
    dataset_path: Path,
    plan: ExperimentPlan,
    on_run_completed: Callable[[RunResult], None] | None = None,
    on_fold_completed: Callable[[dict], None] | None = None,
    should_continue: Callable[[], bool] | None = None,
) -> list[RunResult]:
    """Execute candidates using the approved cross-validation protocol."""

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

    if features.empty:
        raise ValueError("Dataset must contain at least one feature column.")

    if plan.task_type not in {"classification", "regression"}:
        raise ValueError(f"Unsupported task type: {plan.task_type}")

    folds = _get_fold_splits(features, target, plan)
    candidate_models = plan.candidate_models[:plan.max_runs]

    results: list[RunResult] = []

    for model_id in candidate_models:
        if should_continue is not None and not should_continue():
            raise ExecutionStoppedError(
                "Execution stopped because its lease is no longer valid.",
                results,
            )

        started_at = datetime.now(timezone.utc).isoformat()
        fold_results = []

        try:
            for fold_number, (train_indices, test_indices) in enumerate(
                folds, start=1
            ):
                if should_continue is not None and not should_continue():
                    raise ExecutionStoppedError(
                        "Execution stopped because its lease is no longer valid.",
                        results,
                    )

                X_train = features.iloc[train_indices]
                X_test = features.iloc[test_indices]
                y_train = target.iloc[train_indices]
                y_test = target.iloc[test_indices]

                metrics = evaluate_model(
                    model_id=model_id,
                    task_type=plan.task_type,
                    X_train=X_train,
                    y_train=y_train,
                    X_test=X_test,
                    y_test=y_test,
                    random_seed=plan.random_seed,
                )

                fold_results.append({
                    "fold": fold_number,
                    "training_rows": len(X_train),
                    "test_rows": len(X_test),
                    "metrics": metrics,
                })

                if on_fold_completed is not None:
                    on_fold_completed({
                        "model_id": model_id,
                        "fold": fold_number,
                        "total_folds": len(folds),
                        "completed_folds_for_model": len(fold_results),
                    })

            metric_names = fold_results[0]["metrics"].keys()

            mean_metrics = {
                metric: float(np.mean([
                    fold["metrics"][metric] for fold in fold_results
                ]))
                for metric in metric_names
            }

            std_metrics = {
                metric: float(np.std([
                    fold["metrics"][metric] for fold in fold_results
                ], ddof=1))
                for metric in metric_names
            }

            parameters = {
                "random_seed": plan.random_seed,
                "split_strategy": plan.split_strategy,
                "validation_method": plan.validation_method,
                "n_splits": len(folds),
                "fold_results": fold_results,
                "mean_metrics": mean_metrics,
                "std_metrics": std_metrics,
            }

            result = RunResult(
                run_id=str(uuid4()),
                experiment_id=experiment_id,
                model_id=model_id,
                status="completed",
                metrics=mean_metrics,
                parameters=parameters,
                started_at=started_at,
                finished_at=datetime.now(timezone.utc).isoformat(),
                error_message=None,
            )

        except ExecutionStoppedError:
            raise

        except Exception as exc:
            result = RunResult(
                run_id=str(uuid4()),
                experiment_id=experiment_id,
                model_id=model_id,
                status="failed",
                metrics={},
                parameters={
                    "random_seed": plan.random_seed,
                    "validation_method": plan.validation_method,
                    "n_splits": len(folds),
                    "fold_results": fold_results,
                },
                started_at=started_at,
                finished_at=datetime.now(timezone.utc).isoformat(),
                error_message=str(exc),
            )

        results.append(result)

        if on_run_completed is not None:
            on_run_completed(result)

    return results
