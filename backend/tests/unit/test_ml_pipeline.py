
"""Unit tests for complete ML pipeline construction."""

import unittest

import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier

from app.services.ml.pipeline import build_ml_pipeline


class TestMLPipeline(unittest.TestCase):

    def setUp(self):
        self.features = pd.DataFrame({
            "age": [20, 25, 30, 35, 40, 45],
            "salary": [30000, 40000, 50000, 60000, 70000, 80000],
            "city": [
                "Mumbai",
                "Pune",
                "Delhi",
                "Mumbai",
                "Pune",
                "Delhi",
            ],
        })

        self.target = pd.Series([0, 1, 0, 1, 0, 1])

    def test_builds_complete_pipeline(self):
        pipeline = build_ml_pipeline(
            "random_forest",
            "classification",
            self.features,
        )

        self.assertIsInstance(pipeline, Pipeline)
        self.assertIn("preprocessing", pipeline.named_steps)
        self.assertIn("model", pipeline.named_steps)

    def test_pipeline_contains_correct_model(self):
        pipeline = build_ml_pipeline(
            "random_forest",
            "classification",
            self.features,
        )

        self.assertIsInstance(
            pipeline.named_steps["model"],
            RandomForestClassifier,
        )

    def test_pipeline_can_fit_and_predict(self):
        pipeline = build_ml_pipeline(
            "random_forest",
            "classification",
            self.features,
        )

        pipeline.fit(self.features, self.target)
        predictions = pipeline.predict(self.features)

        self.assertEqual(len(predictions), len(self.features))

    def test_pipeline_supports_regression(self):
        regression_target = pd.Series(
            [30000, 40000, 50000, 60000, 70000, 80000]
        )

        pipeline = build_ml_pipeline(
            "random_forest",
            "regression",
            self.features,
        )

        pipeline.fit(self.features, regression_target)
        predictions = pipeline.predict(self.features)

        self.assertEqual(len(predictions), len(self.features))

    def test_pipeline_rejects_unsupported_model(self):
        with self.assertRaises(ValueError):
            build_ml_pipeline(
                "xgboost",
                "classification",
                self.features,
            )


if __name__ == "__main__":
    unittest.main()