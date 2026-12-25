
"""Integration tests for the public ExPi service facade."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.contracts.experiments import CreateExperimentInput
from app.contracts.runs import RunResult
from app.services import facade
from app.services.tracking.store import RunStore


class TestExperimentFacade(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_directory.name)

        self.dataset_directory = (
            self.root / "uploads" / "dataset_1"
        )
        self.dataset_directory.mkdir(parents=True)

        self.dataset_path = (
            self.dataset_directory / "sample.csv"
        )

        self.dataset_path.write_text(
            "age,target\n"
            "20,0\n"
            "21,1\n"
            "22,0\n"
            "23,1\n"
            "24,0\n"
            "25,1\n"
            "26,0\n"
            "27,1\n"
            "28,0\n"
            "29,1\n"
            "30,0\n"
            "31,1\n"
            "32,0\n"
            "33,1\n"
            "34,0\n"
            "35,1\n"
            "36,0\n"
            "37,1\n"
            "38,0\n"
            "39,1\n",
            encoding="utf-8",
        )

        self.storage_directory = self.root / "experiments"

        self.storage_patch = patch.object(
            facade,
            "EXPERIMENT_STORAGE",
            self.storage_directory,
        )
        self.storage_patch.start()

        self.addCleanup(self.storage_patch.stop)

        self.profile = facade.profile_dataset(
            self.dataset_path
        )

        self.request = CreateExperimentInput(
            dataset_id="dataset_1",
            target_column="target",
            task_type="classification",
            research_question="Predict the target.",
            candidate_models=["dummy_baseline"],
        )

    def tearDown(self):
        self.temp_directory.cleanup()

    def test_profile_dataset_returns_profile(self):
        self.assertEqual(self.profile.dataset_id, "dataset_1")
        self.assertEqual(self.profile.row_count, 20)

    def test_create_experiment_plan_returns_pending_snapshot(self):
        snapshot = facade.create_experiment_plan(
            self.request,
            self.dataset_path,
            self.profile,
        )

        self.assertEqual(
            snapshot.status,
            "awaiting_approval",
        )
        self.assertIsNotNone(snapshot.plan)

    def test_validate_experiment_plan(self):
        snapshot = facade.create_experiment_plan(
            self.request,
            self.dataset_path,
            self.profile,
        )

        result = facade.validate_experiment_plan(
            snapshot.plan,
            self.profile,
        )

        self.assertTrue(result.is_valid)

    def test_reject_experiment(self):
        snapshot = facade.create_experiment_plan(
            self.request,
            self.dataset_path,
            self.profile,
        )

        rejected = facade.reject_experiment(
            snapshot.experiment_id,
            "Testing rejection.",
        )

        self.assertEqual(rejected.status, "rejected")

    def test_reject_experiment_requires_reason(self):
        snapshot = facade.create_experiment_plan(
            self.request,
            self.dataset_path,
            self.profile,
        )

        with self.assertRaises(ValueError):
            facade.reject_experiment(
                snapshot.experiment_id,
                "",
            )

    def test_unknown_experiment_raises_error(self):
        with self.assertRaises(KeyError):
            facade.get_experiment_snapshot("unknown_experiment")

    def test_approval_executes_and_tracks_runs(self):
        snapshot = facade.create_experiment_plan(
            self.request,
            self.dataset_path,
            self.profile,
        )

        def fake_execution(prepared, dataset_path, storage_directory):
            run = RunResult(
                run_id="test_run_1",
                experiment_id=prepared.experiment_id,
                model_id="dummy_baseline",
                status="completed",
                metrics={"accuracy": 0.75},
                parameters={},
                started_at=None,
                finished_at=None,
                error_message=None,
            )

            RunStore(storage_directory / "runs").save_run(run)

            return [run]

        with patch.object(
            facade,
            "execute_prepared_experiment",
            side_effect=fake_execution,
        ):
            result = facade.approve_and_execute_experiment(
                snapshot.experiment_id
            )

        self.assertEqual(result.status, "completed")

        runs = facade.get_experiment_runs(
            snapshot.experiment_id
        )

        self.assertEqual(len(runs), 1)
        self.assertEqual(runs[0].model_id, "dummy_baseline")

    def test_report_generation_after_execution(self):
        snapshot = facade.create_experiment_plan(
            self.request,
            self.dataset_path,
            self.profile,
        )

        def fake_execution(prepared, dataset_path, storage_directory):
            run = RunResult(
                run_id="test_run_2",
                experiment_id=prepared.experiment_id,
                model_id="dummy_baseline",
                status="completed",
                metrics={"accuracy": 0.80},
                parameters={},
                started_at=None,
                finished_at=None,
                error_message=None,
            )

            RunStore(storage_directory / "runs").save_run(run)

            return [run]

        with patch.object(
            facade,
            "execute_prepared_experiment",
            side_effect=fake_execution,
        ):
            facade.approve_and_execute_experiment(
                snapshot.experiment_id
            )

        report = facade.generate_experiment_report(
            snapshot.experiment_id
        )

        self.assertEqual(
            report.experiment_id,
            snapshot.experiment_id,
        )
        self.assertTrue(report.measured_results)


if __name__ == "__main__":
    unittest.main()
