from datetime import datetime, timezone

from sqlalchemy import DateTime, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ExecutionProgress(Base):
    __tablename__ = "execution_progress"

    execution_id: Mapped[str] = mapped_column(
        String(64), primary_key=True
    )
    experiment_id: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    progress_data: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=dict
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
