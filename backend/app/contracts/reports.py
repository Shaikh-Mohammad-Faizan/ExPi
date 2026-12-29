
"""Pydantic contract for generated experiment reports."""

from pydantic import BaseModel, ConfigDict


class ExperimentReport(BaseModel):
    """Structured research report for a completed experiment."""

    model_config = ConfigDict(extra="forbid")

    experiment_id: str
    summary: str
    measured_results: list[dict[str, object]]
    warnings: list[str]
    limitations: list[str]
    interpretation: str
    next_experiment_hypotheses: list[str]
