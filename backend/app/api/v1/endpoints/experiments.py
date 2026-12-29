
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.contracts.experiments import CreateExperimentInput
from app.db.session import get_db
from app.models.dataset import Dataset
from app.repositories.experiments import list_experiments
from app.schemas.experiment import (
    CreateExperimentRequest,
    ExperimentCreateResponse,
    ExperimentListItem,
    ExperimentPlanResponse,
    ExperimentSnapshotResponse,
)
from app.services.facade import (
    approve_and_execute_experiment,
    create_experiment_plan,
    generate_experiment_report,
    get_experiment_runs,
    get_execution_progress,
    get_experiment_snapshot,
    profile_dataset,
    reject_experiment,
    retry_experiment,
)

router = APIRouter()


class RejectExperimentRequest(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)


def _plan_response(plan):
    if plan is None:
        return None
    return ExperimentPlanResponse(**plan.model_dump())


def _snapshot_response(snapshot):
    return ExperimentSnapshotResponse(
        experiment_id=snapshot.experiment_id,
        status=snapshot.status,
        stage=snapshot.stage,
        plan=_plan_response(snapshot.plan),
        warnings=snapshot.warnings,
    )


def _engine_error(exc: Exception):
    from app.contracts.persistence import (
        ExperimentNotFoundError,
        InvalidExperimentStateError,
        ConcurrentModificationError,
        ExecutionAlreadyClaimedError,
        StaleExecutionError,
    )

    if isinstance(exc, ExperimentNotFoundError):
        raise HTTPException(status_code=404, detail=str(exc))

    if isinstance(
        exc,
        (
            InvalidExperimentStateError,
            ConcurrentModificationError,
            ExecutionAlreadyClaimedError,
            StaleExecutionError,
        ),
    ):
        raise HTTPException(status_code=409, detail=str(exc))

    raise HTTPException(status_code=400, detail=str(exc))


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

    try:
        profile = profile_dataset(dataset_path)

        # The database record is the authoritative dataset identity.
        profile = profile.model_copy(
            update={"dataset_id": dataset.dataset_id}
        )

        engine_request = CreateExperimentInput(
            dataset_id=dataset.dataset_id,
            target_column=request.target_column,
            task_type=request.task_type,
            research_question=request.research_question,
            candidate_models=request.candidate_models,
        )

        snapshot = create_experiment_plan(
            request=engine_request,
            dataset_path=dataset_path,
            profile=profile,
        )

    except Exception as exc:
        _engine_error(exc)

    warnings = list(profile.warnings) + list(snapshot.warnings)

    return ExperimentCreateResponse(
        experiment_id=snapshot.experiment_id,
        status=snapshot.status,
        plan=_plan_response(snapshot.plan),
        warnings=warnings,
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


@router.get(
    "/experiments/{experiment_id}",
    response_model=ExperimentSnapshotResponse,
)
def get_experiment(experiment_id: str):
    try:
        snapshot = get_experiment_snapshot(experiment_id)
        return _snapshot_response(snapshot)
    except Exception as exc:
        _engine_error(exc)


@router.post(
    "/experiments/{experiment_id}/approve",
    response_model=ExperimentSnapshotResponse,
)
def approve_experiment(experiment_id: str):
    try:
        snapshot = approve_and_execute_experiment(experiment_id)
        return _snapshot_response(snapshot)
    except Exception as exc:
        _engine_error(exc)


@router.post(
    "/experiments/{experiment_id}/reject",
    response_model=ExperimentSnapshotResponse,
)
def reject_experiment_endpoint(
    experiment_id: str,
    request: RejectExperimentRequest,
):
    try:
        snapshot = reject_experiment(
            experiment_id=experiment_id,
            reason=request.reason,
        )
        return _snapshot_response(snapshot)
    except Exception as exc:
        _engine_error(exc)


@router.post(
    "/experiments/{experiment_id}/retry",
    response_model=ExperimentSnapshotResponse,
)
def retry_experiment_endpoint(experiment_id: str):
    try:
        snapshot = retry_experiment(experiment_id)
        return _snapshot_response(snapshot)
    except Exception as exc:
        _engine_error(exc)


@router.get("/experiments/{experiment_id}/progress")
def get_progress(experiment_id: str):
    try:
        progress = get_execution_progress(experiment_id)
        return progress if progress is not None else {
            "available": False,
            "message": "No execution progress has been recorded yet.",
        }
    except Exception as exc:
        _engine_error(exc)


@router.get("/experiments/{experiment_id}/runs")
def get_runs(experiment_id: str):
    try:
        runs = get_experiment_runs(experiment_id)
        return [run.model_dump(mode="json") for run in runs]
    except Exception as exc:
        _engine_error(exc)


@router.get("/experiments/{experiment_id}/report")
def get_report(experiment_id: str):
    try:
        report = generate_experiment_report(experiment_id)
        return report.model_dump(mode="json")
    except Exception as exc:
        _engine_error(exc)
