from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, field_validator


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
    title: str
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
    created_at: datetime
    updated_at: datetime
    assigned_to_name: Optional[str] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Interview
# ---------------------------------------------------------------------------

VALID_MODES = {"voice", "video", "chat"}


class InterviewCreate(BaseModel):
    task_id: Optional[int] = None
    candidate_name: str
    candidate_email: str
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
    scheduled_at: datetime
    status: str
    created_by: int

    model_config = {"from_attributes": True}
