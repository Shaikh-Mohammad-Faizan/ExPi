
"""Unit tests for experiment execution orchestration."""

import unittest
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory

from app.contracts.experiments import ExperimentPlan
from app.services.ml.executor import ExecutionStoppedError, execute_experiment


class TestExperimentExecutor(unittest.TestCase):

    def setUp(self):
        self.temp_directory = TemporaryDirectory()
        self.dataset_path = Path(self.temp_directory.name) / "dataset.csv"

        rows = ["age,salary,purchased"]

        for index in range(40):
            age = 20 + index
            salary = 20000 + index * 1000
            purchased = 1 if index % 2 == 0 else 0

            rows.append(f"{age},{salary},{purchased}")

        self.dataset_path.write_text(
            "\n".join(rows),
            encoding="utf-8",
        )

        self.classification_plan = ExperimentPlan(
            target_column="purchased",
            task_type="classification",
            split_strategy="stratified",
            validation_method="stratified_k_fold",
            primary_metric="accuracy",
            candidate_models=["dummy_baseline", "random_forest"],
            random_seed=42,
            max_runs=2,
        )

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_executes_classification_models(self):
        results = execute_experiment(
            "experiment-001",
            self.dataset_path,
            self.classification_plan,
        )

        self.assertEqual(len(results), 2)

        for result in results:
            self.assertEqual(result.status, "completed")
            self.assertIn("accuracy", result.metrics)
            self.assertEqual(result.experiment_id, "experiment-001")

    def test_records_run_metadata(self):
        results = execute_experiment(
            "experiment-002",
            self.dataset_path,
            self.classification_plan,
        )

        result = results[0]

        self.assertTrue(result.run_id)
        self.assertEqual(result.model_id, "dummy_baseline")
        self.assertIsNotNone(result.started_at)
        self.assertIsNotNone(result.finished_at)
        self.assertEqual(result.parameters["random_seed"], 42)

    def test_respects_max_runs(self):
        plan = self.classification_plan.model_copy(
            update={"max_runs": 1}
        )

        results = execute_experiment(
            "experiment-003",
            self.dataset_path,
            plan,
        )

        self.assertEqual(len(results), 1)

    def test_rejects_missing_target_column(self):
        plan = self.classification_plan.model_copy(
            update={"target_column": "unknown"}
        )

        with self.assertRaisesRegex(ValueError, "does not exist"):
            execute_experiment(
                "experiment-004",
                self.dataset_path,
                plan,
            )

    def test_rejects_missing_target_values(self):
        self.dataset_path.write_text(
            "age,salary,purchased\n"
            "20,20000,0\n"
            "21,21000,\n"
            "22,22000,1\n"
            "23,23000,0\n"
            "24,24000,1\n"
            "25,25000,0\n"
            "26,26000,1\n"
            "27,27000,0\n"
            "28,28000,1\n"
            "29,29000,0\n",
            encoding="utf-8",
        )

        with self.assertRaisesRegex(ValueError, "missing values"):
            execute_experiment(
                "experiment-005",
                self.dataset_path,
                self.classification_plan,
            )

    def test_rejects_empty_experiment_id(self):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            execute_experiment(
                " ",
                self.dataset_path,
                self.classification_plan,
            )

    def test_rejects_missing_dataset_file(self):
        with self.assertRaises(FileNotFoundError):
            execute_experiment(
                "experiment-006",
                Path(self.temp_directory.name) / "missing.csv",
                self.classification_plan,
            )

    def test_executes_regression_experiment(self):
        regression_path = Path(self.temp_directory.name) / "regression.csv"

        rows = ["area,rooms,price"]

        for index in range(40):
            area = 500 + index * 20
            rooms = 1 + index % 4
            price = 100000 + area * 100 + rooms * 5000

            rows.append(f"{area},{rooms},{price}")

        regression_path.write_text(
            "\n".join(rows),
            encoding="utf-8",
        )

        plan = ExperimentPlan(
            target_column="price",
            task_type="regression",
            split_strategy="random",
            validation_method="k_fold",
            primary_metric="mae",
            candidate_models=["dummy_baseline"],
            random_seed=42,
            max_runs=1,
        )

        results = execute_experiment(
            "experiment-007",
            regression_path,
            plan,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "completed")
        self.assertIn("mae", results[0].metrics)

    def test_records_unsupported_model_as_failed_run(self):
        plan = self.classification_plan.model_copy(
            update={"candidate_models": ["unknown_model"]}
        )

        results = execute_experiment(
            "experiment-008",
            self.dataset_path,
            plan,
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "failed")
        self.assertTrue(results[0].error_message)
        self.assertEqual(results[0].metrics, {})


    def test_persists_each_run_through_callback_before_next_candidate(self):
        persisted = []

        with patch(
            "app.services.ml.executor.evaluate_model",
            return_value={"accuracy": 0.9},
        ):
            results = execute_experiment(
                "experiment-callback",
                self.dataset_path,
                self.classification_plan,
                on_run_completed=persisted.append,
            )

        self.assertEqual(len(results), 2)
        self.assertEqual(persisted, results)
        self.assertEqual(
            [run.model_id for run in persisted],
            ["dummy_baseline", "random_forest"],
        )

    def test_stops_between_candidates_when_lease_is_lost(self):
        persisted = []
        checks = iter([True, True, True, True, True, True, False])

        with patch(
            "app.services.ml.executor.evaluate_model",
            return_value={"accuracy": 0.9},
        ):
            with self.assertRaises(ExecutionStoppedError) as context:
                execute_experiment(
                    "experiment-stopped",
                    self.dataset_path,
                    self.classification_plan,
                    on_run_completed=persisted.append,
                    should_continue=lambda: next(checks),
                )

        self.assertEqual(len(context.exception.completed_runs), 1)
        self.assertEqual(len(persisted), 1)
        self.assertEqual(persisted[0].model_id, "dummy_baseline")


if __name__ == "__main__":
    unittest.main()
