
from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.connection import Base


class TaskEvent(Base):
    __tablename__ = "task_events"

    __table_args__ = (
        CheckConstraint(
            "event_type IN "
            "('created', 'completed', 'reopened', 'missed', 'rescheduled')",
            name="ck_task_events_event_type",
        ),
        Index(
            "ix_task_events_task_occurred",
            "task_id",
            "occurred_at",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    # Related task
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Event information
    event_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    # Scheduling history
    previous_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    new_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    # Event timestamp
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    # Additional event information
    details: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )
