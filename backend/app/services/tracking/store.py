
"""Local JSON storage for experiment run records."""

import json
import re
from pathlib import Path

from app.contracts.runs import RunResult


def _validate_identifier(identifier: str, field_name: str) -> None:
    """Reject identifiers that could escape the storage directory."""

    if not identifier or not re.fullmatch(
        r"[A-Za-z0-9_-]+",
        identifier,
    ):
        raise ValueError(f"Invalid {field_name}.")


class RunStore:
    """Store and retrieve experiment runs as JSON files."""

    def __init__(self, storage_directory: Path) -> None:
        self.storage_directory = Path(storage_directory)
        self.storage_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

    def _run_path(self, run_id: str) -> Path:
        """Resolve a run ID to its JSON file path."""

        _validate_identifier(run_id, "run ID")
        return self.storage_directory / f"{run_id}.json"

    def save_run(self, run: RunResult) -> None:
        """Persist a run without overwriting an existing run ID."""

        _validate_identifier(run.experiment_id, "experiment ID")

        path = self._run_path(run.run_id)

        if path.exists():
            raise FileExistsError(
                f"Run '{run.run_id}' already exists."
            )

        payload = run.model_dump(mode="json")

        # Exclusive creation prevents silently overwriting a run.
        with path.open("x", encoding="utf-8") as file:
            json.dump(
                payload,
                file,
                indent=2,
                ensure_ascii=False,
            )

    def get_run(self, run_id: str) -> RunResult:
        """Retrieve one persisted run."""

        path = self._run_path(run_id)

        if not path.exists():
            raise FileNotFoundError(
                f"Run '{run_id}' was not found."
            )

        with path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        return RunResult.model_validate(payload)

    def get_experiment_runs(
        self,
        experiment_id: str,
    ) -> list[RunResult]:
        """Retrieve all runs belonging to an experiment."""

        _validate_identifier(experiment_id, "experiment ID")

        runs: list[RunResult] = []

        for path in sorted(self.storage_directory.glob("*.json")):
            with path.open("r", encoding="utf-8") as file:
                payload = json.load(file)

            if payload.get("experiment_id") == experiment_id:
                runs.append(RunResult.model_validate(payload))

        return runs
