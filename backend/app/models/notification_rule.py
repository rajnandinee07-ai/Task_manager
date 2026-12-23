
from datetime import date, datetime, time
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Index,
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


class NotificationRule(Base):
    __tablename__ = "notification_rules"

    __table_args__ = (
        CheckConstraint(
            "frequency IN ('daily', 'weekly', 'once')",
            name="ck_notification_rules_frequency",
        ),
        CheckConstraint(
            "frequency != 'once' OR reminder_date IS NOT NULL",
            name="ck_notification_rules_once_date",
        ),
        CheckConstraint(
            "frequency != 'weekly' OR "
            "CASE "
            "WHEN jsonb_typeof(weekdays) = 'array' "
            "THEN jsonb_array_length(weekdays) > 0 "
            "ELSE false "
            "END",
            name="ck_notification_rules_weekdays",
        ),
        Index(
            "ix_notification_rules_enabled_time",
            "is_enabled",
            "reminder_time",
        ),
    )

    # Primary key
    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    # Notification information
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Reminder schedule
    reminder_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )

    frequency: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    weekdays: Mapped[list[Any] | None] = mapped_column(
        JSONB,
        nullable=True,
    )

    reminder_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    # Enable/disable notification
    is_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False,
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
