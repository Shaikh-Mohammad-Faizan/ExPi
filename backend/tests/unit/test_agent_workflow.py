
"""Tests for experiment planning and approval workflow."""

import unittest
from pathlib import Path

from app.contracts.datasets import DatasetColumnProfile, DatasetProfile
from app.contracts.experiments import CreateExperimentInput
from app.services.agent.workflow import prepare_experiment


class TestAgentWorkflow(unittest.TestCase):

    def setUp(self):
        self.profile = DatasetProfile(
            dataset_id="dataset_1",
            filename="sample.csv",
            row_count=20,
            column_count=2,
            duplicate_row_count=0,
            columns=[
                DatasetColumnProfile(
                    name="age",
                    data_type="integer",
                    missing_count=0,
                    unique_count=15,
                ),
                DatasetColumnProfile(
                    name="target",
                    data_type="integer",
                    missing_count=0,
                    unique_count=2,
                ),
            ],
            warnings=[],
        )

        self.dataset_path = (
            Path("data/uploads/dataset_1/sample.csv")
        )

        self.request = CreateExperimentInput(
            dataset_id="dataset_1",
            target_column="target",
            task_type="classification",
            research_question="Can the target be predicted?",
            candidate_models=["dummy_baseline"],
        )

    def test_prepare_experiment_creates_valid_plan(self):
        prepared = prepare_experiment(
            self.request,
            self.dataset_path,
            self.profile,
        )

        self.assertEqual(
            prepared.status,
            "awaiting_approval",
        )
        self.assertTrue(prepared.validation.is_valid)
        self.assertEqual(
            prepared.plan.target_column,
            "target",
        )

    def test_prepare_experiment_generates_id(self):
        prepared = prepare_experiment(
            self.request,
            self.dataset_path,
            self.profile,
        )

        self.assertTrue(prepared.experiment_id)
        self.assertNotEqual(prepared.experiment_id, "")

    def test_prepare_experiment_rejects_wrong_dataset_id(self):
        request = self.request.model_copy(
            update={"dataset_id": "another_dataset"}
        )

        with self.assertRaises(ValueError):
            prepare_experiment(
                request,
                self.dataset_path,
                self.profile,
            )

    def test_prepare_experiment_rejects_missing_target(self):
        request = self.request.model_copy(
            update={"target_column": "missing"}
        )

        with self.assertRaises(ValueError):
            prepare_experiment(
                request,
                self.dataset_path,
                self.profile,
            )

    def test_prepare_experiment_rejects_mismatched_filename(self):
        with self.assertRaises(ValueError):
            prepare_experiment(
                self.request,
                Path("data/uploads/dataset_1/other.csv"),
                self.profile,
            )


if __name__ == "__main__":
    unittest.main()
