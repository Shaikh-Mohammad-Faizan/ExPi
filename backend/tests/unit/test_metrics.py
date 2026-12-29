"""Unit tests for ML evaluation metrics."""

import unittest

from app.services.ml.metrics import calculate_metrics


class TestEvaluationMetrics(unittest.TestCase):

    def test_classification_metrics(self):
        metrics = calculate_metrics(
            y_true=[0, 1, 1, 0],
            y_pred=[0, 1, 0, 0],
            task_type="classification",
        )

        self.assertAlmostEqual(metrics["accuracy"], 0.75)
        self.assertIn("precision", metrics)
        self.assertIn("recall", metrics)
        self.assertIn("f1", metrics)

    def test_regression_metrics(self):
        metrics = calculate_metrics(
            y_true=[10, 20, 30, 40],
            y_pred=[12, 18, 28, 42],
            task_type="regression",
        )

        self.assertAlmostEqual(metrics["mae"], 2.0)
        self.assertAlmostEqual(metrics["mse"], 4.0)
        self.assertAlmostEqual(metrics["rmse"], 2.0)
        self.assertIn("r2", metrics)

    def test_rejects_unsupported_task(self):
        with self.assertRaisesRegex(ValueError, "Unsupported task type"):
            calculate_metrics(
                [1, 2],
                [1, 2],
                "clustering",
            )

    def test_rejects_empty_targets(self):
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            calculate_metrics([], [], "classification")

    def test_rejects_mismatched_lengths(self):
        with self.assertRaisesRegex(ValueError, "same number"):
            calculate_metrics(
                [0, 1, 0],
                [0, 1],
                "classification",
            )

    def test_rejects_multidimensional_targets(self):
        with self.assertRaisesRegex(ValueError, "one-dimensional"):
            calculate_metrics(
                [[0], [1]],
                [0, 1],
                "classification",
            )

    def test_rejects_missing_classification_values(self):
        with self.assertRaisesRegex(ValueError, "missing values"):
            calculate_metrics(
                [0, None, 1],
                [0, 1, 1],
                "classification",
            )

    def test_rejects_non_numeric_regression_values(self):
        with self.assertRaisesRegex(ValueError, "must be numeric"):
            calculate_metrics(
                ["low", "high"],
                ["low", "high"],
                "regression",
            )

    def test_rejects_single_observation_for_regression(self):
        with self.assertRaisesRegex(ValueError, "at least two"):
            calculate_metrics(
                [10],
                [12],
                "regression",
            )


if __name__ == "__main__":
    unittest.main()