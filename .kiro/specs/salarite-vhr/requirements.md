# Requirements Document

## Introduction

The Salarite Virtual HR Dashboard is a web-based platform that enables employers to assign HR tasks to Virtual HR agents and monitor task execution in real time. Virtual HR agents update task progress and schedule candidate interviews through built-in calling modes (Voice, Video, Chat). The system serves as a mini ATS (Applicant Tracking System) with live task tracking, role-based dashboards, and interview scheduling. The full application is deployed as a single service (FastAPI + React) on Render/Railway.

## Glossary

- **Employer**: A platform user with the `employer` role who creates and assigns tasks, and monitors HR activity.
- **Virtual HR (HR)**: A platform user with the `hr` role who receives assigned tasks, updates their progress, and schedules interviews.
- **Task**: A unit of work assigned by an Employer to a Virtual HR agent, with a title, description, status, and optional progress note.
- **Interview**: A candidate interaction scheduled by a Virtual HR agent, associated with an optional task, and conducted in one of three modes.
- **System**: The Salarite Virtual HR Dashboard backend (FastAPI) and frontend (React/Vite) application.
- **Dashboard**: The role-specific UI screen rendered after login.
- **Status**: The lifecycle stage of a task: `pending`, `in_progress`, or `completed`.
- **Mode**: The interview format: `voice`, `video`, or `chat`.
- **Poller**: The frontend timer that fetches updated data from the API at a fixed interval.
- **Seed**: The startup process that inserts demo users into the database if they do not already exist.

---

## Requirements

### Requirement 1: User Authentication

**User Story:** As a user (Employer or Virtual HR), I want to log in with my email and password, so that I can access my role-specific dashboard.

#### Acceptance Criteria

1. WHEN a user submits a valid email and password via `POST /login`, THE System SHALL return the user record including the user's `id`, `name`, `email`, and `role`.
2. WHEN a user submits an email that does not exist or a password that does not match, THE System SHALL return an HTTP 401 response with a descriptive error message.
3. WHEN login succeeds and the role is `employer`, THE System SHALL redirect the user to the Employer Dashboard.
4. WHEN login succeeds and the role is `hr`, THE System SHALL redirect the user to the HR Dashboard.
5. THE System SHALL seed the database on startup with the demo Employer (`employer@demo.com` / `employer123`) and demo HR user (`hr@demo.com` / `hr123`) if those records do not already exist.

---

### Requirement 2: Task Creation and Assignment (Employer)

**User Story:** As an Employer, I want to create tasks and assign them to a Virtual HR agent, so that work is clearly delegated and trackable.

#### Acceptance Criteria

1. WHEN an Employer submits a task creation request via `POST /tasks` with a title, description, and a valid `assigned_to` user ID, THE System SHALL persist the task with status `pending` and return the created task record.
2. WHEN an Employer submits a task creation request with a missing title or missing `assigned_to` field, THE System SHALL return an HTTP 422 response with a descriptive validation error.
3. THE System SHALL expose `GET /users/hr` which returns a list of all users with the `hr` role, so the Employer's task creation form can populate the assignee dropdown.
4. WHEN a task is successfully created, THE System SHALL record the `assigned_by` field as the authenticated Employer's user ID and set `created_at` and `updated_at` to the current UTC timestamp.

---

### Requirement 3: Task Visibility and Live Monitoring (Employer)

**User Story:** As an Employer, I want to see all tasks and their current statuses on a live-refreshing dashboard, so that I can monitor Virtual HR activity in real time.

#### Acceptance Criteria

1. WHEN an Employer requests `GET /tasks`, THE System SHALL return all tasks in the database regardless of assignee.
2. THE Employer Dashboard SHALL poll `GET /tasks` every 4 seconds and re-render the task table with the latest data.
3. WHEN the task table is rendered, THE System SHALL display each task's title, assigned HR agent name, status, progress note, and last-updated timestamp.
4. WHEN a task's status is `pending`, THE System SHALL render the status badge with a distinct visual style (e.g., grey or yellow).
5. WHEN a task's status is `in_progress`, THE System SHALL render the status badge with a distinct visual style (e.g., blue).
6. WHEN a task's status is `completed`, THE System SHALL render the status badge with a distinct visual style (e.g., green).

---

### Requirement 4: Task Updates by Virtual HR

**User Story:** As a Virtual HR agent, I want to update the status and add progress notes to my assigned tasks, so that the Employer can track my work in real time.

#### Acceptance Criteria

1. WHEN an HR user requests `GET /tasks`, THE System SHALL return only the tasks assigned to that HR user.
2. WHEN an HR user submits a `PATCH /tasks/{id}` request with at least one of an optional status value or an optional progress note, THE System SHALL update only the provided fields in the task record and set `updated_at` to the current UTC timestamp.
3. WHEN an HR user submits a `PATCH /tasks/{id}` request with a status value not in `{pending, in_progress, completed}`, THE System SHALL return an HTTP 422 response with a descriptive validation error.
4. WHEN an HR user attempts to update a task not assigned to them, THE System SHALL return an HTTP 403 response.
5. THE HR Dashboard SHALL display only the tasks assigned to the authenticated HR user, each with a status dropdown and a progress note text field.

---

### Requirement 5: Interview Scheduling (Virtual HR)

**User Story:** As a Virtual HR agent, I want to schedule interviews with candidates and choose the interview mode, so that I can coordinate candidate interactions within the platform.

#### Acceptance Criteria

1. WHEN an HR user submits a `POST /interviews` request with a candidate name, candidate email, mode, and scheduled datetime, THE System SHALL persist the interview record and return it with a `scheduled` status.
2. WHEN an HR user submits a `POST /interviews` request with a missing candidate name, candidate email, mode, or scheduled datetime, THE System SHALL return an HTTP 422 response with a descriptive validation error.
3. WHEN an HR user submits a `POST /interviews` request with a `mode` value, THE System SHALL normalize the value to lowercase and validate it is in `{voice, video, chat}`; if invalid, THE System SHALL return an HTTP 422 response with a descriptive validation error.
4. WHERE an interview is linked to a task, THE System SHALL accept an optional `task_id` field on `POST /interviews` and store the association.
5. WHEN an HR user submits a `PATCH /interviews/{id}` request with a valid status value, THE System SHALL update the interview record status.
6. WHEN an HR user submits a `PATCH /interviews/{id}` request with a status value not in `{scheduled, completed, cancelled}`, THE System SHALL return an HTTP 422 response.

---

### Requirement 6: Interview Visibility

**User Story:** As an Employer or Virtual HR agent, I want to view scheduled interviews, so that I can be aware of upcoming candidate interactions.

#### Acceptance Criteria

1. WHEN any authenticated user requests `GET /interviews`, THE System SHALL return all interview records including candidate name, candidate email, mode, scheduled datetime, and status.
2. THE Employer Dashboard SHALL display the interview list in a read-only table.
3. THE HR Dashboard SHALL display the interview list with a "Start Call" button on each row.
4. WHEN an HR user clicks the "Start Call" button, THE System SHALL display a modal with the message indicating that Voice/Video/Chat room functionality is coming soon.

---

### Requirement 7: Role-Based Access and Navigation

**User Story:** As a user, I want the system to enforce role-based access, so that Employers and HR agents only see and perform actions appropriate to their role.

#### Acceptance Criteria

1. WHEN a user is not authenticated, THE System SHALL redirect the user to the Login screen if they attempt to access any dashboard route.
2. WHEN an authenticated Employer navigates to the HR Dashboard URL, THE System SHALL redirect the Employer to the Employer Dashboard.
3. WHEN an authenticated HR user navigates to the Employer Dashboard URL, THE System SHALL redirect the HR user to the HR Dashboard.
4. THE System SHALL store the authenticated user's session (id, name, role) in browser-local state following a successful login.

---

### Requirement 8: Deployment and Static File Serving

**User Story:** As a developer, I want the application to be deployable as a single service, so that there are no cross-origin issues and the deployment is simple.

#### Acceptance Criteria

1. THE System SHALL serve the React build output (`dist/`) as static files from the FastAPI application using `StaticFiles`.
2. THE System SHALL serve the React `index.html` as the fallback for all non-API routes, so that client-side routing functions correctly.
3. THE System SHALL start with the command `uvicorn main:app --host 0.0.0.0 --port $PORT`.
4. THE System SHALL accept the `PORT` environment variable and bind to it at startup.
5. WHEN the application starts and the database seed process fails, THE System SHALL halt startup and report the error rather than continuing to serve requests.
