# Salarite Virtual HR Dashboard

A mini Virtual HR + ATS dashboard for employer task assignment, HR task tracking, and interview scheduling.

## Live Demo
*(Deploy to Render/Railway and add link here)*

## Demo Credentials

| Role        | Email               | Password     |
|-------------|---------------------|--------------|
| Employer    | employer@demo.com   | employer123  |
| Virtual HR  | hr@demo.com         | hr123        |

## Features

- Employer task assignment with real-time monitoring (auto-refresh every 4s)
- HR task updates with status change and progress notes
- Interview scheduling (Voice / Video / Chat) with "Start Call" placeholder modal
- Role-based dashboards with route guards
- Single-service deployment (FastAPI serves React frontend)

## Tech Stack

- **Backend**: Python 3.11+, FastAPI, SQLAlchemy, SQLite, Uvicorn
- **Frontend**: React 18, Vite, react-router-dom
- **Testing**: pytest, Hypothesis (property-based testing)

## Local Setup

### Prerequisites
- Python 3.11+
- Node.js 18+

### Backend

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload
```

Backend runs at http://localhost:8000

### Frontend (dev mode)

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:5173 (proxies API calls to :8000)

### Single-service (production build)

**Build command:**
```bash
cd frontend && npm run build
```

**Start command:**
```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

The start command uses the `$PORT` environment variable (defaults to 8000 locally if not set). Then open http://localhost:8000

## Running Tests

```bash
cd backend
pytest tests/ -v
```

## Deployment (Render / Railway)

### Quick Deploy Steps

1. Push your repository to GitHub
2. Create a new Web Service on Render or Railway
3. Configure the service with the following commands:

**Build command:**
```bash
cd frontend && npm run build
```
*Note: The platform will automatically install dependencies before building*

**Start command:**
```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

4. The app will automatically seed demo users on startup (if they don't already exist)

### Platform-Specific Notes

**Render:**
- Build command: `cd frontend && npm install && npm run build && cd ../backend && pip install -r requirements.txt`
- Start command: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
- Environment: Python 3.11+
- Instance type: Free tier works fine for demo/testing

**Railway:**
- Build command: `cd frontend && npm install && npm run build && cd ../backend && pip install -r requirements.txt`
- Start command: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
- Root directory: `.` (project root)
- Railway auto-detects Python and Node.js

### Important Deployment Considerations

> **SQLite Limitation**: Both Render and Railway use ephemeral filesystems — the SQLite database (`salarite.db`) will reset on every redeploy. For production use, migrate to PostgreSQL or another persistent database.

> **Demo Users**: The app automatically seeds demo credentials on startup:
> - Employer: `employer@demo.com` / `employer123`
> - Virtual HR: `hr@demo.com` / `hr123`

## ATS Workflow

```
Employer assigns task → HR sees task (Pending)
  → HR starts work (In Progress) + adds notes
  → HR schedules candidate interview (Voice/Video/Chat)
  → HR marks task Completed
  → Employer sees live update within 4 seconds
```

## Future Improvements

- WebSocket real-time broadcast
- JWT authentication + bcrypt password hashing
- Real WebRTC calling rooms
- PostgreSQL for persistent storage
- Email notifications
