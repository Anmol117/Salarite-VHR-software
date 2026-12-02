"""
End-to-end integration test for the full ATS workflow — Task 8.1.

Covers:
  Seed → Employer POST /tasks → HR PATCH status=in_progress + note →
  HR POST /interviews → HR PATCH status=completed →
  Employer GET /tasks (task shows completed) → Any user GET /interviews

Uses FastAPI TestClient (synchronous) with an in-memory SQLite StaticPool
and a dependency override for get_db.  Wires both tasks and interviews
routers through main.app.

Validates: Requirements 1.1, 2.1, 4.2, 5.1, 3.1
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
import main  # imports main.app which includes both routers


# ---------------------------------------------------------------------------
# In-memory DB + TestClient wired to main.app
# ---------------------------------------------------------------------------

_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
Base.metadata.create_all(bind=_engine)
_TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)


def _override_get_db():
    db = _TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


main.app.dependency_overrides[get_db] = _override_get_db

client = TestClient(main.app, raise_server_exceptions=True)


# ---------------------------------------------------------------------------
# Integration test: full ATS workflow
# ---------------------------------------------------------------------------

def test_full_ats_workflow():
    """
    Full ATS pipeline test:

    1. Seed DB with demo employer and HR users.
    2. Employer POSTs /tasks → task status == "pending".
    3. HR PATCHes /tasks/{id} with status="in_progress" + progress_note.
    4. HR POSTs /interviews linked to that task.
    5. HR PATCHes /tasks/{id} with status="completed".
    6. Employer GETs /tasks → task shows status == "completed".
    7. Any user GETs /interviews → interview is present with correct data.

    Validates: Requirements 1.1, 2.1, 4.2, 5.1, 3.1
    """

    # ------------------------------------------------------------------
    # Step 1 — Seed demo users via the /login endpoint (which also
    # proves login works) and capture their IDs.
    # We seed directly into the DB so the users exist for header auth.
    # ------------------------------------------------------------------
    from seed import run_seed
    from models import User

    db = _TestSessionLocal()
    try:
        run_seed(db)
        employer = db.query(User).filter(User.email == "employer@demo.com").first()
        hr = db.query(User).filter(User.email == "hr@demo.com").first()
        assert employer is not None, "employer@demo.com not found after seed"
        assert hr is not None, "hr@demo.com not found after seed"
        employer_id = employer.id
        hr_id = hr.id
    finally:
        db.close()

    # Confirm login works for both demo users (Requirement 1.1)
    login_resp = client.post(
        "/login",
        json={"email": "employer@demo.com", "password": "employer123"},
    )
    assert login_resp.status_code == 200, f"Employer login failed: {login_resp.text}"
    assert login_resp.json()["role"] == "employer"

    login_resp = client.post(
        "/login",
        json={"email": "hr@demo.com", "password": "hr123"},
    )
    assert login_resp.status_code == 200, f"HR login failed: {login_resp.text}"
    assert login_resp.json()["role"] == "hr"

    # ------------------------------------------------------------------
    # Step 2 — Employer POSTs /tasks
    # ------------------------------------------------------------------
    create_resp = client.post(
        "/tasks",
        json={
            "title": "Screen candidates for ML engineer role",
            "description": "Review 10 CVs and shortlist 3 candidates.",
            "assigned_to": hr_id,
        },
        headers={"X-User-Id": str(employer_id)},
    )
    assert create_resp.status_code == 201, f"Task creation failed: {create_resp.text}"
    task_data = create_resp.json()
    task_id = task_data["id"]

    # After step 2: status must be "pending"
    assert task_data["status"] == "pending", (
        f"Expected status='pending' after creation, got {task_data['status']!r}"
    )
    assert task_data["assigned_by"] == employer_id
    assert task_data["assigned_to"] == hr_id
    assert task_data["created_at"] is not None
    assert task_data["updated_at"] is not None

    # ------------------------------------------------------------------
    # Step 3 — HR PATCHes status to "in_progress" with a progress note
    # ------------------------------------------------------------------
    progress_note = "Started reviewing CVs. 4 of 10 reviewed so far."
    patch_resp = client.patch(
        f"/tasks/{task_id}",
        json={"status": "in_progress", "progress_note": progress_note},
        headers={"X-User-Id": str(hr_id)},
    )
    assert patch_resp.status_code == 200, f"PATCH in_progress failed: {patch_resp.text}"
    patched = patch_resp.json()

    # After step 3: status == "in_progress", progress_note is set
    assert patched["status"] == "in_progress", (
        f"Expected status='in_progress', got {patched['status']!r}"
    )
    assert patched["progress_note"] == progress_note, (
        f"Expected progress_note={progress_note!r}, got {patched['progress_note']!r}"
    )

    # ------------------------------------------------------------------
    # Step 4 — HR POSTs /interviews linked to that task
    # ------------------------------------------------------------------
    interview_payload = {
        "task_id": task_id,
        "candidate_name": "Alice Chen",
        "candidate_email": "alice.chen@example.com",
        "mode": "Video",           # mixed-case to verify normalization
        "scheduled_at": "2025-09-15T14:00:00",
    }
    interview_resp = client.post(
        "/interviews",
        json=interview_payload,
        headers={"X-User-Id": str(hr_id)},
    )
    assert interview_resp.status_code == 201, (
        f"Interview creation failed: {interview_resp.text}"
    )
    interview_data = interview_resp.json()
    interview_id = interview_data["id"]

    # Interview must have correct data
    assert interview_data["candidate_name"] == "Alice Chen"
    assert interview_data["candidate_email"] == "alice.chen@example.com"
    assert interview_data["mode"] == "video", (
        f"mode should be normalized to 'video', got {interview_data['mode']!r}"
    )
    assert interview_data["status"] == "scheduled", (
        f"Expected status='scheduled', got {interview_data['status']!r}"
    )
    assert interview_data["task_id"] == task_id
    assert interview_data["created_by"] == hr_id

    # ------------------------------------------------------------------
    # Step 5 — HR PATCHes task status to "completed"
    # ------------------------------------------------------------------
    complete_resp = client.patch(
        f"/tasks/{task_id}",
        json={"status": "completed"},
        headers={"X-User-Id": str(hr_id)},
    )
    assert complete_resp.status_code == 200, (
        f"PATCH completed failed: {complete_resp.text}"
    )
    completed_task = complete_resp.json()

    # After step 5: status == "completed"
    assert completed_task["status"] == "completed", (
        f"Expected status='completed', got {completed_task['status']!r}"
    )
    # Previous progress note should still be present (partial update preserves fields)
    assert completed_task["progress_note"] == progress_note, (
        f"progress_note should be unchanged: {completed_task['progress_note']!r}"
    )

    # ------------------------------------------------------------------
    # Step 6 — Employer GETs /tasks and verifies the task is completed
    # ------------------------------------------------------------------
    tasks_resp = client.get(
        "/tasks",
        headers={"X-User-Id": str(employer_id)},
    )
    assert tasks_resp.status_code == 200, f"Employer GET /tasks failed: {tasks_resp.text}"
    all_tasks = tasks_resp.json()

    # Find the task we created
    matching = [t for t in all_tasks if t["id"] == task_id]
    assert len(matching) == 1, f"Task {task_id} not found in employer task list"
    final_task = matching[0]
    assert final_task["status"] == "completed", (
        f"Employer sees task status as {final_task['status']!r}, expected 'completed'"
    )

    # ------------------------------------------------------------------
    # Step 7 — Any user GETs /interviews and verifies the interview
    # ------------------------------------------------------------------
    interviews_resp = client.get(
        "/interviews",
        headers={"X-User-Id": str(employer_id)},  # employer acts as "any user"
    )
    assert interviews_resp.status_code == 200, (
        f"GET /interviews failed: {interviews_resp.text}"
    )
    all_interviews = interviews_resp.json()

    matching_interviews = [i for i in all_interviews if i["id"] == interview_id]
    assert len(matching_interviews) == 1, (
        f"Interview {interview_id} not found in GET /interviews response"
    )
    found = matching_interviews[0]
    assert found["mode"] == "video"
    assert found["candidate_name"] == "Alice Chen"
    assert found["candidate_email"] == "alice.chen@example.com"
    assert found["status"] == "scheduled"
    assert found["task_id"] == task_id
