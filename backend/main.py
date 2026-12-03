"""
Salarite Virtual HR Dashboard — FastAPI application entry point.

Task 4: Authentication endpoint and app setup.
Task 7: Interview routes included.
Task 15: StaticFiles mounting, catch-all SPA route, seed startup event.
"""

import logging
import os
import sys
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import Base, engine, get_db, SessionLocal
from models import User
from routers.interviews import router as interviews_router
from routers.tasks import router as tasks_router
from schemas import UserResponse
from seed import run_seed

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
DIST_DIR = os.path.join(BACKEND_DIR, "..", "frontend", "dist")
DIST_DIR = os.path.normpath(DIST_DIR)
INDEX_HTML = os.path.join(DIST_DIR, "index.html")

# ---------------------------------------------------------------------------
# Lifespan — runs on startup and shutdown
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan handler.

    On startup:
      1. Creates all DB tables (no-op if they already exist).
      2. Seeds demo users by calling run_seed(). If seeding fails, logs the
         error to stderr and re-raises, crashing the process (Requirement 8.5).
    """
    # Ensure tables exist before seeding
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        run_seed(db)
    except Exception as exc:
        print(f"[FATAL] Database seed failed: {exc}", file=sys.stderr)
        logger.exception("Database seed failed — aborting startup")
        raise
    finally:
        db.close()

    yield  # Application runs here

    # Shutdown logic (none needed for this demo)


# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(title="Salarite Virtual HR Dashboard", lifespan=lifespan)

# Include API routers BEFORE the catch-all route and StaticFiles mount
app.include_router(tasks_router)
app.include_router(interviews_router)


# ---------------------------------------------------------------------------
# Login endpoint
# ---------------------------------------------------------------------------

class LoginBody(BaseModel):
    email: str
    password: str


@app.post("/login", response_model=UserResponse)
def login(body: LoginBody, db: Session = Depends(get_db)) -> UserResponse:
    """
    Authenticate a user by email and password.

    - Returns the user record (200) if credentials match.
    - Returns 401 if the email is not found or the password does not match.

    Validates: Requirements 1.1, 1.2
    """
    user = db.query(User).filter(User.email == body.email).first()
    if user is None or user.password != body.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return user


# ---------------------------------------------------------------------------
# Static file serving for React frontend
# Mount StaticFiles at "/" for ../frontend/dist — serves index.html and assets
# Requirement 8.1, 8.2
# ---------------------------------------------------------------------------

@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    """
    Catch-all route for SPA fallback.
    
    Serves the React SPA index.html for all non-API, non-static paths.
    This route is registered after all API routes so it never intercepts
    /login, /tasks, /interviews, or /users/hr.
    If the frontend dist/ has not been built yet, return 404.
    """
    if not os.path.isfile(INDEX_HTML):
        raise HTTPException(status_code=404, detail="Frontend not built. Run: cd frontend && npm run build")
    return FileResponse(INDEX_HTML)


# Mount StaticFiles at "/" to serve the entire dist directory
# This is registered AFTER the catch-all route so API routes take precedence
if os.path.isdir(DIST_DIR):
    app.mount("/", StaticFiles(directory=DIST_DIR, html=True), name="static")
