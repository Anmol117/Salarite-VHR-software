# Implementation Plan: Salarite Virtual HR Dashboard

## Overview

Implement the full Salarite Virtual HR Dashboard as a single deployable service: a FastAPI backend (Python, SQLite via SQLAlchemy) that serves both the REST API and a compiled React/Vite frontend. Tasks are ordered so that core backend logic is built and tested before frontend screens are layered on top. The final step wires everything together for single-service deployment.

---

## Tasks

- [ ] 1. Set up backend project structure and database layer
  - Create `backend/` directory with `requirements.txt` listing `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `hypothesis`, `pytest`, `httpx`
  - Write `backend/database.py`: SQLite engine (`salarite.db`), `SessionLocal` factory, `Base` declarative base, `get_db()` FastAPI dependency
  - Write `backend/models.py`: `User`, `Task`, `Interview` SQLAlchemy ORM models with all columns and FK relationships as specified in the data model
  - _Requirements: 2.4, 4.2, 5.1_

- [ ] 2. Implement Pydantic schemas and input validation
  - [ ] 2.1 Write `backend/schemas.py` with `UserResponse`, `TaskCreate`, `TaskUpdate`, `TaskResponse`, `InterviewCreate`, `InterviewUpdate`, `InterviewResponse` Pydantic models
  - Include mode normalization: `InterviewCreate` validator converts `mode` to lowercase before enum check
  - Include `TaskUpdate` endpoint-level guard: reject if both `status` and `progress_note` are `None`
  - _Requirements: 4.2, 5.3_

  - [ ]* 2.2 Write unit tests for schema validation edge cases
    - Test `TaskUpdate` raises error when both fields are `None`
    - Test mode normalization accepts `VOICE`, `Video`, `chat` and always stores lowercase
    - Test `InterviewCreate` with invalid mode string returns 422
    - _Requirements: 4.2, 5.3_

- [ ] 3. Implement seed and startup logic
  - [ ] 3.1 Write `backend/seed.py` with `run_seed(db)` that upserts the two demo users (`employer@demo.com` / `employer123`, `hr@demo.com` / `hr123`) only if they don't already exist
  - _Requirements: 1.5, 8.5_

  - [ ]* 3.2 Write property test for seed idempotency
    - **Property derived from Requirement 1.5**: For any number of calls to `run_seed()`, the resulting user count SHALL remain exactly 2 (no duplicates)
    - _Requirements: 1.5_

- [ ] 4. Implement authentication endpoint
  - [ ] 4.1 Implement `POST /login` route in `backend/main.py` (or a dedicated router): query user by email, compare password, return `UserResponse` on match, return HTTP 401 on mismatch
  - _Requirements: 1.1, 1.2_

  - [ ]* 4.2 Write property test for login credential verification
    - **Property 5: Login credential verification**
    - **Validates: Requirements 1.1, 1.2**
    - Generate arbitrary (email, password) pairs that match and don't match seeded users; verify 200 with user record iff both email and password match, 401 otherwise
    - Use `hypothesis` with `@given(st.text(), st.text())`
    - Minimum 100 iterations
    - `# Feature: salarite-vhr, Property 5: Login credential verification`

- [ ] 5. Implement task CRUD endpoints
  - [ ] 5.1 Implement `GET /users/hr` route: return all users where `role == "hr"`
  - _Requirements: 2.3_

  - [ ] 5.2 Implement `POST /tasks` route: validate `TaskCreate`, persist task with `status="pending"`, `assigned_by` from request user, UTC timestamps; return `TaskResponse`
  - _Requirements: 2.1, 2.2, 2.4_

  - [ ]* 5.3 Write property test for task creation initial state
    - **Property 1: Task creation sets correct initial state**
    - **Validates: Requirements 2.1, 2.4**
    - Generate random `TaskCreate` payloads with valid assigned_to IDs; POST /tasks; verify `status == "pending"`, `created_at` is non-null, `updated_at == created_at`, `assigned_by` matches the requesting user ID
    - `# Feature: salarite-vhr, Property 1: Task creation sets correct initial state`

  - [ ] 5.4 Implement `GET /tasks` route with role-based filtering: if requester is `employer` return all tasks (with assigned HR name joined); if requester is `hr` return only tasks where `assigned_to == requester_id`
  - _Requirements: 3.1, 4.1_

  - [ ]* 5.5 Write property tests for task visibility
    - **Property 2: HR task isolation** — seed tasks for multiple HR users; GET /tasks as each HR user; verify every returned task has `assigned_to == that_hr_id`
    - **Property 6: Employer sees all tasks** — seed tasks across multiple HR users; GET /tasks as employer; verify total count matches all seeded tasks
    - **Validates: Requirements 4.1, 3.1**
    - `# Feature: salarite-vhr, Property 2: HR task isolation`
    - `# Feature: salarite-vhr, Property 6: Employer sees all tasks`

  - [ ] 5.6 Implement `PATCH /tasks/{id}` route: verify `assigned_to == requester_id` (403 if not); apply partial update (status and/or progress_note); update `updated_at`; return updated `TaskResponse`
  - _Requirements: 4.2, 4.3, 4.4_

  - [ ]* 5.7 Write property tests for task PATCH
    - **Property 3: Task PATCH partial update correctness**
    - **Validates: Requirements 4.2**
    - Generate existing tasks + random `TaskUpdate` payloads (status only, note only, both); PATCH; verify only provided fields changed, others unchanged
    - Also test: generate a request from a different HR user, verify 403
    - `# Feature: salarite-vhr, Property 3: Task PATCH partial update correctness`

- [ ] 6. Checkpoint — Ensure all backend task tests pass
  - Run `pytest backend/` and confirm all unit and property tests pass. Ask the user if any issues arise.

- [ ] 7. Implement interview endpoints
  - [ ] 7.1 Implement `POST /interviews` route: validate `InterviewCreate` (normalize mode to lowercase, validate enum, require all fields), persist with `status="scheduled"` and `created_by` from requester; return `InterviewResponse`
  - _Requirements: 5.1, 5.2, 5.3, 5.4_

  - [ ]* 7.2 Write property test for interview mode normalization
    - **Property 4: Interview mode normalization round-trip**
    - **Validates: Requirements 5.1, 5.3**
    - Generate all case-variant strings of `voice`, `video`, `chat` (e.g., `VOICE`, `Video`, `vIdEo`); POST /interviews with each; verify stored and returned `mode` is always the lowercase canonical value
    - `# Feature: salarite-vhr, Property 4: Interview mode normalization round-trip`

  - [ ] 7.3 Implement `GET /interviews` route: return all interview records for any authenticated user
  - _Requirements: 6.1_

  - [ ] 7.4 Implement `PATCH /interviews/{id}` route: validate `InterviewUpdate` status enum; update and return record
  - _Requirements: 5.5, 5.6_

- [ ] 8. Write end-to-end integration test for the full ATS workflow
  - [ ]* 8.1 Integration test: seed → Employer POST /tasks → HR PATCH status=in_progress + note → HR POST /interviews → HR PATCH status=completed → Employer GET /tasks returns task with completed status
  - Verify the complete ATS pipeline described in the project plan works end-to-end using `httpx.AsyncClient` against the FastAPI test client
  - _Requirements: 1.1, 2.1, 4.2, 5.1, 3.1_

- [ ] 9. Set up frontend project structure
  - Scaffold `frontend/` with Vite + React (`npm create vite@latest frontend -- --template react`)
  - Create `frontend/src/api.js`: base fetch/axios wrapper that reads `import.meta.env.VITE_API_BASE` (defaults to empty string for same-origin), attaches `X-User-Id` header from `localStorage` user object
  - Install `react-router-dom`
  - _Requirements: 7.1, 7.4_

- [ ] 10. Implement Login page and routing
  - [ ] 10.1 Write `frontend/src/pages/Login.jsx`: email + password form, calls `POST /login`, stores user object in `localStorage`, redirects to `/employer` or `/hr` based on `role`
  - _Requirements: 1.1, 1.2, 1.3, 1.4_

  - [ ] 10.2 Write `frontend/src/App.jsx`: React Router with routes `/` → Login, `/employer` → EmployerDashboard (guard: role must be `employer`), `/hr` → HRDashboard (guard: role must be `hr`); redirect unauthenticated users to `/`; redirect cross-role access to the user's correct dashboard
  - _Requirements: 7.1, 7.2, 7.3, 7.4_

- [ ] 11. Implement shared components
  - [ ] 11.1 Write `frontend/src/components/TaskList.jsx`: renders a table of tasks with columns for title, assignee name, status (colored badge: grey=pending, blue=in_progress, green=completed), progress note, updated_at
  - _Requirements: 3.3, 3.4, 3.5, 3.6_

  - [ ] 11.2 Write `frontend/src/components/TaskForm.jsx`: controlled form with title (required), description, and assignee dropdown populated from `GET /users/hr`; submits to `POST /tasks`
  - _Requirements: 2.1, 2.2, 2.3_

  - [ ] 11.3 Write `frontend/src/components/InterviewForm.jsx`: candidate name, candidate email, optional task_id select, mode dropdown (`voice`/`video`/`chat`), datetime picker; submits to `POST /interviews`
  - _Requirements: 5.1, 5.2, 5.3, 5.4_

  - [ ] 11.4 Write `frontend/src/components/StartCallModal.jsx`: modal overlay displaying "Voice/Video/Chat room coming soon" message; triggered by a "Start Call" button; closeable
  - _Requirements: 6.4_

- [ ] 12. Implement Employer Dashboard
  - Write `frontend/src/pages/EmployerDashboard.jsx`:
    - On mount: fetch `GET /tasks` and `GET /interviews`; set up `setInterval` at 4000 ms to re-fetch tasks and interviews, clearing on unmount
    - Render `TaskForm` for task creation (calls POST /tasks, then refreshes)
    - Render `TaskList` with all tasks
    - Render read-only interviews table (candidate name, email, mode, scheduled_at, status)
    - Display inline error messages on API failures
  - _Requirements: 2.1, 3.1, 3.2, 3.3, 6.1, 6.2_

- [ ] 13. Implement HR Dashboard
  - Write `frontend/src/pages/HRDashboard.jsx`:
    - On mount: fetch `GET /tasks` (filtered to current user by backend) and `GET /interviews`; set up polling at 4000 ms
    - Render task list with inline status dropdown and progress note text field per row; PATCH /tasks/{id} on change/submit
    - Render `InterviewForm` for scheduling new interviews
    - Render interview table with "Start Call" button on each row; button opens `StartCallModal`
    - Display inline error messages on API failures
  - _Requirements: 4.1, 4.2, 4.5, 5.1, 6.1, 6.3, 6.4_

- [ ] 14. Checkpoint — Verify frontend renders and interactions work
  - Ensure all React components render without errors, the login flow works with demo credentials, and the polling intervals update the task tables. Ask the user if any issues arise.

- [ ] 15. Wire backend and frontend for single-service deployment
  - [ ] 15.1 Add a `build` step comment in `README.md` and ensure `main.py` mounts `StaticFiles` from `../frontend/dist` at path `/`; add a catch-all `GET /{full_path:path}` route that returns `index.html` for all non-API paths
  - _Requirements: 8.1, 8.2_

  - [ ] 15.2 Register a FastAPI `startup` event handler in `main.py` that calls `run_seed(db)` and raises an exception (crashing startup) if seeding fails
  - _Requirements: 1.5, 8.3, 8.4, 8.5_

  - [ ] 15.3 Write `README.md` with: local dev instructions, build command (`cd frontend && npm run build`), start command (`uvicorn main:app --host 0.0.0.0 --port $PORT`), demo credentials, and Render/Railway deployment notes
  - _Requirements: 8.3, 8.4_

- [ ] 16. Final checkpoint — Ensure all tests pass
  - Run `pytest backend/` and confirm all unit, property, and integration tests pass. Ask the user if any issues arise.

---

## Notes

- Tasks marked with `*` are optional and can be skipped for a faster MVP, but are strongly recommended for correctness confidence
- Property tests use **Hypothesis** (`hypothesis` Python package); each runs a minimum of 100 iterations
- Each property test is tagged with a comment in the format: `# Feature: salarite-vhr, Property N: <property text>`
- All backend tests use `pytest` with `httpx.AsyncClient` against the FastAPI test client (no live server required)
- The frontend sends `X-User-Id` as a header on all API calls; the backend reads this for role checks and ownership enforcement
- Password storage is intentionally plain text for this demo — do not use in production

## Task Dependency Graph

```json
{
  "waves": [
    {"wave": 1, "tasks": ["1"]},
    {"wave": 2, "tasks": ["2", "3"]},
    {"wave": 3, "tasks": ["4", "5"]},
    {"wave": 4, "tasks": ["6", "7"]},
    {"wave": 5, "tasks": ["8", "9"]},
    {"wave": 6, "tasks": ["10", "11"]},
    {"wave": 7, "tasks": ["12", "13"]},
    {"wave": 8, "tasks": ["14"]},
    {"wave": 9, "tasks": ["15"]},
    {"wave": 10, "tasks": ["16"]}
  ]
}
```
