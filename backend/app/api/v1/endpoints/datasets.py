from pathlib import Path
from uuid import uuid4
import io
import hashlib

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import PROJECT_ROOT
from app.db.session import get_db
from app.models.dataset import Dataset
from app.repositories.datasets import create_dataset, get_dataset, list_datasets
from app.schemas.dataset import DatasetUploadResponse

router = APIRouter()

UPLOAD_ROOT = PROJECT_ROOT / "data" / "uploads"


@router.post(
    "/datasets",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    original_name = Path(file.filename or "").name

    if not original_name or Path(original_name).suffix.lower() != ".csv":
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are accepted.",
        )

    existing_dataset = (
        db.query(Dataset)
        .filter(Dataset.filename.ilike(original_name))
        .first()
    )

    if existing_dataset is not None:
        raise HTTPException(
            status_code=409,
            detail=f"A dataset named '{original_name}' already exists.",
        )

    contents = await file.read()

    if not contents:
        raise HTTPException(
            status_code=400,
            detail="The uploaded CSV file is empty.",
        )

    try:
        # Validate that the uploaded content can be parsed as CSV.
        pd.read_csv(io.BytesIO(contents), nrows=5)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid CSV file: {exc}",
        ) from exc

    dataset_id = f"ds_{uuid4().hex}"
    dataset_directory = UPLOAD_ROOT / dataset_id
    dataset_directory.mkdir(parents=True, exist_ok=False)

    destination = dataset_directory / original_name

    try:
        destination.write_bytes(contents)

        dataset = Dataset(
            dataset_id=dataset_id,
            filename=original_name,
            storage_path=str(destination.resolve()),
            status="uploaded",
            file_size_bytes=len(contents),
            sha256=hashlib.sha256(contents).hexdigest(),
        )

        create_dataset(db, dataset)

    except Exception:
        destination.unlink(missing_ok=True)
        dataset_directory.rmdir()
        db.rollback()
        raise

    return DatasetUploadResponse(
        dataset_id=dataset.dataset_id,
        filename=dataset.filename,
        status=dataset.status,
    )


@router.get("/datasets/{dataset_id}/profile")
def get_dataset_profile(
    dataset_id: str,
    db: Session = Depends(get_db),
):
    dataset = get_dataset(db, dataset_id)

    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    try:
        from app.services.facade import profile_dataset
    except ImportError as exc:
        raise HTTPException(
            status_code=503,
            detail="Dataset profiling service is not integrated yet.",
        ) from exc

    try:
        profile = profile_dataset(Path(dataset.storage_path))
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Dataset profiling service could not complete the request.",
        ) from exc

    if hasattr(profile, "model_dump"):
        return profile.model_dump(mode="json")

    raise HTTPException(
        status_code=500,
        detail="The profiling service returned an unsupported response.",
    )


@router.delete("/datasets/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset_endpoint(
    dataset_id: str,
    db: Session = Depends(get_db),
):
    dataset = get_dataset(db, dataset_id)

    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    upload_root = UPLOAD_ROOT.resolve()
    file_path = Path(dataset.storage_path).resolve()

    if not file_path.is_relative_to(upload_root) or file_path.parent == upload_root:
        raise HTTPException(
            status_code=500,
            detail="Dataset storage path is invalid. Deletion was stopped.",
        )

    try:
        if file_path.exists():
            file_path.unlink()

        if file_path.parent.exists():
            file_path.parent.rmdir()

        db.delete(dataset)
        db.commit()

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Dataset deletion failed.",
        ) from exc

    return None



@router.get("/datasets", response_model=list[DatasetUploadResponse])
def get_datasets(db: Session = Depends(get_db)):
    datasets = list_datasets(db)

    return [
        DatasetUploadResponse(
            dataset_id=dataset.dataset_id,
            filename=dataset.filename,
            status=dataset.status,
        )
        for dataset in datasets
    ]
