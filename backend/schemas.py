from datetime import datetime, timezone
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, PlainSerializer, field_validator


def _to_utc_z(d: datetime) -> str:
    """Naive datetimes in the DB are UTC. Emit them with a Z so browsers parse them correctly."""
    d = d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d.astimezone(timezone.utc)
    return d.isoformat().replace("+00:00", "Z")


UTCDateTime = Annotated[datetime, PlainSerializer(_to_utc_z, return_type=str, when_used="json")]


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Task
# ---------------------------------------------------------------------------

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    description: Optional[str] = None
    assigned_to: int


class TaskUpdate(BaseModel):
    status: Optional[Literal["pending", "in_progress", "completed"]] = None
    progress_note: Optional[str] = None

    # NOTE: Both fields being None is valid at the schema level.
    # The endpoint layer is responsible for rejecting requests where both are None.
    # Use `task_update.status is None and task_update.progress_note is None` to detect.


class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    assigned_by: int
    assigned_to: int
    status: str
    progress_note: Optional[str] = None
    created_at: UTCDateTime
    updated_at: UTCDateTime
    assigned_to_name: Optional[str] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Interview
# ---------------------------------------------------------------------------

VALID_MODES = {"voice", "video", "chat"}


class InterviewCreate(BaseModel):
    task_id: Optional[int] = None
    candidate_name: str = Field(min_length=1, max_length=100)
    candidate_email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    mode: str
    scheduled_at: datetime

    @field_validator("mode", mode="before")
    @classmethod
    def normalize_and_validate_mode(cls, v: str) -> str:
        normalized = v.lower()
        if normalized not in VALID_MODES:
            raise ValueError(
                f"mode must be one of: {', '.join(sorted(VALID_MODES))}"
            )
        return normalized


class InterviewUpdate(BaseModel):
    status: Literal["scheduled", "completed", "cancelled"]


class InterviewResponse(BaseModel):
    id: int
    task_id: Optional[int] = None
    candidate_name: str
    candidate_email: str
    mode: str
    scheduled_at: UTCDateTime
    status: str
    created_by: int

    model_config = {"from_attributes": True}
