# APEX — Autonomous Predictive Executive

> *Your AI that thinks ahead, not just responds.*

APEX combines **real-time agent coordination** (NEXUS) with **predictive week simulation** (SimWeek) into a closed **predict → execute → learn** loop.

---

## Architecture

```
User ──► WebSocket ──► Orchestrator (Gemini 2.5 Flash)
                            │
              ┌─────────────┼──────────────┐
              ▼             ▼              ▼
         SchedAgent    TaskAgent      IntelAgent
         (Calendar)    (Tasks+Gmail)  (Search)
              │
    ┌─────────┴──────────┐
    ▼                    ▼
SimOrchestrator    ProactiveMonitor
(SimWeek — Sun)    (every 15 min)
    │
ConflictDetector ──► ResolutionAgent
    │
PatternAgent ◄── RetroAgent (Fri)
```

## Free Services Used

| Service | Purpose |
|---------|---------|
| Gemini 2.5 Flash | AI brain — all agents |
| Google Calendar API | Schedule data |
| Gmail API | Commitment extraction |
| Google Tasks API | Task sync |
| Firestore (Spark) | Database |
| Firebase Hosting | Frontend |
| Cloud Run | Backend deployment |
| Open-Meteo | Weather (no key needed) |
| Nominatim + OSRM | Travel time (no key needed) |

---

## Quick Start

### 1. Prerequisites

- Python 3.11+
- Node.js 18+
- [gcloud CLI](https://cloud.google.com/sdk/docs/install)
- Google Cloud project (free tier)
- [Gemini API key](https://aistudio.google.com) (free)

### 2. Backend Setup

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Copy and fill in environment variables
cp ../.env.example .env
# Edit .env with your keys

# Run locally
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Set backend URL
echo "REACT_APP_API_URL=http://localhost:8000" > .env.local

# Run locally
npm start
```

### 4. Run Tests

```bash
# Backend tests
cd backend
pytest --cov=app

# Frontend tests
cd frontend
npm test
```

### 5. Deploy to Cloud Run

```bash
# One command deployment
bash infra/deploy.sh YOUR_GCP_PROJECT_ID
```

Or using Cloud Build trigger:
```bash
gcloud builds submit --config infra/cloudbuild.yaml
```

---

## Environment Variables

Copy `.env.example` to `backend/.env` and fill in:

| Variable | Where to get it |
|----------|----------------|
| `GEMINI_API_KEY` | [aistudio.google.com](https://aistudio.google.com) — free |
| `GOOGLE_PROJECT_ID` | GCP Console |
| `GOOGLE_CLIENT_ID/SECRET` | GCP Console → APIs → Credentials |
| `FIREBASE_CREDENTIALS_PATH` | Firebase Console → Service Accounts |
| `SECRET_KEY` | `python -c "import secrets; print(secrets.token_hex(32))"` |

---

## Key Features

### SimWeek (Sunday 10 PM)
Automatically simulates your upcoming week — detects conflicts, calculates travel time, checks weather, proposes fixes.

### NEXUS (every 15 min)
Monitors your live calendar against the SimWeek blueprint. Triggers a mini re-simulation when your schedule changes.

### Commitment Tracker
Scans your Gmail for implicit promises ("I'll send that Friday") and auto-creates tasks.

### Retro Agent (Friday evening)
Compares what was planned vs what happened. Updates the pattern model so next week's simulation is smarter.

---

## Project Structure

```
APEX/
├── backend/
│   ├── app/
│   │   ├── agents/          # 11 Gemini-powered agents
│   │   ├── tools/           # Google API + free API wrappers
│   │   ├── services/        # Firestore, Auth
│   │   ├── models/          # Pydantic data models
│   │   ├── routers/         # FastAPI endpoints
│   │   └── main.py          # App entry point
│   ├── tests/               # pytest unit + integration tests
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/      # React UI components
│   │   ├── services/        # API + WebSocket clients
│   │   └── types/           # TypeScript types
│   ├── firebase.json        # Firebase Hosting config
│   └── package.json
├── infra/
│   ├── cloudbuild.yaml      # Cloud Build → Cloud Run
│   └── deploy.sh            # One-command deploy script
└── docker-compose.yml       # Local development
```
