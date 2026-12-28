from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine, SessionLocal
from app.models.dataset import Dataset
from app.models.experiment import Experiment
from app.models.workspace import Workspace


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

    yield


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
