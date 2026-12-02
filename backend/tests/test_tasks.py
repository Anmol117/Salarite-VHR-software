"""
Property-based tests for task CRUD endpoints (Task 5).

Properties covered:
  Property 1 (5.3): Task creation sets correct initial state
  Property 2 (5.5): HR task isolation
  Property 3 (5.7): Task PATCH partial update correctness
  Property 6 (5.5): Employer sees all tasks
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from hypothesis import given, settings, assume
import hypothesis.strategies as st

from database import Base, get_db
from models import User, Task
from routers.tasks import router as tasks_router


# ---------------------------------------------------------------------------
# In-memory app + DB factory (StaticPool keeps a single connection in-memory)
# ---------------------------------------------------------------------------

def make_test_app():
    """
    Create a fresh FastAPI test app wired to a single in-memory SQLite
    connection (StaticPool) so all sessions see the same data.
    Returns (TestClient, session_factory).
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    app = FastAPI()
    app.include_router(tasks_router)

    def override_get_db():
        db = TestSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app, raise_server_exceptions=True)
    return client, TestSessionLocal


def seed_users(db: Session):
    """Insert one employer and one HR user, return them."""
    employer = User(name="Test Employer", email="employer@test.com", password="pass", role="employer")
    hr = User(name="Test HR", email="hr@test.com", password="pass", role="hr")
    db.add_all([employer, hr])
    db.commit()
    db.refresh(employer)
    db.refresh(hr)
    return employer, hr


def seed_extra_hr(db: Session, index: int) -> User:
    """Add an additional HR user with a unique index."""
    hr = User(
        name=f"Extra HR {index}",
        email=f"extrahr{index}@test.com",
        password="pass",
        role="hr",
    )
    db.add(hr)
    db.commit()
    db.refresh(hr)
    return hr


# ---------------------------------------------------------------------------
# Strategies
# ---------------------------------------------------------------------------

title_strategy = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs")),
    min_size=1,
    max_size=80,
)

description_strategy = st.one_of(
    st.none(),
    st.text(
        alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs")),
        min_size=0,
        max_size=100,
    ),
)


# ---------------------------------------------------------------------------
# Property 1: Task creation sets correct initial state
# Feature: salarite-vhr, Property 1: Task creation sets correct initial state
# ---------------------------------------------------------------------------

@given(title=title_strategy, description=description_strategy)
@settings(max_examples=50)
def test_task_creation_initial_state(title: str, description):
    """
    # Feature: salarite-vhr, Property 1: Task creation sets correct initial state

    For any valid TaskCreate payload (title, description, assigned_to),
    the POST /tasks response SHALL have:
      - status == "pending"
      - created_at non-null
      - updated_at == created_at
      - assigned_by == requesting employer's user ID

    Validates: Requirements 2.1, 2.4
    """
    assume(title.strip())  # skip whitespace-only titles

    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        employer, hr = seed_users(db)
        employer_id = employer.id
        hr_id = hr.id
    finally:
        db.close()

    payload = {"title": title, "assigned_to": hr_id}
    if description is not None:
        payload["description"] = description

    resp = client.post(
        "/tasks",
        json=payload,
        headers={"X-User-Id": str(employer_id)},
    )

    assert resp.status_code == 201, f"Expected 201, got {resp.status_code}: {resp.text}"
    data = resp.json()

    assert data["status"] == "pending", f"Expected pending, got {data['status']}"
    assert data["created_at"] is not None, "created_at should be non-null"
    assert data["updated_at"] is not None, "updated_at should be non-null"
    assert data["created_at"] == data["updated_at"], (
        f"updated_at should equal created_at on creation: "
        f"{data['created_at']} != {data['updated_at']}"
    )
    assert data["assigned_by"] == employer_id, (
        f"assigned_by should be {employer_id}, got {data['assigned_by']}"
    )


# ---------------------------------------------------------------------------
# Property 2 & 6: HR task isolation + Employer sees all tasks
# Feature: salarite-vhr, Property 2: HR task isolation
# Feature: salarite-vhr, Property 6: Employer sees all tasks
# ---------------------------------------------------------------------------

@given(
    num_hr=st.integers(min_value=2, max_value=4),
    tasks_per_hr=st.integers(min_value=1, max_value=5),
)
@settings(max_examples=50)
def test_hr_task_isolation_and_employer_sees_all(num_hr: int, tasks_per_hr: int):
    """
    # Feature: salarite-vhr, Property 2: HR task isolation
    # Feature: salarite-vhr, Property 6: Employer sees all tasks

    - GET /tasks as each HR user returns ONLY tasks assigned to that user.
    - GET /tasks as the employer returns ALL tasks across all HR users.

    Validates: Requirements 4.1, 3.1
    """
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        employer, first_hr = seed_users(db)
        hr_users = [first_hr]
        for i in range(1, num_hr):
            hr_users.append(seed_extra_hr(db, i))

        # Capture IDs while session is open
        employer_id = employer.id
        hr_ids = [hr.id for hr in hr_users]

        # Create tasks_per_hr tasks for each HR user
        for hr_id in hr_ids:
            for j in range(tasks_per_hr):
                task = Task(
                    title=f"Task {hr_id}-{j}",
                    assigned_by=employer_id,
                    assigned_to=hr_id,
                    status="pending",
                )
                db.add(task)
        db.commit()

        total_tasks = num_hr * tasks_per_hr
    finally:
        db.close()

    # Check each HR user sees only their own tasks
    for hr_id in hr_ids:
        resp = client.get(
            "/tasks",
            headers={"X-User-Id": str(hr_id)},
        )
        assert resp.status_code == 200, f"HR GET /tasks failed: {resp.text}"
        tasks = resp.json()
        assert len(tasks) == tasks_per_hr, (
            f"HR {hr_id} should see {tasks_per_hr} tasks, got {len(tasks)}"
        )
        for t in tasks:
            assert t["assigned_to"] == hr_id, (
                f"HR {hr_id} received task with assigned_to={t['assigned_to']}"
            )

    # Check employer sees all tasks
    emp_resp = client.get(
        "/tasks",
        headers={"X-User-Id": str(employer_id)},
    )
    assert emp_resp.status_code == 200, f"Employer GET /tasks failed: {emp_resp.text}"
    emp_tasks = emp_resp.json()
    assert len(emp_tasks) == total_tasks, (
        f"Employer should see {total_tasks} tasks, got {len(emp_tasks)}"
    )


# ---------------------------------------------------------------------------
# Property 3: Task PATCH partial update correctness
# Feature: salarite-vhr, Property 3: Task PATCH partial update correctness
# ---------------------------------------------------------------------------

@given(
    update_status=st.one_of(
        st.none(),
        st.sampled_from(["pending", "in_progress", "completed"]),
    ),
    update_note=st.one_of(
        st.none(),
        st.text(
            alphabet=st.characters(whitelist_categories=("Lu", "Ll", "Nd", "Zs")),
            min_size=1,
            max_size=100,
        ),
    ),
)
@settings(max_examples=50)
def test_task_patch_partial_update(update_status, update_note):
    """
    # Feature: salarite-vhr, Property 3: Task PATCH partial update correctness

    For any valid TaskUpdate payload (at least one field provided):
    - Only provided fields are changed; others remain unchanged.
    - A different HR user attempting to PATCH the task receives 403.

    Validates: Requirements 4.2
    """
    # At least one field must be provided (endpoint guard)
    assume(update_status is not None or update_note is not None)

    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        employer, hr = seed_users(db)
        other_hr = seed_extra_hr(db, 99)

        # Capture IDs while session is open
        employer_id = employer.id
        hr_id = hr.id
        other_hr_id = other_hr.id

        # Create a task with known initial values
        task = Task(
            title="Original Title",
            description="Original Description",
            assigned_by=employer_id,
            assigned_to=hr_id,
            status="pending",
            progress_note="Original note",
        )
        db.add(task)
        db.commit()
        db.refresh(task)

        task_id = task.id
        original_status = task.status
        original_note = task.progress_note
        original_title = task.title
        original_description = task.description
        original_assigned_by = task.assigned_by
        original_assigned_to = task.assigned_to
    finally:
        db.close()

    patch_body = {}
    if update_status is not None:
        patch_body["status"] = update_status
    if update_note is not None:
        patch_body["progress_note"] = update_note

    # Attempt by a different HR user — must get 403
    forbidden_resp = client.patch(
        f"/tasks/{task_id}",
        json=patch_body,
        headers={"X-User-Id": str(other_hr_id)},
    )
    assert forbidden_resp.status_code == 403, (
        f"Expected 403 from different HR, got {forbidden_resp.status_code}: {forbidden_resp.text}"
    )

    # Actual update by the assigned HR user
    update_resp = client.patch(
        f"/tasks/{task_id}",
        json=patch_body,
        headers={"X-User-Id": str(hr_id)},
    )
    assert update_resp.status_code == 200, (
        f"Expected 200 from assigned HR, got {update_resp.status_code}: {update_resp.text}"
    )

    data = update_resp.json()

    # Provided fields should be updated
    if update_status is not None:
        assert data["status"] == update_status, (
            f"status should be {update_status!r}, got {data['status']!r}"
        )
    else:
        assert data["status"] == original_status, (
            f"status should be unchanged ({original_status!r}), got {data['status']!r}"
        )

    if update_note is not None:
        assert data["progress_note"] == update_note, (
            f"progress_note should be {update_note!r}, got {data['progress_note']!r}"
        )
    else:
        assert data["progress_note"] == original_note, (
            f"progress_note should be unchanged ({original_note!r}), got {data['progress_note']!r}"
        )

    # Fields not in the patch should remain unchanged
    assert data["title"] == original_title
    assert data["description"] == original_description
    assert data["assigned_by"] == original_assigned_by
    assert data["assigned_to"] == original_assigned_to
    assert data["updated_at"] is not None
