
"""Tests for experiment report generation."""

import unittest

from app.contracts.runs import RunResult
from app.services.reporting.report_generator import (
    generate_experiment_report,
)


class TestExperimentReporting(unittest.TestCase):

    def create_run(
        self,
        model_id,
        accuracy,
        status="completed",
        error_message=None,
    ):
        return RunResult(
            run_id=f"run_{model_id}",
            experiment_id="experiment_1",
            model_id=model_id,
            status=status,
            metrics=(
                {"accuracy": accuracy}
                if accuracy is not None
                else {}
            ),
            parameters={},
            started_at=None,
            finished_at=None,
            error_message=error_message,
        )

    def test_report_identifies_best_classification_model(self):
        runs = [
            self.create_run("dummy_baseline", 0.70),
            self.create_run("random_forest", 0.90),
        ]

        report = generate_experiment_report(
            "experiment_1",
            runs,
            "accuracy",
        )

        self.assertIn("random_forest", report.summary)
        self.assertEqual(len(report.measured_results), 2)

    def test_report_handles_failed_runs(self):
        runs = [
            self.create_run("dummy_baseline", 0.70),
            self.create_run(
                "random_forest",
                None,
                status="failed",
                error_message="Training failed",
            ),
        ]

        report = generate_experiment_report(
            "experiment_1",
            runs,
            "accuracy",
        )

        self.assertTrue(report.warnings)
        self.assertEqual(len(report.measured_results), 2)

    def test_report_handles_no_successful_runs(self):
        runs = [
            self.create_run(
                "random_forest",
                None,
                status="failed",
                error_message="Training failed",
            )
        ]

        report = generate_experiment_report(
            "experiment_1",
            runs,
            "accuracy",
        )

        self.assertIn("No model runs completed", report.summary)
        self.assertTrue(report.limitations)

    def test_report_handles_missing_primary_metric(self):
        runs = [
            self.create_run("random_forest", None)
        ]

        report = generate_experiment_report(
            "experiment_1",
            runs,
            "accuracy",
        )

        self.assertTrue(report.warnings)
        self.assertIn("cannot be ranked", report.interpretation)

    def test_report_supports_lower_is_better_metric(self):
        runs = [
            RunResult(
                run_id="run_1",
                experiment_id="experiment_1",
                model_id="model_a",
                status="completed",
                metrics={"mae": 5.0},
                parameters={},
                started_at=None,
                finished_at=None,
                error_message=None,
            ),
            RunResult(
                run_id="run_2",
                experiment_id="experiment_1",
                model_id="model_b",
                status="completed",
                metrics={"mae": 2.0},
                parameters={},
                started_at=None,
                finished_at=None,
                error_message=None,
            ),
        ]

        report = generate_experiment_report(
            "experiment_1",
            runs,
            "mae",
        )

        self.assertIn("model_b", report.summary)

    def test_report_rejects_runs_from_another_experiment(self):
        run = self.create_run("dummy_baseline", 0.70)

        with self.assertRaises(ValueError):
            generate_experiment_report(
                "experiment_2",
                [run],
                "accuracy",
            )

    def test_report_rejects_empty_experiment_id(self):
        with self.assertRaises(ValueError):
            generate_experiment_report(
                "",
                [],
                "accuracy",
            )


if __name__ == "__main__":
    unittest.main()
