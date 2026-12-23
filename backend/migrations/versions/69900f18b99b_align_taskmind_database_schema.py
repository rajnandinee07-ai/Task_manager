
"""Align TaskMind database schema with current models.

Revision ID: 69900f18b99b
Revises:
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "69900f18b99b"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


APPLICATION_TABLES = (
    "sections",
    "routines",
    "tasks",
    "task_events",
    "notification_rules",
    "notification_settings",
)


def assert_application_tables_empty(action: str) -> None:
    """Prevent destructive schema changes when application data exists."""

    connection = op.get_bind()
    non_empty_tables = []

    for table in APPLICATION_TABLES:
        has_records = connection.execute(
            sa.text(
                f'SELECT EXISTS (SELECT 1 FROM "{table}" LIMIT 1)'
            )
        ).scalar_one()

        if has_records:
            non_empty_tables.append(table)

    if non_empty_tables:
        raise RuntimeError(
            f"Migration {action} stopped. "
            f"These tables contain records: {non_empty_tables}. "
            "A separate data-preserving migration is required."
        )


def upgrade() -> None:
    """Upgrade the legacy TaskMind schema."""

    # Safety check: do not discard legacy data.
    assert_application_tables_empty("upgrade")

    # --------------------------------------------------
    # 1. SECTIONS
    # --------------------------------------------------

    op.add_column(
        "sections",
        sa.Column(
            "is_default",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )

    op.alter_column(
        "sections",
        "created_at",
        existing_type=postgresql.TIMESTAMP(timezone=False),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
        server_default=sa.text("now()"),
        postgresql_using="created_at AT TIME ZONE 'Asia/Kolkata'",
    )

    # --------------------------------------------------
    # 2. ROUTINES
    # --------------------------------------------------

    # Update the old relationship's delete behavior.
    op.drop_constraint(
        "routines_section_id_fkey",
        "routines",
        type_="foreignkey",
    )

    # The old recurrence field is being replaced.
    # The safety check above guarantees it contains no records.
    op.drop_column("routines", "repeat_rule")

    op.add_column(
        "routines",
        sa.Column("frequency", sa.String(length=20), nullable=True),
    )

    op.add_column(
        "routines",
        sa.Column(
            "repeat_interval",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
    )

    op.add_column(
        "routines",
        sa.Column(
            "weekdays",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )

    op.add_column(
        "routines",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # Establish a deterministic initial recurrence value.
    op.execute(
        "UPDATE routines SET frequency = 'daily' "
        "WHERE frequency IS NULL"
    )

    op.alter_column(
        "routines",
        "frequency",
        existing_type=sa.String(length=20),
        nullable=False,
    )

    op.alter_column(
        "routines",
        "is_active",
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default=sa.text("true"),
    )

    op.create_index(
        "ix_routines_section_id",
        "routines",
        ["section_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_routines_section_id_sections",
        "routines",
        "sections",
        ["section_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_check_constraint(
        "ck_routines_frequency",
        "routines",
        "frequency IN ('daily', 'weekly', 'monthly')",
    )

    op.create_check_constraint(
        "ck_routines_repeat_interval",
        "routines",
        "repeat_interval >= 1",
    )

    op.create_check_constraint(
        "ck_routines_date_range",
        "routines",
        "end_date IS NULL OR end_date >= start_date",
    )

    # --------------------------------------------------
    # 3. TASKS
    # --------------------------------------------------

    op.add_column(
        "tasks",
        sa.Column("section_id", sa.Integer(), nullable=True),
    )

    op.add_column(
        "tasks",
        sa.Column("routine_id", sa.Integer(), nullable=True),
    )

    op.add_column(
        "tasks",
        sa.Column("planned_date", sa.Date(), nullable=True),
    )

    op.add_column(
        "tasks",
        sa.Column("scheduled_time", sa.Time(), nullable=True),
    )

    op.add_column(
        "tasks",
        sa.Column(
            "missed_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    # Preserve scheduling meaning when replacing due_at.
    op.execute(
        """
        UPDATE tasks
        SET
            planned_date = COALESCE(due_at::date, created_at::date),
            scheduled_time = due_at::time
        WHERE planned_date IS NULL
        """
    )

    op.alter_column(
        "tasks",
        "planned_date",
        existing_type=sa.Date(),
        nullable=False,
    )

    op.alter_column(
        "tasks",
        "created_at",
        existing_type=postgresql.TIMESTAMP(timezone=False),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
        server_default=sa.text("now()"),
        postgresql_using="created_at AT TIME ZONE 'Asia/Kolkata'",
    )

    op.alter_column(
        "tasks",
        "completed_at",
        existing_type=postgresql.TIMESTAMP(timezone=False),
        type_=sa.DateTime(timezone=True),
        existing_nullable=True,
        postgresql_using="completed_at AT TIME ZONE 'Asia/Kolkata'",
    )

    op.alter_column(
        "tasks",
        "priority",
        existing_type=sa.String(length=20),
        existing_nullable=False,
        server_default=sa.text("'medium'"),
    )

    op.alter_column(
        "tasks",
        "status",
        existing_type=sa.String(length=20),
        existing_nullable=False,
        server_default=sa.text("'pending'"),
    )

    # Indexes
    op.create_index(
        "ix_tasks_planned_date",
        "tasks",
        ["planned_date"],
        unique=False,
    )

    op.create_index(
        "ix_tasks_routine_id",
        "tasks",
        ["routine_id"],
        unique=False,
    )

    op.create_index(
        "ix_tasks_section_id",
        "tasks",
        ["section_id"],
        unique=False,
    )

    op.create_index(
        "ix_tasks_status",
        "tasks",
        ["status"],
        unique=False,
    )

    # Relationships
    op.create_foreign_key(
        "fk_tasks_section_id_sections",
        "tasks",
        "sections",
        ["section_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.create_foreign_key(
        "fk_tasks_routine_id_routines",
        "tasks",
        "routines",
        ["routine_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # Constraints
    op.create_unique_constraint(
        "uq_tasks_routine_planned_date",
        "tasks",
        ["routine_id", "planned_date"],
    )

    op.create_check_constraint(
        "ck_tasks_priority",
        "tasks",
        "priority IN ('low', 'medium', 'high')",
    )

    op.create_check_constraint(
        "ck_tasks_status",
        "tasks",
        "status IN ('pending', 'completed', 'missed')",
    )

    op.create_check_constraint(
        "ck_tasks_completion_missed_exclusive",
        "tasks",
        "NOT (completed_at IS NOT NULL AND missed_at IS NOT NULL)",
    )

    op.create_check_constraint(
        "ck_tasks_completed_timestamp",
        "tasks",
        "status != 'completed' OR completed_at IS NOT NULL",
    )

    op.create_check_constraint(
        "ck_tasks_missed_timestamp",
        "tasks",
        "status != 'missed' OR missed_at IS NOT NULL",
    )

    # The old field has been replaced after scheduling extraction.
    op.drop_column("tasks", "due_at")

    # --------------------------------------------------
    # 4. TASK EVENTS
    # --------------------------------------------------

    op.drop_constraint(
        "task_events_task_id_fkey",
        "task_events",
        type_="foreignkey",
    )

    # Rename instead of discarding the old event timestamp.
    op.alter_column(
        "task_events",
        "created_at",
        new_column_name="occurred_at",
        existing_type=postgresql.TIMESTAMP(timezone=False),
        existing_nullable=False,
    )

    op.alter_column(
        "task_events",
        "occurred_at",
        existing_type=postgresql.TIMESTAMP(timezone=False),
        type_=sa.DateTime(timezone=True),
        existing_nullable=False,
        server_default=sa.text("now()"),
        postgresql_using="occurred_at AT TIME ZONE 'Asia/Kolkata'",
    )

    op.add_column(
        "task_events",
        sa.Column("previous_date", sa.Date(), nullable=True),
    )

    op.add_column(
        "task_events",
        sa.Column("new_date", sa.Date(), nullable=True),
    )

    op.add_column(
        "task_events",
        sa.Column(
            "details",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )

    op.create_foreign_key(
        "fk_task_events_task_id_tasks",
        "task_events",
        "tasks",
        ["task_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    op.create_index(
        "ix_task_events_task_occurred",
        "task_events",
        ["task_id", "occurred_at"],
        unique=False,
    )

    op.create_check_constraint(
        "ck_task_events_event_type",
        "task_events",
        "event_type IN "
        "('created', 'completed', 'reopened', 'missed', 'rescheduled')",
    )

    # --------------------------------------------------
    # 5. NOTIFICATION RULES
    # --------------------------------------------------

    # Replace the old weekly JSON validation with a safe CASE expression.
    op.drop_constraint(
        "ck_notification_rules_weekdays",
        "notification_rules",
        type_="check",
    )

    op.create_check_constraint(
        "ck_notification_rules_weekdays",
        "notification_rules",
        "frequency != 'weekly' OR "
        "CASE "
        "WHEN jsonb_typeof(weekdays) = 'array' "
        "THEN jsonb_array_length(weekdays) > 0 "
        "ELSE false "
        "END",
    )


def downgrade() -> None:
    """Restore the previous legacy schema."""

    # Do not discard data created after the upgrade.
    assert_application_tables_empty("downgrade")

    # --------------------------------------------------
    # 1. NOTIFICATION RULES
    # --------------------------------------------------

    op.drop_constraint(
        "ck_notification_rules_weekdays",
        "notification_rules",
        type_="check",
    )

    op.create_check_constraint(
        "ck_notification_rules_weekdays",
        "notification_rules",
        "frequency != 'weekly' OR "
        "(weekdays IS NOT NULL AND "
        "jsonb_typeof(weekdays) = 'array' AND "
        "jsonb_array_length(weekdays) > 0)",
    )

    # --------------------------------------------------
    # 2. TASKS
    # --------------------------------------------------

    op.drop_constraint(
        "ck_tasks_missed_timestamp",
        "tasks",
        type_="check",
    )

    op.drop_constraint(
        "ck_tasks_completed_timestamp",
        "tasks",
        type_="check",
    )

    op.drop_constraint(
        "ck_tasks_completion_missed_exclusive",
        "tasks",
        type_="check",
    )

    op.drop_constraint(
        "ck_tasks_priority",
        "tasks",
        type_="check",
    )

    op.drop_constraint(
        "ck_tasks_status",
        "tasks",
        type_="check",
    )

    op.drop_constraint(
        "uq_tasks_routine_planned_date",
        "tasks",
        type_="unique",
    )

    op.drop_constraint(
        "fk_tasks_section_id_sections",
        "tasks",
        type_="foreignkey",
    )

    op.drop_constraint(
        "fk_tasks_routine_id_routines",
        "tasks",
        type_="foreignkey",
    )

    op.drop_index("ix_tasks_status", table_name="tasks")
    op.drop_index("ix_tasks_section_id", table_name="tasks")
    op.drop_index("ix_tasks_routine_id", table_name="tasks")
    op.drop_index("ix_tasks_planned_date", table_name="tasks")

    op.add_column(
        "tasks",
        sa.Column(
            "due_at",
            postgresql.TIMESTAMP(timezone=False),
            nullable=True,
        ),
    )

    op.alter_column(
        "tasks",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(timezone=False),
        existing_nullable=False,
        existing_server_default=sa.text("now()"),
        server_default=None,
        postgresql_using="created_at AT TIME ZONE 'Asia/Kolkata'",
    )

    op.alter_column(
        "tasks",
        "completed_at",
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(timezone=False),
        existing_nullable=True,
        postgresql_using="completed_at AT TIME ZONE 'Asia/Kolkata'",
    )

    op.alter_column(
        "tasks",
        "priority",
        existing_type=sa.String(length=20),
        existing_nullable=False,
        existing_server_default=sa.text("'medium'"),
        server_default=None,
    )

    op.alter_column(
        "tasks",
        "status",
        existing_type=sa.String(length=20),
        existing_nullable=False,
        existing_server_default=sa.text("'pending'"),
        server_default=None,
    )

    op.drop_column("tasks", "missed_at")
    op.drop_column("tasks", "scheduled_time")
    op.drop_column("tasks", "planned_date")
    op.drop_column("tasks", "routine_id")
    op.drop_column("tasks", "section_id")

    # --------------------------------------------------
    # 3. TASK EVENTS
    # --------------------------------------------------

    op.drop_constraint(
        "ck_task_events_event_type",
        "task_events",
        type_="check",
    )

    op.drop_constraint(
        "fk_task_events_task_id_tasks",
        "task_events",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_task_events_task_occurred",
        table_name="task_events",
    )

    op.alter_column(
        "task_events",
        "occurred_at",
        new_column_name="created_at",
        existing_type=sa.DateTime(timezone=True),
        existing_nullable=False,
    )

    op.alter_column(
        "task_events",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(timezone=False),
        existing_nullable=False,
        existing_server_default=sa.text("now()"),
        server_default=None,
        postgresql_using="created_at AT TIME ZONE 'Asia/Kolkata'",
    )

    op.drop_column("task_events", "details")
    op.drop_column("task_events", "new_date")
    op.drop_column("task_events", "previous_date")

    op.create_foreign_key(
        "task_events_task_id_fkey",
        "task_events",
        "tasks",
        ["task_id"],
        ["id"],
    )

    # --------------------------------------------------
    # 4. ROUTINES
    # --------------------------------------------------

    op.drop_constraint(
        "ck_routines_date_range",
        "routines",
        type_="check",
    )

    op.drop_constraint(
        "ck_routines_repeat_interval",
        "routines",
        type_="check",
    )

    op.drop_constraint(
        "ck_routines_frequency",
        "routines",
        type_="check",
    )

    op.drop_constraint(
        "fk_routines_section_id_sections",
        "routines",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_routines_section_id",
        table_name="routines",
    )

    op.add_column(
        "routines",
        sa.Column(
            "repeat_rule",
            sa.String(length=100),
            nullable=False,
        ),
    )

    op.alter_column(
        "routines",
        "is_active",
        existing_type=sa.Boolean(),
        existing_nullable=False,
        existing_server_default=sa.text("true"),
        server_default=None,
    )

    op.drop_column("routines", "created_at")
    op.drop_column("routines", "weekdays")
    op.drop_column("routines", "repeat_interval")
    op.drop_column("routines", "frequency")

    op.create_foreign_key(
        "routines_section_id_fkey",
        "routines",
        "sections",
        ["section_id"],
        ["id"],
    )

    # --------------------------------------------------
    # 5. SECTIONS
    # --------------------------------------------------

    op.alter_column(
        "sections",
        "created_at",
        existing_type=sa.DateTime(timezone=True),
        type_=postgresql.TIMESTAMP(timezone=False),
        existing_nullable=False,
        existing_server_default=sa.text("now()"),
        server_default=None,
        postgresql_using="created_at AT TIME ZONE 'Asia/Kolkata'",
    )

    op.drop_column("sections", "is_default")
