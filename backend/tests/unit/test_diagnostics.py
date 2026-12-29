
"""Unit tests for model diagnostics."""

import unittest

from app.services.ml.diagnostics import generate_diagnostics


class TestModelDiagnostics(unittest.TestCase):

    def test_classification_confusion_matrix(self):
        result = generate_diagnostics(
            y_true=[0, 0, 1, 1],
            y_pred=[0, 1, 1, 1],
            task_type="classification",
        )

        self.assertEqual(result["task_type"], "classification")
        self.assertEqual(
            result["confusion_matrix"],
            [[1, 1], [0, 2]],
        )

    def test_classification_class_counts(self):
        result = generate_diagnostics(
            y_true=["cat", "dog", "cat", "dog"],
            y_pred=["cat", "cat", "dog", "dog"],
            task_type="classification",
        )

        self.assertEqual(
            result["actual_class_counts"],
            {"cat": 2, "dog": 2},
        )

        self.assertEqual(
            result["predicted_class_counts"],
            {"cat": 2, "dog": 2},
        )

    def test_classification_handles_unseen_predicted_class(self):
        result = generate_diagnostics(
            y_true=["cat", "dog"],
            y_pred=["cat", "bird"],
            task_type="classification",
        )

        self.assertIn("bird", result["class_labels"])
        self.assertEqual(len(result["confusion_matrix"]), 3)

    def test_regression_residual_statistics(self):
        result = generate_diagnostics(
            y_true=[10, 20, 30, 40],
            y_pred=[12, 18, 28, 42],
            task_type="regression",
        )

        self.assertEqual(result["task_type"], "regression")
        self.assertAlmostEqual(result["mean_residual"], 0.0)
        self.assertAlmostEqual(result["mean_absolute_error"], 2.0)
        self.assertAlmostEqual(result["maximum_absolute_error"], 2.0)
        self.assertAlmostEqual(result["residual_std"], 2.0)

    def test_rejects_unsupported_task(self):
        with self.assertRaisesRegex(ValueError, "Unsupported task type"):
            generate_diagnostics([1, 2], [1, 2], "clustering")

    def test_rejects_mismatched_lengths(self):
        with self.assertRaisesRegex(ValueError, "same number"):
            generate_diagnostics(
                [0, 1, 0],
                [0, 1],
                "classification",
            )

    def test_rejects_missing_values(self):
        with self.assertRaisesRegex(ValueError, "missing values"):
            generate_diagnostics(
                [10, None, 30],
                [10, 20, 30],
                "regression",
            )

    def test_rejects_non_numeric_regression_values(self):
        with self.assertRaisesRegex(ValueError, "must be numeric"):
            generate_diagnostics(
                ["low", "high"],
                ["low", "high"],
                "regression",
            )

    def test_rejects_multidimensional_inputs(self):
        with self.assertRaisesRegex(ValueError, "one-dimensional"):
            generate_diagnostics(
                [[0], [1]],
                [0, 1],
                "classification",
            )


if __name__ == "__main__":
    unittest.main()
