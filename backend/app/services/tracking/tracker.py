
"""Coordinate experiment execution and persistent run tracking."""

import json
import re
from pathlib import Path

from app.contracts.experiments import ExperimentPlan
from app.contracts.runs import RunResult
from app.services.ml.executor import execute_experiment
from app.services.tracking.metadata import build_run_metadata
from app.services.tracking.store import RunStore


def _validate_run_id(run_id: str) -> None:
    """Validate a run ID before using it in a file path."""

    if not run_id or not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("Invalid run ID.")


class ExperimentTracker:
    """Persist run results and their reproducibility metadata."""

    def __init__(self, storage_directory: Path) -> None:
        self.storage_directory = Path(storage_directory)

        self.run_store = RunStore(
            self.storage_directory / "runs"
        )

        self.metadata_directory = (
            self.storage_directory / "metadata"
        )
        self.metadata_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    def record_run(
        self,
        dataset_path: Path,
        plan: ExperimentPlan,
        run: RunResult,
    ) -> dict[str, object]:
        """Persist a run and its associated metadata."""

        _validate_run_id(run.run_id)

        metadata_path = (
            self.metadata_directory / f"{run.run_id}.json"
        )

        if metadata_path.exists():
            raise FileExistsError(
                f"Metadata for run '{run.run_id}' already exists."
            )

        metadata = build_run_metadata(
            dataset_path=dataset_path,
            plan=plan,
            run_result=run,
        )

        # Save the run first. The metadata file is written separately.
        self.run_store.save_run(run)

        with metadata_path.open(
            "x",
            encoding="utf-8",
        ) as file:
            json.dump(
                metadata,
                file,
                indent=2,
                ensure_ascii=False,
            )

        return metadata

    def get_run(self, run_id: str) -> RunResult:
        """Retrieve a previously recorded run."""

        return self.run_store.get_run(run_id)

    def get_experiment_runs(
        self,
        experiment_id: str,
    ) -> list[RunResult]:
        """Retrieve all recorded runs for an experiment."""

        return self.run_store.get_experiment_runs(experiment_id)

    def get_run_metadata(
        self,
        run_id: str,
    ) -> dict[str, object]:
        """Retrieve reproducibility metadata for a run."""

        _validate_run_id(run_id)

        metadata_path = (
            self.metadata_directory / f"{run_id}.json"
        )

        if not metadata_path.exists():
            raise FileNotFoundError(
                f"Metadata for run '{run_id}' was not found."
            )

        with metadata_path.open("r", encoding="utf-8") as file:
            return json.load(file)


def execute_and_track_experiment(
    experiment_id: str,
    dataset_path: Path,
    plan: ExperimentPlan,
    storage_directory: Path,
) -> list[RunResult]:
    """Execute an experiment and persist all resulting runs.

    The caller must validate the plan and obtain human approval
    before calling this function.
    """

    tracker = ExperimentTracker(storage_directory)

    runs = execute_experiment(
        experiment_id=experiment_id,
        dataset_path=dataset_path,
        plan=plan,
    )

    for run in runs:
        tracker.record_run(
            dataset_path=dataset_path,
            plan=plan,
            run=run,
        )

    return runs
