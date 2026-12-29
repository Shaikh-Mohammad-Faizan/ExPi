
"""Unit tests for experiment tracking metadata."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.contracts.experiments import ExperimentPlan
from app.contracts.runs import RunResult
from app.services.tracking.metadata import (
    build_run_metadata,
    calculate_dataset_fingerprint,
    verify_dataset_fingerprint,
)


class TestTrackingMetadata(unittest.TestCase):

    def setUp(self):
        self.temp_directory = TemporaryDirectory()
        self.dataset_path = Path(self.temp_directory.name) / "data.csv"

        self.dataset_path.write_text(
            "age,salary,target\n"
            "20,20000,0\n"
            "30,30000,1\n",
            encoding="utf-8",
        )

        self.plan = ExperimentPlan(
            target_column="target",
            task_type="classification",
            split_strategy="stratified",
            validation_method="stratified_k_fold",
            primary_metric="accuracy",
            candidate_models=["dummy_baseline", "random_forest"],
            random_seed=42,
            max_runs=2,
        )

        self.run_result = RunResult(
            run_id="run-001",
            experiment_id="experiment-001",
            model_id="dummy_baseline",
            status="completed",
            metrics={"accuracy": 0.85},
            parameters={"random_seed": 42},
            started_at="2026-12-25T10:00:00+00:00",
            finished_at="2026-12-25T10:01:00+00:00",
            error_message=None,
        )

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_calculates_sha256_fingerprint(self):
        fingerprint = calculate_dataset_fingerprint(
            self.dataset_path
        )

        self.assertEqual(len(fingerprint), 64)
        self.assertTrue(
            all(character in "0123456789abcdef"
                for character in fingerprint)
        )

    def test_fingerprint_changes_when_dataset_changes(self):
        first_fingerprint = calculate_dataset_fingerprint(
            self.dataset_path
        )

        self.dataset_path.write_text(
            "age,salary,target\n"
            "21,21000,0\n"
            "31,31000,1\n",
            encoding="utf-8",
        )

        second_fingerprint = calculate_dataset_fingerprint(
            self.dataset_path
        )

        self.assertNotEqual(
            first_fingerprint,
            second_fingerprint,
        )

    def test_rejects_missing_dataset(self):
        missing_path = Path(self.temp_directory.name) / "missing.csv"

        with self.assertRaises(FileNotFoundError):
            calculate_dataset_fingerprint(missing_path)

    def test_builds_complete_run_metadata(self):
        metadata = build_run_metadata(
            self.dataset_path,
            self.plan,
            self.run_result,
        )

        self.assertEqual(
            metadata["experiment_id"],
            "experiment-001",
        )
        self.assertEqual(metadata["run_id"], "run-001")
        self.assertEqual(metadata["model_id"], "dummy_baseline")
        self.assertEqual(metadata["task_type"], "classification")
        self.assertEqual(metadata["random_seed"], 42)
        self.assertEqual(metadata["metrics"]["accuracy"], 0.85)

        self.assertIn("dataset_fingerprint", metadata)
        self.assertIn("environment", metadata)
        self.assertIn("python", metadata["environment"])
        self.assertIn("pandas", metadata["environment"])
        self.assertIn("scikit_learn", metadata["environment"])

    def test_rejects_model_not_in_experiment_plan(self):
        invalid_result = self.run_result.model_copy(
            update={"model_id": "unknown_model"}
        )

        with self.assertRaisesRegex(ValueError, "not included"):
            build_run_metadata(
                self.dataset_path,
                self.plan,
                invalid_result,
            )


    def test_verifies_unchanged_dataset_fingerprint(self):
        expected = calculate_dataset_fingerprint(self.dataset_path)
        self.assertEqual(
            verify_dataset_fingerprint(self.dataset_path, expected),
            expected,
        )

    def test_rejects_dataset_changed_after_planning(self):
        expected = calculate_dataset_fingerprint(self.dataset_path)
        self.dataset_path.write_text(
            "age,salary,target\\n"
            "22,22000,0\\n"
            "32,32000,1\\n",
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
            verify_dataset_fingerprint(self.dataset_path, expected)


if __name__ == "__main__":
    unittest.main()
