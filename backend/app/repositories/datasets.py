from sqlalchemy.orm import Session

from app.models.dataset import Dataset


def get_dataset(db: Session, dataset_id: str) -> Dataset | None:
    return db.get(Dataset, dataset_id)


def create_dataset(db: Session, dataset: Dataset) -> Dataset:
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return dataset



def list_datasets(db: Session) -> list[Dataset]:
    return (
        db.query(Dataset)
        .order_by(Dataset.created_at.desc())
        .all()
    )
