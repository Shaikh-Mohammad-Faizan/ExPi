from fastapi import APIRouter

from app.api.v1.endpoints import (
    datasets,
    health,
    experiments,
    workspace,
)

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(health.router, tags=["Health"])
api_router.include_router(datasets.router, tags=["Datasets"])
api_router.include_router(experiments.router, tags=["Experiments"])
api_router.include_router(workspace.router, tags=["Workspace"])
