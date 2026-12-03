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

```bash
cd frontend
npm run build

cd ../backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

Then open http://localhost:8000

## Running Tests

```bash
cd backend
pytest tests/ -v
```

## Deployment (Render / Railway)

1. Push to GitHub
2. Create a new Web Service, set:
   - **Build command**: `cd frontend && npm install && npm run build && cd ../backend && pip install -r requirements.txt`
   - **Start command**: `cd backend && uvicorn main:app --host 0.0.0.0 --port $PORT`
3. The app seeds demo users on startup automatically.

> **Note**: SQLite resets on Render/Railway redeploy (ephemeral filesystem). For production use, migrate to PostgreSQL.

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
