from datetime import datetime, timezone

from sqlalchemy import DateTime, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PersistedRun(Base):
    __tablename__ = "persisted_runs"
    __table_args__ = (
        UniqueConstraint("experiment_id", "run_id", name="uq_experiment_run"),
    )

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    experiment_id: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    execution_id: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )

    run_data: Mapped[dict] = mapped_column(JSON, nullable=False)

    persisted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
