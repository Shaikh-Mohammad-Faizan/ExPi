from pydantic import BaseModel, ConfigDict, Field, field_validator


class WorkspaceUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Workspace name cannot be empty.")
        return value


class WorkspaceResponse(BaseModel):
    workspace_id: str
    name: str
    updated_at: str
