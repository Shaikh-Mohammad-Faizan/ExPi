
"""Pydantic contracts for experiment planning and validation."""

from typing import Literal

from pydantic import BaseModel


class CreateExperimentInput(BaseModel):
    """Input required to create an experiment."""

    dataset_id: str
    target_column: str
    task_type: Literal["classification", "regression"]
    research_question: str
    candidate_models: list[str]


class ExperimentPlan(BaseModel):
    """Proposed configuration for an ML experiment."""

    target_column: str
    task_type: str
    split_strategy: str
    validation_method: str
    primary_metric: str
    candidate_models: list[str]
    random_seed: int
    max_runs: int


class PlanValidationResult(BaseModel):
    """Result of validating a proposed experiment plan."""

    is_valid: bool
    warnings: list[str]
    errors: list[str]


class ExperimentSnapshot(BaseModel):
    """Current state and plan of an experiment."""

    experiment_id: str
    status: str
    stage: str
    plan: ExperimentPlan | None
    warnings: list[str]
