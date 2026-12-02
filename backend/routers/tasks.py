"""
Task CRUD endpoints — Task 5.

Routes:
  GET  /users/hr          — list HR users (5.1)
  POST /tasks             — create task (5.2)
  GET  /tasks             — list tasks, role-filtered (5.4)
  PATCH /tasks/{id}       — partial update task (5.6)
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Task, User
from schemas import TaskCreate, TaskResponse, TaskUpdate, UserResponse

router = APIRouter()


# ---------------------------------------------------------------------------
# Auth helper (local, mirroring main.py — will be consolidated in Task 15)
# ---------------------------------------------------------------------------

def _get_current_user(
    x_user_id: int = Header(..., alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    user = db.query(User).filter(User.id == x_user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return user


# ---------------------------------------------------------------------------
# Utility
# ---------------------------------------------------------------------------

def _task_to_response(task: Task) -> TaskResponse:
    """Convert an ORM Task to a TaskResponse, joining the assignee name."""
    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        assigned_by=task.assigned_by,
        assigned_to=task.assigned_to,
        status=task.status,
        progress_note=task.progress_note,
        created_at=task.created_at,
        updated_at=task.updated_at,
        assigned_to_name=task.assignee.name if task.assignee else None,
    )


# ---------------------------------------------------------------------------
# 5.1 — GET /users/hr
# ---------------------------------------------------------------------------

@router.get("/users/hr", response_model=list[UserResponse])
def list_hr_users(db: Session = Depends(get_db)) -> list[UserResponse]:
    """
    Return all users with role == "hr".

    Validates: Requirement 2.3
    """
    users = db.query(User).filter(User.role == "hr").all()
    return users


# ---------------------------------------------------------------------------
# 5.2 — POST /tasks
# ---------------------------------------------------------------------------

@router.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(
    body: TaskCreate,
    current_user: User = Depends(_get_current_user),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """
    Create a new task assigned to an HR user.

    - Sets status to "pending".
    - Sets assigned_by to the requesting user's ID.
    - Sets created_at and updated_at to current UTC time.

    Validates: Requirements 2.1, 2.2, 2.4
    """
    if current_user.role != "employer":
        raise HTTPException(status_code=403, detail="Only employers can assign tasks")

    assignee = db.query(User).filter(User.id == body.assigned_to, User.role == "hr").first()
    if assignee is None:
        raise HTTPException(status_code=422, detail="assigned_to must be an existing HR user")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    task = Task(
        title=body.title,
        description=body.description,
        assigned_by=current_user.id,
        assigned_to=body.assigned_to,
        status="pending",
        created_at=now,
        updated_at=now,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return _task_to_response(task)


# ---------------------------------------------------------------------------
# 5.4 — GET /tasks
# ---------------------------------------------------------------------------

@router.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    current_user: User = Depends(_get_current_user),
    db: Session = Depends(get_db),
) -> list[TaskResponse]:
    """
    Return tasks filtered by role:
    - employer: all tasks
    - hr: only tasks assigned to the requesting user

    Validates: Requirements 3.1, 4.1
    """
    if current_user.role == "employer":
        tasks = db.query(Task).all()
    else:
        tasks = db.query(Task).filter(Task.assigned_to == current_user.id).all()

    return [_task_to_response(t) for t in tasks]


# ---------------------------------------------------------------------------
# 5.6 — PATCH /tasks/{id}
# ---------------------------------------------------------------------------

@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    body: TaskUpdate,
    current_user: User = Depends(_get_current_user),
    db: Session = Depends(get_db),
) -> TaskResponse:
    """
    Partially update a task's status and/or progress note.

    - 422 if both status and progress_note are None.
    - 404 if the task does not exist.
    - 403 if the task is not assigned to the requesting user.
    - Updates updated_at to current UTC time.

    Validates: Requirements 4.2, 4.3, 4.4
    """
    if body.status is None and body.progress_note is None:
        raise HTTPException(
            status_code=422,
            detail="At least one of status or progress_note must be provided",
        )

    task = db.query(Task).filter(Task.id == task_id).first()
    if task is None:
        raise HTTPException(status_code=404, detail="Not found")

    if task.assigned_to != current_user.id:
        raise HTTPException(status_code=403, detail="Forbidden")

    if body.status is not None:
        task.status = body.status
    if body.progress_note is not None:
        task.progress_note = body.progress_note

    task.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

    db.commit()
    db.refresh(task)
    return _task_to_response(task)
