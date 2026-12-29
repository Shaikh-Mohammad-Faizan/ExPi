"""Tests for rebuilding and executing persisted experiment plans."""

import unittest
from pathlib import Path
from unittest.mock import patch

from app.contracts.experiments import ExperimentPlan, PlanValidationResult
from app.services.agent.workflow import (
    execute_claimed_prepared_experiment,
    reconstruct_prepared_experiment,
)


class TestPersistedExperimentWorkflow(unittest.TestCase):

    def setUp(self):
        self.plan = ExperimentPlan(
            target_column="target",
            task_type="classification",
            split_strategy="stratified",
            validation_method="stratified_k_fold",
            primary_metric="accuracy",
            candidate_models=["dummy_baseline"],
            random_seed=42,
            max_runs=1,
        )
        self.validation = PlanValidationResult(
            is_valid=True,
            warnings=[],
            errors=[],
        )

    def test_reconstructs_claimed_plan_without_replanning(self):
        with patch(
            "app.services.agent.workflow.create_experiment_plan"
        ) as planner:
            prepared = reconstruct_prepared_experiment(
                experiment_id="experiment-1",
                plan=self.plan,
                validation=self.validation,
                status="running",
            )

        planner.assert_not_called()
        self.assertEqual(prepared.experiment_id, "experiment-1")
        self.assertEqual(prepared.plan, self.plan)
        self.assertEqual(prepared.status, "awaiting_approval")

    def test_rejects_invalid_persisted_plan(self):
        invalid = self.validation.model_copy(
            update={"is_valid": False, "errors": ["invalid target"]}
        )
        with self.assertRaisesRegex(ValueError, "failed validation"):
            reconstruct_prepared_experiment(
                experiment_id="experiment-1",
                plan=self.plan,
                validation=invalid,
                status="queued",
            )

    def test_rejects_unclaimable_experiment_status(self):
        with self.assertRaisesRegex(ValueError, "cannot execute"):
            reconstruct_prepared_experiment(
                experiment_id="experiment-1",
                plan=self.plan,
                validation=self.validation,
                status="awaiting_approval",
            )

    def test_claimed_execution_forwards_callbacks(self):
        prepared = reconstruct_prepared_experiment(
            experiment_id="experiment-1",
            plan=self.plan,
            validation=self.validation,
            status="queued",
        )
        persist = lambda run: None
        continue_check = lambda: True

        with patch(
            "app.services.agent.workflow.execute_experiment",
            return_value=[],
        ) as executor:
            result = execute_claimed_prepared_experiment(
                prepared=prepared,
                dataset_path=Path("dataset.csv"),
                on_run_completed=persist,
                should_continue=continue_check,
            )

        self.assertEqual(result, [])
        executor.assert_called_once()
        self.assertIs(executor.call_args.kwargs["on_run_completed"], persist)
        self.assertIs(executor.call_args.kwargs["should_continue"], continue_check)


if __name__ == "__main__":
    unittest.main()
