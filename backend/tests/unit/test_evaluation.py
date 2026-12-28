
"""Unit tests for the model evaluation engine."""

import unittest

import pandas as pd

from app.services.ml.evaluation import evaluate_model


class TestModelEvaluation(unittest.TestCase):

    def setUp(self):
        self.X_classification = pd.DataFrame({
            "age": [20, 25, 30, 35, 40, 45, 50, 55],
            "salary": [20000, 25000, 30000, 35000,
                       40000, 45000, 50000, 55000],
        })

        self.y_classification = [0, 0, 0, 0, 1, 1, 1, 1]

        self.X_regression = pd.DataFrame({
            "area": [500, 600, 700, 800, 900, 1000],
            "rooms": [1, 1, 2, 2, 3, 3],
        })

        self.y_regression = [10, 12, 15, 18, 20, 23]

    def test_classification_evaluation(self):
        metrics = evaluate_model(
            model_id="dummy_baseline",
            task_type="classification",
            X_train=self.X_classification.iloc[:6],
            y_train=self.y_classification[:6],
            X_test=self.X_classification.iloc[6:],
            y_test=self.y_classification[6:],
        )

        self.assertIn("accuracy", metrics)
        self.assertIn("precision", metrics)
        self.assertIn("recall", metrics)
        self.assertIn("f1", metrics)

    def test_regression_evaluation(self):
        metrics = evaluate_model(
            model_id="dummy_baseline",
            task_type="regression",
            X_train=self.X_regression.iloc[:4],
            y_train=self.y_regression[:4],
            X_test=self.X_regression.iloc[4:],
            y_test=self.y_regression[4:],
        )

        self.assertIn("mae", metrics)
        self.assertIn("mse", metrics)
        self.assertIn("rmse", metrics)
        self.assertIn("r2", metrics)

    def test_random_forest_classification(self):
        metrics = evaluate_model(
            model_id="random_forest",
            task_type="classification",
            X_train=self.X_classification.iloc[:6],
            y_train=self.y_classification[:6],
            X_test=self.X_classification.iloc[6:],
            y_test=self.y_classification[6:],
        )

        self.assertGreaterEqual(metrics["accuracy"], 0.0)
        self.assertLessEqual(metrics["accuracy"], 1.0)

    def test_random_forest_regression(self):
        metrics = evaluate_model(
            model_id="random_forest",
            task_type="regression",
            X_train=self.X_regression.iloc[:4],
            y_train=self.y_regression[:4],
            X_test=self.X_regression.iloc[4:],
            y_test=self.y_regression[4:],
        )

        self.assertGreaterEqual(metrics["mae"], 0.0)

    def test_rejects_mismatched_training_lengths(self):
        with self.assertRaisesRegex(ValueError, "matching lengths"):
            evaluate_model(
                "dummy_baseline",
                "classification",
                self.X_classification.iloc[:4],
                [0, 1],
                self.X_classification.iloc[4:6],
                [1, 1],
            )

    def test_rejects_different_feature_columns(self):
        X_test = self.X_classification.iloc[6:].rename(
            columns={"age": "customer_age"}
        )

        with self.assertRaisesRegex(ValueError, "identical columns"):
            evaluate_model(
                "dummy_baseline",
                "classification",
                self.X_classification.iloc[:6],
                self.y_classification[:6],
                X_test,
                self.y_classification[6:],
            )

    def test_rejects_unsupported_model(self):
        with self.assertRaisesRegex(ValueError, "Unsupported model ID"):
            evaluate_model(
                "unknown_model",
                "classification",
                self.X_classification.iloc[:6],
                self.y_classification[:6],
                self.X_classification.iloc[6:],
                self.y_classification[6:],
            )


if __name__ == "__main__":
    unittest.main()
