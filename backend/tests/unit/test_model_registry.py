
"""Unit tests for the ML model registry."""

import unittest

from app.services.ml.registry import (
    MODEL_REGISTRY,
    get_available_models,
    get_model_spec,
)


class TestModelRegistry(unittest.TestCase):

    def test_registry_contains_three_approved_models(self):
        self.assertEqual(
            set(MODEL_REGISTRY),
            {
                "dummy_baseline",
                "random_forest",
                "hist_gradient_boosting",
            },
        )

    def test_retrieve_random_forest(self):
        model = get_model_spec("random_forest")

        self.assertEqual(model.model_id, "random_forest")
        self.assertEqual(model.display_name, "Random Forest")

    def test_classification_models_are_available(self):
        models = get_available_models("classification")

        self.assertEqual(len(models), 3)

        for model in models:
            self.assertIn("classification", model.supported_tasks)

    def test_regression_models_are_available(self):
        models = get_available_models("regression")

        self.assertEqual(len(models), 3)

        for model in models:
            self.assertIn("regression", model.supported_tasks)

    def test_unsupported_model_is_rejected(self):
        with self.assertRaises(ValueError):
            get_model_spec("xgboost")

    def test_unsupported_task_is_rejected(self):
        with self.assertRaises(ValueError):
            get_available_models("clustering")


if __name__ == "__main__":
    unittest.main()
