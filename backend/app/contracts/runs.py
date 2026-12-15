
"""Pydantic contract for an individual model run."""

from pydantic import BaseModel, ConfigDict


class RunResult(BaseModel):
    """Recorded outcome and metadata for one model execution."""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    experiment_id: str
    model_id: str
    status: str
    metrics: dict[str, float]
    parameters: dict[str, object]
    started_at: str | None
    finished_at: str | None
    error_message: str | None
