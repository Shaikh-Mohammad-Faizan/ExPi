from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models import (
    Dataset,
    Experiment,
    ExecutionAttempt,
    PersistedRun,
    Workspace,
)
from app.repositories.persistence import SQLiteExperimentPersistence
from app.services.facade import (
    configure_execution_lease,
    configure_persistence,
)
from app.worker.experiment_worker import ExperimentWorker


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if db.get(Workspace, "default") is None:
            db.add(
                Workspace(
                    workspace_id="default",
                    name="Research Lab",
                )
            )
            db.commit()
    finally:
        db.close()

    persistence = SQLiteExperimentPersistence(
        session_factory=SessionLocal
    )

    configure_persistence(persistence)
    configure_execution_lease(60)

    worker = ExperimentWorker(
        persistence=persistence,
        poll_interval=2,
        heartbeat_interval=20,
        lease_seconds=60,
    )

    app.state.experiment_worker = worker
    worker.start()

    try:
        yield
    finally:
        worker.stop()


app = FastAPI(
    title="ExperimentPilot API",
    version="1.0.0",
    description="API for reproducible machine-learning research workflows.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(api_router)
