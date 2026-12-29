"""Build reproducibility metadata for experiment runs."""

import hashlib
import platform
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from app.contracts.experiments import ExperimentPlan
from app.contracts.runs import RunResult


def calculate_dataset_fingerprint(dataset_path: Path) -> str:
    """Calculate the SHA-256 fingerprint of a dataset file."""

    dataset_path = Path(dataset_path)

    if not dataset_path.exists():
        raise FileNotFoundError(
            f"Dataset file does not exist: {dataset_path}"
        )

    if not dataset_path.is_file():
        raise ValueError("Dataset path must point to a file.")

    sha256 = hashlib.sha256()

    with dataset_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def verify_dataset_fingerprint(
    dataset_path: Path,
    expected_fingerprint: str,
) -> str:
    """Verify that a dataset still matches its planning-time fingerprint."""

    actual_fingerprint = calculate_dataset_fingerprint(dataset_path)

    if actual_fingerprint != expected_fingerprint:
        raise ValueError(
            "Dataset fingerprint mismatch: the dataset has changed "
            "since the experiment was planned."
        )

    return actual_fingerprint


def _get_package_version(package_name: str) -> str:
    """Return an installed package version."""

    try:
        return version(package_name)
    except PackageNotFoundError:
        return "not-installed"


def build_run_metadata(
    dataset_path: Path,
    plan: ExperimentPlan,
    run_result: RunResult,
) -> dict[str, object]:
    """Build serializable reproducibility metadata for a model run."""

    if run_result.experiment_id.strip() == "":
        raise ValueError("Run experiment ID cannot be empty.")

    if run_result.model_id not in plan.candidate_models:
        raise ValueError(
            "Run model ID is not included in the experiment plan."
        )

    if run_result.experiment_id == "":
        raise ValueError("Run experiment ID cannot be empty.")

    return {
        "experiment_id": run_result.experiment_id,
        "run_id": run_result.run_id,
        "model_id": run_result.model_id,
        "run_status": run_result.status,
        "dataset_fingerprint": calculate_dataset_fingerprint(
            dataset_path
        ),
        "task_type": plan.task_type,
        "random_seed": plan.random_seed,
        "split_strategy": plan.split_strategy,
        "validation_method": plan.validation_method,
        "parameters": run_result.parameters,
        "metrics": run_result.metrics,
        "timestamps": {
            "started_at": run_result.started_at,
            "finished_at": run_result.finished_at,
        },
        "environment": {
            "python": platform.python_version(),
            "pandas": _get_package_version("pandas"),
            "scikit_learn": _get_package_version("scikit-learn"),
        },
    }
