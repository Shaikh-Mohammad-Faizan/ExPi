from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.dataset import Dataset
from app.models.experiment import Experiment
from app.repositories.experiments import (
    create_experiment as save_experiment,
    list_experiments,
)
from app.schemas.experiment import (
    CreateExperimentRequest,
    ExperimentCreateResponse,
    ExperimentListItem,
)

router = APIRouter()


@router.post(
    "/experiments",
    response_model=ExperimentCreateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_experiment(
    request: CreateExperimentRequest,
    db: Session = Depends(get_db),
):
    dataset = db.get(Dataset, request.dataset_id)

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found.",
        )

    dataset_path = Path(dataset.storage_path).resolve()

    if not dataset_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Dataset file is missing from storage.",
        )

    experiment = Experiment(
        experiment_id=f"exp_{uuid4().hex[:12]}",
        dataset_id=dataset.dataset_id,
        status="planning",
        stage="planning",
        configuration={
            "target_column": request.target_column,
            "task_type": request.task_type,
            "research_question": request.research_question,
            "candidate_models": request.candidate_models,
        },
    )

    try:
        saved = save_experiment(db, experiment)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not save the experiment.",
        )

    return ExperimentCreateResponse(
        experiment_id=saved.experiment_id,
        status=saved.status,
        plan=None,
        warnings=[
            "Experiment configuration saved. "
            "Planning and ML execution are not integrated yet."
        ],
    )


@router.get(
    "/experiments",
    response_model=list[ExperimentListItem],
)
def get_experiments(db: Session = Depends(get_db)):
    experiments = list_experiments(db)

    return [
        ExperimentListItem(
            experiment_id=item.experiment_id,
            dataset_id=item.dataset_id,
            status=item.status,
            stage=item.stage,
            configuration=item.configuration,
            created_at=item.created_at.isoformat(),
        )
        for item in experiments
    ]
