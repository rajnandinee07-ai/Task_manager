
from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Time,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.connection import Base


class Routine(Base):
    __tablename__ = "routines"

    __table_args__ = (
        CheckConstraint(
            "frequency IN ('daily', 'weekly', 'monthly')",
            name="ck_routines_frequency",
        ),
        CheckConstraint(
            "repeat_interval >= 1",
            name="ck_routines_repeat_interval",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_routines_date_range",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    # Routine information
    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Section relationship
    section_id: Mapped[int | None] = mapped_column(
        ForeignKey("sections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Scheduling
    scheduled_time: Mapped[time | None] = mapped_column(
        Time,
        nullable=True,
    )

    # Recurrence configuration
    frequency: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    repeat_interval: Mapped[int] = mapped_column(
        Integer,
        default=1,
        server_default=text("1"),
        nullable=False,
    )

    weekdays: Mapped[list | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    # Routine date range
    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    # Active status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )

    # Creation timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
