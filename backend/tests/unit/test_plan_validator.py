
"""Unit tests for unified experiment plan validation."""

import unittest

from app.contracts.datasets import DatasetColumnProfile, DatasetProfile
from app.contracts.experiments import ExperimentPlan
from app.services.protocol.plan_validator import validate_experiment_plan


class TestExperimentPlanValidator(unittest.TestCase):

    def setUp(self):
        self.profile = DatasetProfile(
            dataset_id="test_dataset",
            filename="sample.csv",
            row_count=100,
            column_count=3,
            duplicate_row_count=0,
            columns=[
                DatasetColumnProfile(
                    name="income",
                    data_type="numeric",
                    missing_count=0,
                    unique_count=50,
                ),
                DatasetColumnProfile(
                    name="age",
                    data_type="integer",
                    missing_count=0,
                    unique_count=40,
                ),
                DatasetColumnProfile(
                    name="customer_id",
                    data_type="integer",
                    missing_count=0,
                    unique_count=100,
                ),
            ],
            warnings=[],
        )

        self.plan = ExperimentPlan(
            target_column="income",
            task_type="regression",
            split_strategy="random",
            validation_method="k_fold",
            primary_metric="r2",
            candidate_models=["random_forest"],
            random_seed=42,
            max_runs=1,
        )

    def test_valid_plan_is_accepted(self):
        result = validate_experiment_plan(self.plan, self.profile)

        self.assertTrue(result.is_valid)
        self.assertEqual(result.errors, [])

    def test_unknown_model_is_rejected(self):
        self.plan.candidate_models = ["unknown_model"]

        result = validate_experiment_plan(self.plan, self.profile)

        self.assertFalse(result.is_valid)
        self.assertTrue(
            any("Unsupported candidate model" in error
                for error in result.errors)
        )

    def test_wrong_split_strategy_is_rejected(self):
        self.plan.split_strategy = "stratified"

        result = validate_experiment_plan(self.plan, self.profile)

        self.assertFalse(result.is_valid)
        self.assertTrue(
            any("split strategy" in error for error in result.errors)
        )

    def test_missing_target_is_rejected(self):
        self.plan.target_column = "missing_column"

        result = validate_experiment_plan(self.plan, self.profile)

        self.assertFalse(result.is_valid)
        self.assertTrue(
            any("does not exist" in error for error in result.errors)
        )


if __name__ == "__main__":
    unittest.main()
