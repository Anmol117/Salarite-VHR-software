"""
Interview endpoints — Task 7.

Routes:
  POST  /interviews        — schedule a new interview (7.1)
  GET   /interviews        — list all interviews (7.3)
  PATCH /interviews/{id}   — update interview status (7.4)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Interview, Task, User
from schemas import InterviewCreate, InterviewResponse, InterviewUpdate

router = APIRouter()


# ---------------------------------------------------------------------------
# Auth helper
# ---------------------------------------------------------------------------

def _get_current_user(
    x_user_id: int = Depends(lambda: None),  # placeholder — overridden below
    db: Session = Depends(get_db),
) -> User:
    raise NotImplementedError  # replaced by explicit Header usage in each route


from fastapi import Header


def _require_user(
    x_user_id: int = Header(..., alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    user = db.query(User).filter(User.id == x_user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return user


# ---------------------------------------------------------------------------
# 7.1 — POST /interviews
# ---------------------------------------------------------------------------

@router.post("/interviews", response_model=InterviewResponse, status_code=201)
def create_interview(
    body: InterviewCreate,
    current_user: User = Depends(_require_user),
    db: Session = Depends(get_db),
) -> InterviewResponse:
    """
    Schedule a new interview.

    - mode is already normalized to lowercase by the InterviewCreate validator.
    - Persists with status="scheduled" and created_by=current_user.id.
    - Accepts an optional task_id.

    Validates: Requirements 5.1, 5.2, 5.3, 5.4
    """
    if current_user.role != "hr":
        raise HTTPException(status_code=403, detail="Only Virtual HR can schedule interviews")
    if body.task_id is not None and db.get(Task, body.task_id) is None:
        raise HTTPException(status_code=422, detail="task_id does not exist")

    interview = Interview(
        task_id=body.task_id,
        candidate_name=body.candidate_name,
        candidate_email=body.candidate_email,
        mode=body.mode,
        scheduled_at=body.scheduled_at,
        status="scheduled",
        created_by=current_user.id,
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)
    return InterviewResponse.model_validate(interview)


# ---------------------------------------------------------------------------
# 7.3 — GET /interviews
# ---------------------------------------------------------------------------

@router.get("/interviews", response_model=list[InterviewResponse])
def list_interviews(
    current_user: User = Depends(_require_user),
    db: Session = Depends(get_db),
) -> list[InterviewResponse]:
    """
    Return all interview records.

    Validates: Requirement 6.1
    """
    interviews = db.query(Interview).all()
    return [InterviewResponse.model_validate(i) for i in interviews]


# ---------------------------------------------------------------------------
# 7.4 — PATCH /interviews/{id}
# ---------------------------------------------------------------------------

@router.patch("/interviews/{interview_id}", response_model=InterviewResponse)
def update_interview(
    interview_id: int,
    body: InterviewUpdate,
    current_user: User = Depends(_require_user),
    db: Session = Depends(get_db),
) -> InterviewResponse:
    """
    Update an interview's status.

    - 404 if the interview does not exist.
    - Updates and returns the interview record.

    Validates: Requirements 5.5, 5.6
    """
    interview = db.query(Interview).filter(Interview.id == interview_id).first()
    if interview is None:
        raise HTTPException(status_code=404, detail="Not found")

    interview.status = body.status
    db.commit()
    db.refresh(interview)
    return InterviewResponse.model_validate(interview)
