from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.workspace import Workspace
from app.schemas.workspace import (
    WorkspaceResponse,
    WorkspaceUpdateRequest,
)

router = APIRouter()


def get_or_create_workspace(db: Session) -> Workspace:
    workspace = db.get(Workspace, "default")

    if workspace is None:
        workspace = Workspace(
            workspace_id="default",
            name="Research Lab",
        )
        db.add(workspace)
        db.commit()
        db.refresh(workspace)

    return workspace


@router.get("/workspace", response_model=WorkspaceResponse)
def get_workspace(db: Session = Depends(get_db)):
    workspace = get_or_create_workspace(db)

    return WorkspaceResponse(
        workspace_id=workspace.workspace_id,
        name=workspace.name,
        updated_at=workspace.updated_at.isoformat(),
    )


@router.put("/workspace", response_model=WorkspaceResponse)
def update_workspace(
    request: WorkspaceUpdateRequest,
    db: Session = Depends(get_db),
):
    workspace = get_or_create_workspace(db)

    workspace.name = request.name
    workspace.updated_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(workspace)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save workspace settings.",
        )

    return WorkspaceResponse(
        workspace_id=workspace.workspace_id,
        name=workspace.name,
        updated_at=workspace.updated_at.isoformat(),
    )
