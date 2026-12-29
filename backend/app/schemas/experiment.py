from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ModelId = Literal[
    "dummy_baseline",
    "random_forest",
    "hist_gradient_boosting",
]


class CreateExperimentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: str = Field(min_length=1, max_length=64)
    target_column: str = Field(min_length=1, max_length=255)
    task_type: Literal["classification", "regression"]
    research_question: str = Field(min_length=10, max_length=2000)
    candidate_models: list[ModelId] = Field(min_length=1, max_length=3)


class ExperimentPlanResponse(BaseModel):
    target_column: str
    task_type: str
    split_strategy: str
    validation_method: str
    primary_metric: str
    candidate_models: list[str]
    random_seed: int
    max_runs: int


class ExperimentCreateResponse(BaseModel):
    experiment_id: str
    status: str
    plan: ExperimentPlanResponse | None
    warnings: list[str]


class ExperimentListItem(BaseModel):
    experiment_id: str
    dataset_id: str
    status: str
    stage: str
    configuration: dict
    created_at: str


class ExperimentSnapshotResponse(BaseModel):
    experiment_id: str
    status: str
    stage: str
    plan: ExperimentPlanResponse | None
    warnings: list[str]
    created_at: str | None = None
    updated_at: str | None = None
