
"""Unit tests for persistent experiment run storage."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.contracts.runs import RunResult
from app.services.tracking.store import RunStore


class TestRunStore(unittest.TestCase):

    def setUp(self):
        self.temp_directory = TemporaryDirectory()
        self.storage_path = Path(self.temp_directory.name) / "runs"

        self.store = RunStore(self.storage_path)

        self.run = RunResult(
            run_id="run-001",
            experiment_id="experiment-001",
            model_id="dummy_baseline",
            status="completed",
            metrics={"accuracy": 0.9},
            parameters={"random_seed": 42},
            started_at="2026-12-25T10:00:00+00:00",
            finished_at="2026-12-25T10:01:00+00:00",
            error_message=None,
        )

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_save_and_retrieve_run(self):
        self.store.save_run(self.run)

        retrieved = self.store.get_run("run-001")

        self.assertEqual(retrieved.run_id, "run-001")
        self.assertEqual(retrieved.metrics["accuracy"], 0.9)
        self.assertEqual(retrieved.model_id, "dummy_baseline")

    def test_rejects_duplicate_run_id(self):
        self.store.save_run(self.run)

        with self.assertRaises(FileExistsError):
            self.store.save_run(self.run)

    def test_rejects_invalid_run_id(self):
        with self.assertRaisesRegex(ValueError, "Invalid run ID"):
            self.store.get_run("../outside")

    def test_rejects_invalid_experiment_id(self):
        invalid_run = self.run.model_copy(
            update={"experiment_id": "../outside"}
        )

        with self.assertRaisesRegex(ValueError, "Invalid experiment ID"):
            self.store.save_run(invalid_run)

    def test_retrieves_all_runs_for_experiment(self):
        second_run = self.run.model_copy(
            update={
                "run_id": "run-002",
                "model_id": "random_forest",
            }
        )

        other_experiment_run = self.run.model_copy(
            update={
                "run_id": "run-003",
                "experiment_id": "experiment-002",
            }
        )

        self.store.save_run(self.run)
        self.store.save_run(second_run)
        self.store.save_run(other_experiment_run)

        results = self.store.get_experiment_runs("experiment-001")

        self.assertEqual(len(results), 2)
        self.assertEqual(
            {result.run_id for result in results},
            {"run-001", "run-002"},
        )

    def test_rejects_missing_run(self):
        with self.assertRaises(FileNotFoundError):
            self.store.get_run("run-999")

    def test_creates_storage_directory(self):
        self.assertTrue(self.storage_path.exists())
        self.assertTrue(self.storage_path.is_dir())


if __name__ == "__main__":
    unittest.main()
