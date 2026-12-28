"""Persistence-aware facade lifecycle tests using an in-memory adapter."""

import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from app.contracts.experiments import CreateExperimentInput
from app.contracts.persistence import (
    AttemptStatus,
    ExecutionAttempt,
    ExecutionState,
    ExperimentRecord,
    ExperimentStatus,
    PersistedRun,
    SaveRunsResult,
)
from app.contracts.runs import RunResult
from app.services import facade
from app.services.agent.workflow import prepare_experiment
from app.services.tracking.metadata import calculate_dataset_fingerprint


class InMemoryPersistence:
    """Small contract-faithful adapter for facade tests."""

    def __init__(self, experiment, attempt):
        self.experiment = experiment
        self.attempt = attempt
        self.runs = []
        self.completed_calls = 0
        self.failed_calls = 0
        self.enqueued = []

    def get_experiment(self, experiment_id):
        assert experiment_id == self.experiment.experiment_id
        return self.experiment

    def get_execution_attempt(self, experiment_id, execution_id):
        assert experiment_id == self.attempt.experiment_id
        assert execution_id == self.attempt.execution_id
        return self.attempt

    def save_runs(self, experiment_id, execution_id, worker_id,
                  expected_attempt_version, runs, persisted_at):
        assert expected_attempt_version == self.attempt.version
        assert worker_id == self.attempt.worker_id
        for run in runs:
            self.runs.append(PersistedRun(
                experiment_id=experiment_id,
                execution_id=execution_id,
                run=run,
                persisted_at=persisted_at,
            ))
        self.attempt = replace(self.attempt, version=self.attempt.version + 1)
        return SaveRunsResult(runs=tuple(self.runs), attempt=self.attempt)

    def complete_execution(self, experiment_id, execution_id, worker_id,
                           expected_experiment_version,
                           expected_attempt_version, finished_at):
        self.completed_calls += 1
        self.experiment = replace(
            self.experiment,
            status=ExperimentStatus.COMPLETED,
            stage=ExperimentStatus.COMPLETED,
            version=self.experiment.version + 1,
            finished_at=finished_at,
        )
        self.attempt = replace(
            self.attempt,
            status=AttemptStatus.COMPLETED,
            version=self.attempt.version + 1,
            finished_at=finished_at,
        )
        return ExecutionState(self.experiment, self.attempt)

    def fail_execution(self, experiment_id, execution_id, worker_id,
                       expected_experiment_version,
                       expected_attempt_version, finished_at, error_message):
        self.failed_calls += 1
        self.experiment = replace(
            self.experiment,
            status=ExperimentStatus.FAILED,
            stage=ExperimentStatus.FAILED,
            version=self.experiment.version + 1,
            finished_at=finished_at,
            error_message=error_message,
        )
        self.attempt = replace(
            self.attempt,
            status=AttemptStatus.FAILED,
            version=self.attempt.version + 1,
            finished_at=finished_at,
            error_message=error_message,
        )
        return ExecutionState(self.experiment, self.attempt)

    def get_runs(self, experiment_id):
        return tuple(self.runs)


class TestPersistenceAwareFacade(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dataset_path = Path(self.temp.name) / "sample.csv"
        self.dataset_path.write_text(
            "age,target\n" + "".join(
                f"{age},{age % 2}\n" for age in range(20, 40)
            ),
            encoding="utf-8",
        )
        self.profile = facade.profile_dataset(self.dataset_path)
        self.request = CreateExperimentInput(
            dataset_id=self.profile.dataset_id,
            target_column="target",
            task_type="classification",
            research_question="Predict target.",
            candidate_models=["dummy_baseline"],
        )
        prepared = prepare_experiment(
            request=self.request,
            dataset_path=self.dataset_path,
            profile=self.profile,
        )
        self.execution_id = "execution-1"
        self.worker_id = "worker-1"
        now = datetime.now(timezone.utc)
        self.experiment = ExperimentRecord(
            experiment_id=prepared.experiment_id,
            dataset_id=self.profile.dataset_id,
            dataset_path=str(self.dataset_path),
            dataset_sha256=calculate_dataset_fingerprint(self.dataset_path),
            configuration=self.request.model_dump(mode="json"),
            dataset_profile=self.profile,
            plan_validation=prepared.validation,
            plan=prepared.plan,
            status=ExperimentStatus.RUNNING,
            stage=ExperimentStatus.RUNNING,
            warnings=tuple(prepared.validation.warnings),
            version=4,
            created_at=now.isoformat(),
            updated_at=now.isoformat(),
            current_execution_id=self.execution_id,
        )
        self.attempt = ExecutionAttempt(
            experiment_id=prepared.experiment_id,
            execution_id=self.execution_id,
            status=AttemptStatus.RUNNING,
            version=7,
            worker_id=self.worker_id,
            lease_expires_at=(now + timedelta(minutes=2)).isoformat(),
            created_at=now.isoformat(),
            started_at=now.isoformat(),
        )
        self.adapter = InMemoryPersistence(self.experiment, self.attempt)
        self.persistence_patch = patch.object(
            facade, "_PERSISTENCE", self.adapter
        )
        self.persistence_patch.start()
        self.addCleanup(self.persistence_patch.stop)

    def make_run(self, run_id, status):
        return RunResult(
            run_id=run_id,
            experiment_id=self.experiment.experiment_id,
            model_id="dummy_baseline",
            status=status,
            metrics={"accuracy": 0.5} if status == "completed" else {},
            parameters={},
            started_at=None,
            finished_at=None,
            error_message=None if status == "completed" else "model failed",
        )

    def test_claimed_execution_persists_each_run_and_completes(self):
        run = self.make_run("run-success", "completed")

        def execute(prepared, dataset_path, on_run_completed, should_continue):
            self.assertTrue(should_continue())
            on_run_completed(run)
            return [run]

        with patch.object(
            facade, "execute_claimed_prepared_experiment", side_effect=execute
        ):
            snapshot = facade.execute_claimed_experiment(
                self.experiment.experiment_id,
                self.execution_id,
                self.worker_id,
            )

        self.assertEqual(snapshot.status, ExperimentStatus.COMPLETED)
        self.assertEqual(len(self.adapter.runs), 1)
        self.assertEqual(self.adapter.completed_calls, 1)
        self.assertEqual(self.adapter.failed_calls, 0)

    def test_all_failed_model_runs_fail_experiment_but_preserve_run(self):
        run = self.make_run("run-failed", "failed")

        def execute(prepared, dataset_path, on_run_completed, should_continue):
            on_run_completed(run)
            return [run]

        with patch.object(
            facade, "execute_claimed_prepared_experiment", side_effect=execute
        ):
            snapshot = facade.execute_claimed_experiment(
                self.experiment.experiment_id,
                self.execution_id,
                self.worker_id,
            )

        self.assertEqual(snapshot.status, ExperimentStatus.FAILED)
        self.assertEqual(len(self.adapter.runs), 1)
        self.assertEqual(self.adapter.runs[0].run.run_id, "run-failed")
        self.assertEqual(self.adapter.completed_calls, 0)
        self.assertEqual(self.adapter.failed_calls, 1)

    def test_partial_run_is_preserved_when_later_execution_raises(self):
        run = self.make_run("run-partial", "completed")

        def execute(prepared, dataset_path, on_run_completed, should_continue):
            on_run_completed(run)
            raise RuntimeError("later candidate crashed")

        with patch.object(
            facade, "execute_claimed_prepared_experiment", side_effect=execute
        ):
            with self.assertRaisesRegex(RuntimeError, "later candidate crashed"):
                facade.execute_claimed_experiment(
                    self.experiment.experiment_id,
                    self.execution_id,
                    self.worker_id,
                )

        self.assertEqual(len(self.adapter.runs), 1)
        self.assertEqual(self.adapter.runs[0].run.run_id, "run-partial")
        self.assertEqual(self.adapter.failed_calls, 1)
        self.assertEqual(self.adapter.experiment.status, ExperimentStatus.FAILED)


if __name__ == "__main__":
    unittest.main()
