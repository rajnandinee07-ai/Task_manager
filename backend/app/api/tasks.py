
from datetime import date, datetime, time, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.database.connection import SessionLocal
from backend.app.models.task import Task
from backend.app.models.task_event import TaskEvent
from backend.app.models.section import Section
from backend.app.models.routine import Routine


router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =========================================================
# REQUEST SCHEMAS
# =========================================================

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    planned_date: date
    scheduled_time: time | None = None
    section_id: int | None = None
    routine_id: int | None = None
    priority: Literal["low", "medium", "high"] = "medium"

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Task title cannot be empty.")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


# =========================================================
# RESPONSE SCHEMAS
# =========================================================

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str | None
    section_id: int | None
    routine_id: int | None
    priority: str
    status: str
    planned_date: date
    scheduled_time: time | None
    created_at: datetime
    completed_at: datetime | None
    missed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


# =========================================================
# CREATE TASK
# =========================================================

@router.post(
    "/",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
):
    if task_data.section_id is not None:
        section = db.get(Section, task_data.section_id)

        if section is None or not section.is_active:
            raise HTTPException(404, "Active section not found.")

    if task_data.routine_id is not None:
        routine = db.get(Routine, task_data.routine_id)

        if routine is None or not routine.is_active:
            raise HTTPException(404, "Active routine not found.")

    task = Task(
        title=task_data.title,
        description=task_data.description,
        planned_date=task_data.planned_date,
        scheduled_time=task_data.scheduled_time,
        section_id=task_data.section_id,
        routine_id=task_data.routine_id,
        priority=task_data.priority,
        status="pending",
    )

    try:
        db.add(task)
        db.flush()

        db.add(
            TaskEvent(
                task_id=task.id,
                event_type="created",
                details={"status": "pending"},
            )
        )

        db.commit()
        db.refresh(task)

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Task conflicts with an existing database constraint.",
        ) from exc

    return task


# =========================================================
# GET ALL TASKS
# =========================================================

@router.get("/", response_model=list[TaskResponse])
def get_tasks(db: Session = Depends(get_db)):
    return (
        db.query(Task)
        .order_by(
            Task.planned_date.asc(),
            Task.created_at.desc(),
        )
        .all()
    )


# =========================================================
# GET SINGLE TASK
# =========================================================

@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(404, "Task not found.")

    return task


# =========================================================
# TOGGLE TASK STATUS
# =========================================================

@router.patch(
    "/{task_id}/toggle",
    response_model=TaskResponse,
)
def toggle_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(404, "Task not found.")

    previous_status = task.status

    if previous_status == "pending":
        task.status = "completed"
        task.completed_at = datetime.now(timezone.utc)
        task.missed_at = None
        event_type = "completed"

    else:
        task.status = "pending"
        task.completed_at = None
        task.missed_at = None
        event_type = "reopened"

    try:
        db.add(
            TaskEvent(
                task_id=task.id,
                event_type=event_type,
                details={
                    "from_status": previous_status,
                    "to_status": task.status,
                },
            )
        )

        db.commit()
        db.refresh(task)

    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Task status update conflicts with a database constraint.",
        ) from exc

    return task
