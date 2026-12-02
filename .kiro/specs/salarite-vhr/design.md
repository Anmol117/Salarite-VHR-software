# Design Document: Salarite Virtual HR Dashboard

## Overview

The Salarite Virtual HR Dashboard is a full-stack single-page application that lets Employers assign HR tasks to Virtual HR agents and monitor task execution in real time. Virtual HR agents update task status, add progress notes, and schedule candidate interviews. The entire application is delivered as a single deployable service: a FastAPI backend that serves both the REST API and the compiled React frontend via `StaticFiles`.

**Tech Stack**
- Backend: Python 3.11+, FastAPI, SQLite (via SQLAlchemy), Uvicorn
- Frontend: React 18, Vite, plain CSS (or Tailwind utility classes)
- Real-time: Polling (every 4 seconds on the Employer Dashboard)
- Deployment: Render / Railway (single service, `uvicorn main:app --host 0.0.0.0 --port $PORT`)

---

## Architecture

The application uses a **monolithic single-service architecture**. All concerns are co-located:

```
                        ┌─────────────────────────────────────────┐
                        │              Render / Railway            │
                        │                                         │
                        │  ┌───────────────────────────────────┐  │
                        │  │          FastAPI (Uvicorn)         │  │
                        │  │                                   │  │
                        │  │  ┌──────────┐  ┌──────────────┐  │  │
                        │  │  │  REST API│  │ StaticFiles  │  │  │
                        │  │  │ /tasks   │  │   (dist/)    │  │  │
                        │  │  │ /login   │  │  index.html  │  │  │
                        │  │  │/interviews│  │  fallback   │  │  │
                        │  │  └────┬─────┘  └──────────────┘  │  │
                        │  │       │                           │  │
                        │  │  ┌────▼──────────────────────┐   │  │
                        │  │  │   SQLAlchemy ORM + SQLite  │   │  │
                        │  │  │       salarite.db          │   │  │
                        │  │  └───────────────────────────┘   │  │
                        │  └───────────────────────────────────┘  │
                        └─────────────────────────────────────────┘

Browser (React SPA)
  └─ Poller (setInterval 4000ms) ──► GET /tasks
  └─ User Actions ──────────────► POST/PATCH /tasks, /interviews, /login
```

**Key architectural decisions:**

| Decision | Choice | Rationale |
|---|---|---|
| Single service | FastAPI serves React `dist/` | Eliminates CORS, simplifies deployment |
| Auth mechanism | Stateless per-request user ID header | Avoids JWT complexity for a demo |
| Real-time | Polling every 4 s | WebSockets overkill for demo scope |
| Database | SQLite + SQLAlchemy | Zero-setup, file-based, free tier compatible |
| Password storage | Plain text | Explicitly acceptable for demo per project plan |

> **Auth note**: Because this is a demo, the frontend stores the logged-in user object in `localStorage` and sends the `user_id` as a query parameter or request header on every API call. The backend uses this to enforce ownership checks (e.g., HR can only update their own tasks).

---

## Components and Interfaces

### Backend Components

#### `database.py`
- Creates the SQLite engine (`salarite.db`)
- Exposes `SessionLocal` (session factory) and `Base` (declarative base)
- Provides `get_db()` dependency for FastAPI route injection

#### `models.py`
- Defines three SQLAlchemy ORM models: `User`, `Task`, `Interview`
- Relationships: `Task.assigned_by` → `User`, `Task.assigned_to` → `User`, `Interview.task_id` → `Task`, `Interview.created_by` → `User`

#### `schemas.py`
- Pydantic models for request validation and response serialization
- Separate `Create` / `Update` / `Response` schemas per entity

#### `seed.py`
- `run_seed(db)` function: inserts demo Employer and HR users if they do not exist
- Called from the FastAPI `startup` event handler in `main.py`

#### `main.py`
- FastAPI application entry point
- Mounts `StaticFiles` at `/` for the React `dist/` folder
- Registers a catch-all route to serve `index.html` for non-API paths
- Registers all API routers

### API Route Summary

| Method | Path | Actor | Description |
|---|---|---|---|
| POST | `/login` | Any | Authenticate user, return user record |
| GET | `/users/hr` | Employer | List HR users for assignment dropdown |
| GET | `/tasks` | Employer / HR | List tasks (all for Employer, own for HR) |
| POST | `/tasks` | Employer | Create and assign a task |
| PATCH | `/tasks/{id}` | HR | Update task status and/or progress note |
| GET | `/interviews` | Any | List all interviews |
| POST | `/interviews` | HR | Schedule a new interview |
| PATCH | `/interviews/{id}` | HR | Update interview status |

### Frontend Components

```
src/
├── api.js                    # Axios/fetch wrapper — base URL, common headers
├── App.jsx                   # Router: /, /employer, /hr — guards by role
├── pages/
│   ├── Login.jsx             # Email + password form, calls POST /login
│   ├── EmployerDashboard.jsx # Task creation + live table + read-only interviews
│   └── HRDashboard.jsx       # My tasks + status/note update + interview scheduling
└── components/
    ├── TaskForm.jsx          # Controlled form: title, description, assignee dropdown
    ├── TaskList.jsx          # Table with colored status badges
    ├── InterviewForm.jsx     # Candidate name/email, mode select, datetime picker
    └── StartCallModal.jsx    # "Coming Soon" modal triggered by Start Call button
```

---

## Data Models

### `users` table

| Column | Type | Constraints |
|---|---|---|
| id | INTEGER | PRIMARY KEY, autoincrement |
| name | VARCHAR | NOT NULL |
| email | VARCHAR | NOT NULL, UNIQUE |
| password | VARCHAR | NOT NULL |
| role | VARCHAR | NOT NULL — `employer` or `hr` |

### `tasks` table

| Column | Type | Constraints |
|---|---|---|
| id | INTEGER | PRIMARY KEY, autoincrement |
| title | VARCHAR | NOT NULL |
| description | TEXT | nullable |
| assigned_by | INTEGER | FK → users.id, NOT NULL |
| assigned_to | INTEGER | FK → users.id, NOT NULL |
| status | VARCHAR | NOT NULL — `pending`, `in_progress`, `completed`; default `pending` |
| progress_note | TEXT | nullable |
| created_at | DATETIME | NOT NULL, default UTC now |
| updated_at | DATETIME | NOT NULL, default UTC now, updated on write |

### `interviews` table

| Column | Type | Constraints |
|---|---|---|
| id | INTEGER | PRIMARY KEY, autoincrement |
| task_id | INTEGER | FK → tasks.id, nullable |
| candidate_name | VARCHAR | NOT NULL |
| candidate_email | VARCHAR | NOT NULL |
| mode | VARCHAR | NOT NULL — `voice`, `video`, `chat` |
| scheduled_at | DATETIME | NOT NULL |
| status | VARCHAR | NOT NULL — `scheduled`, `completed`, `cancelled`; default `scheduled` |
| created_by | INTEGER | FK → users.id, NOT NULL |

### Pydantic Schemas

```python
# Task schemas
class TaskCreate(BaseModel):
    title: str
    description: Optional[str]
    assigned_to: int

class TaskUpdate(BaseModel):
    status: Optional[Literal["pending", "in_progress", "completed"]]
    progress_note: Optional[str]

    @validator("*", pre=True)
    def at_least_one_field(cls, v, values):
        # Enforced at endpoint level: reject if both fields are None

class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    assigned_by: int
    assigned_to: int
    status: str
    progress_note: Optional[str]
    created_at: datetime
    updated_at: datetime
    assigned_to_name: Optional[str]  # joined from users

# Interview schemas
class InterviewCreate(BaseModel):
    task_id: Optional[int]
    candidate_name: str
    candidate_email: str
    mode: str  # normalized to lowercase before validation
    scheduled_at: datetime

class InterviewUpdate(BaseModel):
    status: Literal["scheduled", "completed", "cancelled"]

class InterviewResponse(BaseModel):
    id: int
    task_id: Optional[int]
    candidate_name: str
    candidate_email: str
    mode: str
    scheduled_at: datetime
    status: str
    created_by: int
```

---

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system — essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Task creation sets correct initial state

*For any* valid task creation payload (title, description, assigned_to), the created task returned by `POST /tasks` SHALL have `status = "pending"`, a non-null `created_at`, a `updated_at` equal to `created_at`, and an `assigned_by` equal to the requesting Employer's user ID.

**Validates: Requirements 2.1, 2.4**

---

### Property 2: HR task isolation

*For any* HR user, `GET /tasks` SHALL return only tasks where `assigned_to` equals that HR user's ID — never tasks assigned to a different HR user.

**Validates: Requirements 4.1**

---

### Property 3: Task PATCH partial update correctness

*For any* existing task and any valid `TaskUpdate` payload containing at least one field (status and/or progress_note), the patched task SHALL reflect exactly the provided fields; fields not included in the payload SHALL remain unchanged from their prior values.

**Validates: Requirements 4.2**

---

### Property 4: Interview mode normalization round-trip

*For any* interview creation request where `mode` is a case-variant of `voice`, `video`, or `chat` (e.g., `VOICE`, `Video`), the stored and returned `mode` SHALL be the lowercase-normalized value.

**Validates: Requirements 5.1, 5.3**

---

### Property 5: Login credential verification

*For any* (email, password) pair, `POST /login` SHALL return a 200 response with the user record if and only if both the email exists in the database and the password matches; all other combinations SHALL return 401.

**Validates: Requirements 1.1, 1.2**

---

### Property 6: Employer sees all tasks

*For any* set of tasks in the database assigned to any HR users, `GET /tasks` called by an Employer SHALL return all tasks, with no task omitted regardless of assignee.

**Validates: Requirements 3.1**

---

## Error Handling

| Scenario | HTTP Status | Response Body |
|---|---|---|
| Login — email not found | 401 | `{"detail": "Invalid credentials"}` |
| Login — wrong password | 401 | `{"detail": "Invalid credentials"}` |
| Task create — missing required field | 422 | FastAPI validation error detail |
| Task PATCH — invalid status enum | 422 | FastAPI validation error detail |
| Task PATCH — not assigned to HR | 403 | `{"detail": "Forbidden"}` |
| Task PATCH — both fields None | 422 | `{"detail": "At least one of status or progress_note must be provided"}` |
| Interview create — missing required field | 422 | FastAPI validation error detail |
| Interview create — invalid mode | 422 | `{"detail": "mode must be one of: voice, video, chat"}` |
| Interview PATCH — invalid status enum | 422 | FastAPI validation error detail |
| Any resource not found | 404 | `{"detail": "Not found"}` |
| Seed failure at startup | App crash | Logged to stderr, process exits non-zero |

**Frontend error handling:**
- API errors display an inline error message near the triggering form or action
- Polling errors (network down) are silently swallowed to avoid UI disruption; the last-fetched data remains visible
- 401 responses from any API call redirect the user to the Login screen and clear `localStorage`

---

## Testing Strategy

### PBT Applicability Assessment

This feature has clear pure-function logic (credential matching, task filtering, enum normalization, partial update merging) that varies meaningfully with input and is cost-effective to test at scale. Property-based testing IS applicable for the backend business logic layer.

The UI rendering and the deployment/static-file-serving requirements are **not** suitable for PBT — these will be covered by example-based integration tests.

### Unit Tests (pytest)

Focus areas:
- `seed.py`: idempotency — running seed twice produces exactly 2 users, not 4
- Schema validators: `TaskUpdate` rejection when both fields are None
- Mode normalization: `normalize_mode()` returns lowercase for all case variants
- Status enum validation for tasks and interviews

### Property-Based Tests (Hypothesis)

Library: **[Hypothesis](https://hypothesis.readthedocs.io/)** (Python)

Each property test runs a minimum of **100 iterations**.

| Property | Test description |
|---|---|
| Property 1 | Generate random valid TaskCreate payloads → verify POST response invariants |
| Property 2 | Generate multiple HR users + tasks → verify GET /tasks isolation per user |
| Property 3 | Generate task + random partial update → verify unchanged fields persist |
| Property 4 | Generate mode strings with random casing → verify normalized storage |
| Property 5 | Generate credential pairs (matching and non-matching) → verify 200/401 |
| Property 6 | Generate tasks across multiple assignees → verify Employer sees all |

Tag format for each test:
```
# Feature: salarite-vhr, Property N: <property text>
```

### Integration Tests

- Full ATS workflow: create task → HR updates to in_progress → HR schedules interview → HR marks completed → Employer GET /tasks returns completed status
- Static file serving: React `index.html` is returned for a non-API path
- Startup seed: demo users present after `run_seed()`
