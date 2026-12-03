"""
Unit tests for GET /users/hr endpoint (Task 5.1).

Validates: Requirement 2.3
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from models import User
from routers.tasks import router as tasks_router


def make_test_app():
    """
    Create a fresh FastAPI test app wired to an in-memory SQLite database.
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


def test_get_users_hr_returns_only_hr_users():
    """
    Test that GET /users/hr returns all users with role == "hr" and excludes
    users with other roles.

    Validates: Requirement 2.3
    """
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        # Create multiple users with different roles
        employer1 = User(name="Employer One", email="emp1@test.com", password="pass", role="employer")
        employer2 = User(name="Employer Two", email="emp2@test.com", password="pass", role="employer")
        hr1 = User(name="HR One", email="hr1@test.com", password="pass", role="hr")
        hr2 = User(name="HR Two", email="hr2@test.com", password="pass", role="hr")
        hr3 = User(name="HR Three", email="hr3@test.com", password="pass", role="hr")
        
        db.add_all([employer1, employer2, hr1, hr2, hr3])
        db.commit()
    finally:
        db.close()

    # Call GET /users/hr
    resp = client.get("/users/hr")
    
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    users = resp.json()
    
    # Should return exactly 3 HR users
    assert len(users) == 3, f"Expected 3 HR users, got {len(users)}"
    
    # All returned users should have role "hr"
    for user in users:
        assert user["role"] == "hr", f"Expected role 'hr', got '{user['role']}'"
    
    # Verify HR user names are present
    hr_names = {user["name"] for user in users}
    assert hr_names == {"HR One", "HR Two", "HR Three"}, f"Unexpected HR user names: {hr_names}"


def test_get_users_hr_returns_empty_list_when_no_hr_users():
    """
    Test that GET /users/hr returns an empty list when there are no HR users.

    Validates: Requirement 2.3
    """
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        # Create only employers
        employer1 = User(name="Employer One", email="emp1@test.com", password="pass", role="employer")
        employer2 = User(name="Employer Two", email="emp2@test.com", password="pass", role="employer")
        
        db.add_all([employer1, employer2])
        db.commit()
    finally:
        db.close()

    # Call GET /users/hr
    resp = client.get("/users/hr")
    
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    users = resp.json()
    
    # Should return empty list
    assert len(users) == 0, f"Expected 0 HR users, got {len(users)}"


def test_get_users_hr_returns_correct_user_fields():
    """
    Test that GET /users/hr returns users with the expected fields (id, name, email, role).

    Validates: Requirement 2.3
    """
    client, SessionLocal = make_test_app()
    db = SessionLocal()
    try:
        # Create one HR user
        hr = User(name="HR User", email="hr@test.com", password="secret", role="hr")
        db.add(hr)
        db.commit()
        db.refresh(hr)
        hr_id = hr.id
    finally:
        db.close()

    # Call GET /users/hr
    resp = client.get("/users/hr")
    
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"
    users = resp.json()
    
    assert len(users) == 1, f"Expected 1 HR user, got {len(users)}"
    
    user = users[0]
    assert "id" in user, "Response should include 'id' field"
    assert "name" in user, "Response should include 'name' field"
    assert "email" in user, "Response should include 'email' field"
    assert "role" in user, "Response should include 'role' field"
    assert "password" not in user, "Response should NOT include 'password' field"
    
    # Verify field values
    assert user["id"] == hr_id, f"Expected id {hr_id}, got {user['id']}"
    assert user["name"] == "HR User", f"Expected name 'HR User', got '{user['name']}'"
    assert user["email"] == "hr@test.com", f"Expected email 'hr@test.com', got '{user['email']}'"
    assert user["role"] == "hr", f"Expected role 'hr', got '{user['role']}'"
