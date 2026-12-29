"""Persistence-aware facade lifecycle tests using an in-memory adapter."""

import tempfile
import unittest
from dataclasses import replace
from threading import Event, Thread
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

    def enqueue_execution(self, experiment_id, execution_id,
                          expected_experiment_version, created_at):
        assert expected_experiment_version == self.experiment.version
        assert self.experiment.status == ExperimentStatus.AWAITING_APPROVAL
        self.experiment = replace(
            self.experiment,
            status=ExperimentStatus.QUEUED,
            stage=ExperimentStatus.QUEUED,
            version=self.experiment.version + 1,
            current_execution_id=execution_id,
            updated_at=created_at,
        )
        self.attempt = ExecutionAttempt(
            experiment_id=experiment_id,
            execution_id=execution_id,
            status=AttemptStatus.QUEUED,
            version=0,
            worker_id=None,
            lease_expires_at=None,
            created_at=created_at,
        )
        self.enqueued.append(execution_id)
        return ExecutionState(self.experiment, self.attempt)

    def renew_execution_lease(self, experiment_id, execution_id, worker_id,
                              lease_expires_at, expected_attempt_version,
                              renewed_at):
        assert expected_attempt_version == self.attempt.version
        assert self.attempt.status == AttemptStatus.RUNNING
        assert self.attempt.worker_id == worker_id
        self.attempt = replace(
            self.attempt,
            version=self.attempt.version + 1,
            lease_expires_at=lease_expires_at,
        )
        return self.attempt

    def retry_execution(self, experiment_id, expected_experiment_version,
                        new_execution_id, created_at):
        assert expected_experiment_version == self.experiment.version
        assert self.experiment.status == ExperimentStatus.FAILED
        self.experiment = replace(
            self.experiment,
            status=ExperimentStatus.QUEUED,
            stage=ExperimentStatus.QUEUED,
            version=self.experiment.version + 1,
            current_execution_id=new_execution_id,
            updated_at=created_at,
            finished_at=None,
            error_message=None,
        )
        self.attempt = ExecutionAttempt(
            experiment_id=experiment_id,
            execution_id=new_execution_id,
            status=AttemptStatus.QUEUED,
            version=0,
            worker_id=None,
            lease_expires_at=None,
            created_at=created_at,
        )
        return ExecutionState(self.experiment, self.attempt)

    def list_expired_executions(self, now, limit=10):
        return tuple(getattr(self, "expired_states", ()))[:limit]

    def mark_execution_interrupted(self, experiment_id, execution_id,
                                   expected_experiment_version,
                                   expected_attempt_version,
                                   interrupted_at, reason):
        assert expected_experiment_version == self.experiment.version
        assert expected_attempt_version == self.attempt.version
        self.experiment = replace(
            self.experiment,
            status=ExperimentStatus.FAILED,
            stage=ExperimentStatus.FAILED,
            version=self.experiment.version + 1,
            finished_at=interrupted_at,
            error_message=reason,
        )
        self.attempt = replace(
            self.attempt,
            status=AttemptStatus.INTERRUPTED,
            version=self.attempt.version + 1,
            finished_at=interrupted_at,
            error_message=reason,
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

        def execute(prepared, dataset_path, on_run_completed, should_continue, on_fold_completed=None):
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

        def execute(prepared, dataset_path, on_run_completed, should_continue, on_fold_completed=None):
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

        def execute(prepared, dataset_path, on_run_completed, should_continue, on_fold_completed=None):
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


    def test_approval_atomically_enqueues_without_running_models(self):
        self.adapter.experiment = replace(
            self.adapter.experiment,
            status=ExperimentStatus.AWAITING_APPROVAL,
            stage=ExperimentStatus.AWAITING_APPROVAL,
            current_execution_id=None,
        )

        with patch.object(facade, "execute_claimed_prepared_experiment") as execute:
            snapshot = facade.approve_and_execute_experiment(
                self.experiment.experiment_id
            )

        self.assertEqual(snapshot.status, ExperimentStatus.QUEUED)
        self.assertEqual(self.adapter.experiment.status, ExperimentStatus.QUEUED)
        self.assertEqual(len(self.adapter.enqueued), 1)
        self.assertEqual(self.adapter.attempt.status, AttemptStatus.QUEUED)
        execute.assert_not_called()

    def test_lease_can_be_renewed_before_execution_runtime_exists(self):
        old_expiry = self.adapter.attempt.lease_expires_at
        facade.configure_execution_lease(120)
        self.addCleanup(facade.configure_execution_lease, facade.DEFAULT_LEASE_SECONDS)

        renewed = facade.renew_execution_lease(
            self.experiment.experiment_id,
            self.execution_id,
            self.worker_id,
        )

        self.assertEqual(renewed.version, self.attempt.version + 1)
        self.assertNotEqual(renewed.lease_expires_at, old_expiry)
        self.assertGreater(
            datetime.fromisoformat(renewed.lease_expires_at),
            datetime.fromisoformat(old_expiry),
        )

    def test_pre_runtime_heartbeat_cannot_race_runtime_initialization(self):
        run = self.make_run("run-after-initialization-heartbeat", "completed")
        state_read_started = Event()
        allow_state_read = Event()
        renewal_finished = Event()
        errors = []

        original_get_attempt = self.adapter.get_execution_attempt
        first_read = True

        def blocking_get_attempt(experiment_id, execution_id):
            nonlocal first_read
            if first_read:
                first_read = False
                state_read_started.set()
                if not allow_state_read.wait(timeout=5):
                    raise TimeoutError("Timed out waiting to release attempt read.")
            return original_get_attempt(experiment_id, execution_id)

        def execute(prepared, dataset_path, on_run_completed, should_continue, on_fold_completed=None):
            if not renewal_finished.wait(timeout=5):
                raise TimeoutError("Heartbeat did not finish.")
            self.assertTrue(should_continue())
            on_run_completed(run)
            return [run]

        def run_execution():
            try:
                facade.execute_claimed_experiment(
                    self.experiment.experiment_id,
                    self.execution_id,
                    self.worker_id,
                )
            except Exception as exc:
                errors.append(exc)

        def renew():
            try:
                facade.renew_execution_lease(
                    self.experiment.experiment_id,
                    self.execution_id,
                    self.worker_id,
                )
            except Exception as exc:
                errors.append(exc)
            finally:
                renewal_finished.set()

        with patch.object(
            self.adapter, "get_execution_attempt", side_effect=blocking_get_attempt
        ), patch.object(
            facade, "execute_claimed_prepared_experiment", side_effect=execute
        ):
            execution_thread = Thread(target=run_execution)
            execution_thread.start()
            self.assertTrue(state_read_started.wait(timeout=5))

            renewal_thread = Thread(target=renew)
            renewal_thread.start()
            allow_state_read.set()

            execution_thread.join(timeout=10)
            renewal_thread.join(timeout=10)

        self.assertFalse(execution_thread.is_alive(), "Execution thread did not finish.")
        self.assertFalse(renewal_thread.is_alive(), "Heartbeat thread did not finish.")
        self.assertEqual(errors, [])
        self.assertEqual(self.adapter.attempt.version, self.attempt.version + 3)
        self.assertEqual(len(self.adapter.runs), 1)
        self.assertEqual(self.adapter.completed_calls, 1)

    def test_lease_can_be_renewed_during_execution_without_stale_run_write(self):
        run = self.make_run("run-after-heartbeat", "completed")
        # The fixture starts with a two-minute lease; use a longer configured
        # renewal duration so the test can assert that the deadline advances.
        facade.configure_execution_lease(180)
        self.addCleanup(
            facade.configure_execution_lease,
            facade.DEFAULT_LEASE_SECONDS,
        )
        before_expiry = self.adapter.attempt.lease_expires_at

        def execute(prepared, dataset_path, on_run_completed, should_continue, on_fold_completed=None):
            renewed = facade.renew_execution_lease(
                self.experiment.experiment_id,
                self.execution_id,
                self.worker_id,
            )
            self.assertGreater(
                datetime.fromisoformat(renewed.lease_expires_at),
                datetime.fromisoformat(before_expiry),
            )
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

    def test_failed_experiment_can_be_retried_with_a_new_execution_id(self):
        self.adapter.experiment = replace(
            self.adapter.experiment,
            status=ExperimentStatus.FAILED,
            stage=ExperimentStatus.FAILED,
        )
        self.adapter.attempt = replace(
            self.adapter.attempt,
            status=AttemptStatus.FAILED,
            finished_at=datetime.now(timezone.utc).isoformat(),
        )

        snapshot = facade.retry_experiment(self.experiment.experiment_id)

        self.assertEqual(snapshot.status, ExperimentStatus.QUEUED)
        self.assertNotEqual(
            self.adapter.experiment.current_execution_id,
            self.execution_id,
        )
        self.assertEqual(self.adapter.attempt.status, AttemptStatus.QUEUED)
        self.assertEqual(
            self.adapter.attempt.execution_id,
            self.adapter.experiment.current_execution_id,
        )

    def test_expired_execution_recovery_marks_attempt_interrupted(self):
        expired_attempt = replace(
            self.adapter.attempt,
            lease_expires_at=(
                datetime.now(timezone.utc) - timedelta(minutes=1)
            ).isoformat(),
        )
        expired_state = ExecutionState(self.adapter.experiment, expired_attempt)
        self.adapter.expired_states = (expired_state,)

        recovered = facade.recover_expired_executions()

        self.assertEqual(len(recovered), 1)
        self.assertEqual(recovered[0].status, ExperimentStatus.FAILED)
        self.assertEqual(self.adapter.attempt.status, AttemptStatus.INTERRUPTED)
        self.assertIn("lease expired", self.adapter.attempt.error_message.lower())


if __name__ == "__main__":
    unittest.main()
