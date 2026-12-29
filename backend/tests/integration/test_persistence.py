from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.contracts.datasets import DatasetProfile
from app.contracts.experiments import ExperimentPlan, PlanValidationResult
from app.contracts.persistence import (
    AttemptStatus,
    ConcurrentModificationError,
    ExecutionAlreadyClaimedError,
    ExecutionLeaseExpiredError,
    ExperimentRecord,
    ExperimentStatus,
    InvalidExperimentStateError,
    PersistenceConflictError,
)
from app.contracts.runs import RunResult
from app.db.base import Base
from app.models.dataset import Dataset
from app.models.experiment import Experiment
from app.models.execution_attempt import ExecutionAttempt
from app.models.persisted_run import PersistedRun
from app.models.workspace import Workspace
from app.repositories.persistence import SQLiteExperimentPersistence


@pytest.fixture
def persistence():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Ensure every mapped model is registered before creating tables.
    _ = (Dataset, Experiment, ExecutionAttempt, PersistedRun, Workspace)

    Base.metadata.create_all(engine)

    test_sessions = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
    )

    adapter = SQLiteExperimentPersistence(session_factory=test_sessions)

    yield adapter

    Base.metadata.drop_all(engine)
    engine.dispose()


def timestamp(offset_seconds=0):
    return (
        datetime.now(timezone.utc) + timedelta(seconds=offset_seconds)
    ).isoformat()


def make_record():
    profile = DatasetProfile(
        dataset_id="dataset_test",
        filename="actual_test.csv",
        row_count=10,
        column_count=2,
        duplicate_row_count=0,
        columns=[],
        warnings=[],
    )

    plan = ExperimentPlan(
        target_column="target",
        task_type="classification",
        split_strategy="train_test_split",
        validation_method="holdout",
        primary_metric="accuracy",
        candidate_models=["random_forest"],
        random_seed=42,
        max_runs=1,
    )

    validation = PlanValidationResult(
        is_valid=True,
        warnings=[],
        errors=[],
    )

    return ExperimentRecord(
        experiment_id="exp_test",
        dataset_id="dataset_test",
        dataset_path="/tmp/actual_test.csv",
        dataset_sha256="a" * 64,
        configuration={"research_question": "Test persistence"},
        dataset_profile=profile,
        plan_validation=validation,
        plan=plan,
        status=ExperimentStatus.AWAITING_APPROVAL,
        stage=ExperimentStatus.AWAITING_APPROVAL,
        warnings=(),
        version=0,
        created_at=timestamp(),
        updated_at=timestamp(),
    )


def create_queued(persistence):
    persistence.create_experiment(make_record())

    return persistence.enqueue_execution(
        experiment_id="exp_test",
        execution_id="exec_test",
        expected_experiment_version=0,
        created_at=timestamp(),
    )


def claim(persistence, lease_seconds=300):
    queued = create_queued(persistence)

    return persistence.claim_execution(
        experiment_id="exp_test",
        execution_id="exec_test",
        worker_id="worker_test",
        lease_expires_at=timestamp(lease_seconds),
        expected_experiment_version=queued.experiment.version,
        expected_attempt_version=queued.attempt.version,
    )


def make_run(run_id="run_test", metric=0.91):
    return RunResult(
        run_id=run_id,
        experiment_id="exp_test",
        model_id="random_forest",
        status="completed",
        metrics={"accuracy": metric},
        parameters={"n_estimators": 100},
        started_at=timestamp(-10),
        finished_at=timestamp(),
        error_message=None,
    )


def test_create_and_retrieve_experiment(persistence):
    created = persistence.create_experiment(make_record())
    retrieved = persistence.get_experiment("exp_test")

    assert created.experiment_id == "exp_test"
    assert retrieved.dataset_id == "dataset_test"
    assert retrieved.dataset_sha256 == "a" * 64
    assert retrieved.plan.target_column == "target"
    assert retrieved.version == 0


def test_enqueue_and_list_queued_execution(persistence):
    state = create_queued(persistence)

    queued = persistence.list_queued_executions()

    assert state.experiment.status == ExperimentStatus.QUEUED
    assert state.attempt.status == AttemptStatus.QUEUED
    assert len(queued) == 1
    assert queued[0].attempt.execution_id == "exec_test"


def test_enqueue_rejects_stale_experiment_version(persistence):
    persistence.create_experiment(make_record())

    with pytest.raises(ConcurrentModificationError):
        persistence.enqueue_execution(
            "exp_test",
            "exec_test",
            expected_experiment_version=99,
            created_at=timestamp(),
        )


def test_claim_execution_updates_both_versions(persistence):
    state = claim(persistence)

    assert state.experiment.status == ExperimentStatus.RUNNING
    assert state.attempt.status == AttemptStatus.RUNNING
    assert state.experiment.version == 2
    assert state.attempt.version == 1
    assert state.attempt.worker_id == "worker_test"


def test_execution_cannot_be_claimed_twice(persistence):
    state = claim(persistence)

    with pytest.raises(ExecutionAlreadyClaimedError):
        persistence.claim_execution(
            "exp_test",
            "exec_test",
            "another_worker",
            timestamp(300),
            state.experiment.version,
            state.attempt.version,
        )


def test_lease_renewal_updates_attempt_version(persistence):
    state = claim(persistence)

    renewed = persistence.renew_execution_lease(
        "exp_test",
        "exec_test",
        "worker_test",
        timestamp(600),
        state.attempt.version,
        timestamp(),
    )

    assert renewed.version == state.attempt.version + 1
    assert renewed.status == AttemptStatus.RUNNING


def test_save_runs_and_read_them_back(persistence):
    state = claim(persistence)

    saved = persistence.save_runs(
        "exp_test",
        "exec_test",
        "worker_test",
        state.attempt.version,
        [make_run()],
        timestamp(),
    )

    runs = persistence.get_runs("exp_test")

    assert len(saved.runs) == 1
    assert saved.attempt.version == state.attempt.version + 1
    assert len(runs) == 1
    assert runs[0].run.metrics["accuracy"] == 0.91


def test_identical_run_write_is_idempotent(persistence):
    state = claim(persistence)
    run = make_run()

    first = persistence.save_runs(
        "exp_test", "exec_test", "worker_test",
        state.attempt.version, [run], timestamp()
    )

    second = persistence.save_runs(
        "exp_test", "exec_test", "worker_test",
        first.attempt.version, [run], timestamp()
    )

    assert len(persistence.get_runs("exp_test")) == 1
    assert second.attempt.version == first.attempt.version


def test_conflicting_run_id_is_rejected(persistence):
    state = claim(persistence)

    first = persistence.save_runs(
        "exp_test", "exec_test", "worker_test",
        state.attempt.version, [make_run()], timestamp()
    )

    with pytest.raises(PersistenceConflictError):
        persistence.save_runs(
            "exp_test", "exec_test", "worker_test",
            first.attempt.version,
            [make_run(metric=0.75)],
            timestamp(),
        )


def test_expired_lease_cannot_save_runs(persistence):
    queued = create_queued(persistence)

    expired = persistence.claim_execution(
        "exp_test",
        "exec_test",
        "worker_test",
        timestamp(-10),
        queued.experiment.version,
        queued.attempt.version,
    )

    with pytest.raises(ExecutionLeaseExpiredError):
        persistence.save_runs(
            "exp_test",
            "exec_test",
            "worker_test",
            expired.attempt.version,
            [make_run()],
            timestamp(),
        )


def test_expired_execution_can_be_interrupted(persistence):
    queued = create_queued(persistence)

    running = persistence.claim_execution(
        "exp_test",
        "exec_test",
        "worker_test",
        timestamp(-10),
        queued.experiment.version,
        queued.attempt.version,
    )

    expired = persistence.list_expired_executions(timestamp())

    assert len(expired) == 1

    interrupted = persistence.mark_execution_interrupted(
        "exp_test",
        "exec_test",
        running.experiment.version,
        running.attempt.version,
        timestamp(),
        "Worker lease expired",
    )

    assert interrupted.experiment.status == ExperimentStatus.FAILED
    assert interrupted.attempt.status == AttemptStatus.INTERRUPTED


def test_completed_execution_can_be_retrieved(persistence):
    state = claim(persistence)

    completed = persistence.complete_execution(
        "exp_test",
        "exec_test",
        "worker_test",
        state.experiment.version,
        state.attempt.version,
        timestamp(),
    )

    assert completed.experiment.status == ExperimentStatus.COMPLETED
    assert completed.attempt.status == AttemptStatus.COMPLETED


def test_failed_execution_can_be_retried(persistence):
    state = claim(persistence)

    failed = persistence.fail_execution(
        "exp_test",
        "exec_test",
        "worker_test",
        state.experiment.version,
        state.attempt.version,
        timestamp(),
        "Test failure",
    )

    retried = persistence.retry_execution(
        "exp_test",
        failed.experiment.version,
        "exec_retry",
        timestamp(),
    )

    assert retried.experiment.status == ExperimentStatus.QUEUED
    assert retried.experiment.current_execution_id == "exec_retry"
    assert retried.attempt.execution_id == "exec_retry"
    assert retried.attempt.status == AttemptStatus.QUEUED

    attempts = persistence.get_execution_attempt(
        "exp_test", "exec_test"
    )

    assert attempts.status == AttemptStatus.FAILED


def test_retry_rejects_non_failed_experiment(persistence):
    state = create_queued(persistence)

    with pytest.raises(InvalidExperimentStateError):
        persistence.retry_execution(
            "exp_test",
            state.experiment.version,
            "exec_retry",
            timestamp(),
        )
