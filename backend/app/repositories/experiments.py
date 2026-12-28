from sqlalchemy.orm import Session

from app.models.experiment import Experiment


def create_experiment(db: Session, experiment: Experiment) -> Experiment:
    db.add(experiment)
    db.commit()
    db.refresh(experiment)
    return experiment


def list_experiments(db: Session) -> list[Experiment]:
    return (
        db.query(Experiment)
        .order_by(Experiment.created_at.desc())
        .all()
    )


def get_experiment(db: Session, experiment_id: str) -> Experiment | None:
    return db.get(Experiment, experiment_id)
