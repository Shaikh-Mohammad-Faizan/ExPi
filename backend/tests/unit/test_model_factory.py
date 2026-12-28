
"""Unit tests for the ML model factory."""

import unittest

from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)

from app.services.ml.factory import create_model


class TestModelFactory(unittest.TestCase):

    def test_dummy_classifier_creation(self):
        model = create_model("dummy_baseline", "classification")
        self.assertIsInstance(model, DummyClassifier)

    def test_dummy_regressor_creation(self):
        model = create_model("dummy_baseline", "regression")
        self.assertIsInstance(model, DummyRegressor)

    def test_random_forest_classifier_creation(self):
        model = create_model("random_forest", "classification")
        self.assertIsInstance(model, RandomForestClassifier)

    def test_random_forest_regressor_creation(self):
        model = create_model("random_forest", "regression")
        self.assertIsInstance(model, RandomForestRegressor)

    def test_hist_gradient_boosting_classifier_creation(self):
        model = create_model(
            "hist_gradient_boosting",
            "classification",
        )
        self.assertIsInstance(model, HistGradientBoostingClassifier)

    def test_hist_gradient_boosting_regressor_creation(self):
        model = create_model(
            "hist_gradient_boosting",
            "regression",
        )
        self.assertIsInstance(model, HistGradientBoostingRegressor)

    def test_unsupported_model_is_rejected(self):
        with self.assertRaises(ValueError):
            create_model("xgboost", "classification")

    def test_unsupported_task_is_rejected(self):
        with self.assertRaises(ValueError):
            create_model("random_forest", "clustering")

    def test_unsupported_model_task_combination_is_rejected(self):
        with self.assertRaises(ValueError):
            create_model("random_forest", "clustering")

    def test_negative_random_seed_is_rejected(self):
        with self.assertRaises(ValueError):
            create_model(
                "random_forest",
                "classification",
                random_seed=-1,
            )


if __name__ == "__main__":
    unittest.main()
