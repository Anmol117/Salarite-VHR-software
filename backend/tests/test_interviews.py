"""
Tests for interview endpoints (Task 7).

Covers:
  - Example-based tests for POST, GET, and PATCH /interviews
  - Property 4 (7.2): Interview mode normalization round-trip

# Feature: salarite-vhr, Property 4: Interview mode normalization round-trip
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from hypothesis import given, settings
import hypothesis.strategies as st

from database import Base, get_db
from models import User
from routers.interviews import router as interviews_router

# ---------------------------------------------------------------------------
# Test app factory — fresh in-memory SQLite per test to avoid state bleed
# ---------------------------------------------------------------------------

def make_test_app():
    """
    Return a (TestClient, SessionFactory) pair backed by a fresh in-memory
    SQLite database.  StaticPool keeps a single connection so all sessions
    created from the factory share the same schema and data.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    app = FastAPI()
    app.include_router(interviews_router)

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
    employer = User(
        name="Test Employer", email="employer@test.com", password="pass", role="employer"
    )
    hr = User(name="Test HR", email="hr@test.com", password="pass", role="hr")
    db.add_all([employer, hr])
    db.commit()
    db.refresh(employer)
    db.refresh(hr)
    return employer, hr


SAMPLE_PAYLOAD = {
    "candidate_name": "Alice",
    "candidate_email": "alice@example.com",
    "mode": "video",
    "scheduled_at": "2025-09-01T10:00:00",
}

# ---------------------------------------------------------------------------
# Example-based tests
# ---------------------------------------------------------------------------

def test_create_interview_returns_201_with_scheduled_status():
    """POST /interviews with all required fields returns 201 and status='scheduled'."""
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        _, hr = seed_users(db)
        hr_id = hr.id
    finally:
        db.close()

    resp = client.post(
        "/interviews",
        json=SAMPLE_PAYLOAD,
        headers={"X-User-Id": str(hr_id)},
    )

    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["status"] == "scheduled"
    assert data["candidate_name"] == "Alice"
    assert data["candidate_email"] == "alice@example.com"
    assert data["mode"] == "video"
    assert data["created_by"] == hr_id


def test_create_interview_missing_required_field_returns_422():
    """POST /interviews missing a required field returns 422."""
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        _, hr = seed_users(db)
        hr_id = hr.id
    finally:
        db.close()

    # Missing 'candidate_email'
    payload = {
        "candidate_name": "Bob",
        "mode": "chat",
        "scheduled_at": "2025-09-01T10:00:00",
    }
    resp = client.post(
        "/interviews",
        json=payload,
        headers={"X-User-Id": str(hr_id)},
    )
    assert resp.status_code == 422, resp.text


def test_get_interviews_returns_all():
    """GET /interviews returns all stored interviews."""
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        _, hr = seed_users(db)
        hr_id = hr.id
    finally:
        db.close()

    # Create two interviews
    for name in ("Alice", "Bob"):
        resp = client.post(
            "/interviews",
            json={**SAMPLE_PAYLOAD, "candidate_name": name, "candidate_email": f"{name.lower()}@example.com"},
            headers={"X-User-Id": str(hr_id)},
        )
        assert resp.status_code == 201, resp.text

    resp = client.get("/interviews", headers={"X-User-Id": str(hr_id)})
    assert resp.status_code == 200, resp.text
    items = resp.json()
    assert len(items) == 2


def test_patch_interview_updates_status():
    """PATCH /interviews/{id} with a valid status updates the record."""
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        _, hr = seed_users(db)
        hr_id = hr.id
    finally:
        db.close()

    create_resp = client.post(
        "/interviews",
        json=SAMPLE_PAYLOAD,
        headers={"X-User-Id": str(hr_id)},
    )
    assert create_resp.status_code == 201, create_resp.text
    interview_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/interviews/{interview_id}",
        json={"status": "completed"},
        headers={"X-User-Id": str(hr_id)},
    )
    assert patch_resp.status_code == 200, patch_resp.text
    assert patch_resp.json()["status"] == "completed"


def test_patch_interview_invalid_status_returns_422():
    """PATCH /interviews/{id} with an invalid status returns 422."""
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        _, hr = seed_users(db)
        hr_id = hr.id
    finally:
        db.close()

    create_resp = client.post(
        "/interviews",
        json=SAMPLE_PAYLOAD,
        headers={"X-User-Id": str(hr_id)},
    )
    assert create_resp.status_code == 201, create_resp.text
    interview_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/interviews/{interview_id}",
        json={"status": "invalid_status"},
        headers={"X-User-Id": str(hr_id)},
    )
    assert patch_resp.status_code == 422, patch_resp.text


def test_patch_interview_not_found_returns_404():
    """PATCH /interviews/{id} when interview doesn't exist returns 404."""
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        _, hr = seed_users(db)
        hr_id = hr.id
    finally:
        db.close()

    patch_resp = client.patch(
        "/interviews/9999",
        json={"status": "completed"},
        headers={"X-User-Id": str(hr_id)},
    )
    assert patch_resp.status_code == 404, patch_resp.text
    assert patch_resp.json()["detail"] == "Not found"


# ---------------------------------------------------------------------------
# Property 4: Interview mode normalization round-trip
# Feature: salarite-vhr, Property 4: Interview mode normalization round-trip
# ---------------------------------------------------------------------------

# Generate case-variant strings of the three valid modes.
# e.g. "VOICE", "Video", "vIdEo", "chat", "CHAT", etc.
_BASE_MODES = ["voice", "video", "chat"]


def _case_variants(base: str):
    """
    Strategy: given a base mode string, randomly upper/lower-case each
    character independently to produce case variants.
    """
    char_strategies = [
        st.sampled_from([c.upper(), c.lower()]) for c in base
    ]
    return st.tuples(*char_strategies).map(lambda chars: "".join(chars))


mode_variant_strategy = st.one_of(*[_case_variants(m) for m in _BASE_MODES])


@given(mode_variant=mode_variant_strategy)
@settings(max_examples=100)
def test_interview_mode_normalization_round_trip(mode_variant: str):
    """
    # Feature: salarite-vhr, Property 4: Interview mode normalization round-trip

    For any case-variant of voice/video/chat (e.g., VOICE, Video, vIdEo),
    the POST /interviews endpoint SHALL store and return the lowercase
    canonical value.

    **Validates: Requirements 5.1, 5.3**
    """
    expected_mode = mode_variant.lower()

    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        _, hr = seed_users(db)
        hr_id = hr.id
    finally:
        db.close()

    payload = {
        "candidate_name": "Test Candidate",
        "candidate_email": "test@example.com",
        "mode": mode_variant,
        "scheduled_at": "2025-10-01T09:00:00",
    }

    resp = client.post(
        "/interviews",
        json=payload,
        headers={"X-User-Id": str(hr_id)},
    )

    assert resp.status_code == 201, (
        f"Expected 201 for mode variant {mode_variant!r}, got {resp.status_code}: {resp.text}"
    )
    data = resp.json()
    assert data["mode"] == expected_mode, (
        f"mode variant {mode_variant!r} should be stored as {expected_mode!r}, "
        f"got {data['mode']!r}"
    )
