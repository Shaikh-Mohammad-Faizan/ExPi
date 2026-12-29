from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.contracts.persistence import (
    ExecutionLeaseExpiredError,
    StaleExecutionError,
)
from app.repositories.persistence import SQLiteExperimentPersistence
from app.services.facade import (
    execute_claimed_experiment,
    recover_expired_executions,
    renew_execution_lease,
)

logger = logging.getLogger(__name__)


class ExperimentWorker:
    def __init__(
        self,
        persistence: SQLiteExperimentPersistence,
        poll_interval: float = 2,
        heartbeat_interval: float = 20,
        lease_seconds: int = 60,
    ):
        self.persistence = persistence
        self.poll_interval = poll_interval
        self.heartbeat_interval = heartbeat_interval
        self.lease_seconds = lease_seconds
        self.worker_id = f"worker-{uuid4()}"
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self.run_forever,
            name="experiment-worker",
            daemon=True,
        )
        self._thread.start()
        logger.info("Experiment worker started: %s", self.worker_id)

    def stop(self) -> None:
        self._stop_event.set()

        if self._thread:
            self._thread.join(timeout=10)

        logger.info("Experiment worker shutdown requested.")

    def run_forever(self) -> None:
        while not self._stop_event.is_set():
            try:
                recover_expired_executions()
                queued = self.persistence.list_queued_executions(limit=10)

                if not queued:
                    self._stop_event.wait(self.poll_interval)
                    continue

                for state in queued:
                    if self._stop_event.is_set():
                        break

                    self._claim_and_execute(state)

            except Exception:
                logger.exception("Experiment worker polling cycle failed.")
                self._stop_event.wait(self.poll_interval)

    def _claim_and_execute(self, state) -> None:
        experiment = state.experiment
        attempt = state.attempt

        lease_expires_at = (
            datetime.now(timezone.utc)
            + timedelta(seconds=self.lease_seconds)
        ).isoformat()

        try:
            claimed = self.persistence.claim_execution(
                experiment_id=experiment.experiment_id,
                execution_id=attempt.execution_id,
                worker_id=self.worker_id,
                lease_expires_at=lease_expires_at,
                expected_experiment_version=experiment.version,
                expected_attempt_version=attempt.version,
            )
        except Exception:
            logger.info(
                "Execution was not claimable: %s",
                attempt.execution_id,
                exc_info=True,
            )
            return

        self._execute_claimed(
            claimed.experiment.experiment_id,
            claimed.attempt.execution_id,
        )

    def _execute_claimed(
        self,
        experiment_id: str,
        execution_id: str,
    ) -> None:
        heartbeat_stop = threading.Event()

        heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            args=(experiment_id, execution_id, heartbeat_stop),
            name=f"heartbeat-{execution_id}",
            daemon=True,
        )
        heartbeat_thread.start()

        try:
            execute_claimed_experiment(
                experiment_id=experiment_id,
                execution_id=execution_id,
                worker_id=self.worker_id,
            )
        except Exception:
            logger.exception(
                "Execution failed: experiment=%s execution=%s",
                experiment_id,
                execution_id,
            )
        finally:
            heartbeat_stop.set()
            heartbeat_thread.join(timeout=5)

    def _heartbeat_loop(
        self,
        experiment_id: str,
        execution_id: str,
        stop_event: threading.Event,
    ) -> None:
        while not stop_event.wait(self.heartbeat_interval):
            try:
                renew_execution_lease(
                    experiment_id=experiment_id,
                    execution_id=execution_id,
                    worker_id=self.worker_id,
                )
            except (StaleExecutionError, ExecutionLeaseExpiredError):
                logger.warning(
                    "Execution lease lost: %s",
                    execution_id,
                )
                return
            except Exception:
                logger.exception(
                    "Heartbeat renewal failed; will retry: %s",
                    execution_id,
                )
