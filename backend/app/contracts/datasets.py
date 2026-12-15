
"""Pydantic contracts for dataset profiling."""

from pydantic import BaseModel, ConfigDict, Field


class DatasetColumnProfile(BaseModel):
    """Profile statistics for one dataset column."""

    model_config = ConfigDict(extra="forbid")

    name: str
    data_type: str
    missing_count: int = Field(ge=0)
    unique_count: int = Field(ge=0)


class DatasetProfile(BaseModel):
    """Structured summary of an uploaded dataset."""

    model_config = ConfigDict(extra="forbid")

    dataset_id: str
    filename: str
    row_count: int = Field(ge=0)
    column_count: int = Field(ge=0)
    duplicate_row_count: int = Field(ge=0)
    columns: list[DatasetColumnProfile]
    warnings: list[str]
