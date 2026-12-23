
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from backend.app.database.connection import SessionLocal
from backend.app.models.section import Section


router = APIRouter(prefix="/api/sections", tags=["Sections"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# REQUEST SCHEMAS

class SectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    icon: str | None = Field(default=None, max_length=20)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Section name cannot be empty.")
        return value

    @field_validator("icon")
    @classmethod
    def clean_icon(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None


# RESPONSE SCHEMAS

class SectionResponse(BaseModel):
    id: int
    name: str
    icon: str | None
    is_default: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# CREATE SECTION

@router.post(
    "/",
    response_model=SectionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_section(
    section_data: SectionCreate,
    db: Session = Depends(get_db),
):
    section = Section(
        name=section_data.name,
        icon=section_data.icon,
    )

    db.add(section)
    db.commit()
    db.refresh(section)

    return section


# GET ALL ACTIVE SECTIONS

@router.get("/", response_model=list[SectionResponse])
def get_sections(db: Session = Depends(get_db)):
    return (
        db.query(Section)
        .filter(Section.is_active.is_(True))
        .order_by(Section.created_at.asc())
        .all()
    )


# GET SINGLE SECTION

@router.get("/{section_id}", response_model=SectionResponse)
def get_section(
    section_id: int,
    db: Session = Depends(get_db),
):
    section = db.get(Section, section_id)

    if section is None or not section.is_active:
        raise HTTPException(404, "Section not found.")

    return section
