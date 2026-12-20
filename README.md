# StudyFlow

**AI-powered educational video learning platform** — Part 01 Project Foundation.

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Backend | Python 3.15+, FastAPI, Uvicorn |
| Database | PostgreSQL (`psycopg` v3 driver) |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Testing | pytest, httpx |

## Project Structure

```text
Study Flow/
├── frontend/
│   ├── index.html
│   ├── assets/
│   │   ├── css/styles.css
│   │   ├── js/app.js
│   │   └── images/
│   └── pages/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── router.py
│   │   │   └── routes/health.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── logging.py
│   │   ├── database/
│   │   │   ├── base.py
│   │   │   └── session.py
│   │   ├── models/
│   │   ├── schemas/health.py
│   │   ├── services/
│   │   └── repositories/
│   ├── alembic/
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   ├── tests/
│   │   └── test_health.py
│   ├── alembic.ini
│   ├── main.py
│   └── requirements.txt
├── docs/
│   └── ARCHITECTURE.md
├── .env.example
├── .gitignore
└── README.md
```

## Prerequisites

- **Python** 3.11+ (verified with Python 3.15.3)
- **PostgreSQL** 14+ (optional for initial API startup; required for `/api/v1/health/db` and migrations)

## Setup Instructions

### 1. Configure Environment Variables

Copy `.env.example` to `.env` at the project root and update your local PostgreSQL credentials:

```powershell
Copy-Item .env.example .env
```

> Never commit `.env` or real credentials to version control.

### 2. Activate Virtual Environment & Install Dependencies

The virtual environment is located at `backend\.venv`. To activate it and install dependencies in PowerShell:

```powershell
cd "d:\Study Flow\backend"
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If you need to recreate the virtual environment from scratch:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Start the Backend API

From `d:\Study Flow\backend`:

```powershell
.\.venv\Scripts\uvicorn.exe main:app --reload --host 127.0.0.1 --port 8000
```

Available endpoints:

- **API Root:** `http://127.0.0.1:8000/`
- **Health Check (Liveness):** `http://127.0.0.1:8000/api/v1/health`
- **Health Check (PostgreSQL):** `http://127.0.0.1:8000/api/v1/health/db`
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

### 4. Serve the Frontend Locally

From `d:\Study Flow\frontend`:

```powershell
..\backend\.venv\Scripts\python.exe -m http.server 5500
```

Open `http://127.0.0.1:5500` in your browser. Port `5500` is pre-configured in `CORS_ORIGINS`.

### 5. Run Backend Tests

From `d:\Study Flow\backend`:

```powershell
.\.venv\Scripts\pytest.exe -v
```

### 6. Database Migrations (Alembic)

Once PostgreSQL is installed and running, with your `.env` configured:

```powershell
cd "d:\Study Flow\backend"
.\.venv\Scripts\alembic.exe revision --autogenerate -m "initial schema"
.\.venv\Scripts\alembic.exe upgrade head
```

## Notes

- If PostgreSQL is not running yet, the backend still starts cleanly, logs a warning, and returns HTTP `503` on `/api/v1/health/db` while `/api/v1/health` returns HTTP `200`.
- See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for architectural conventions.
# StudyFlow 📚

**Learn Smarter. Not Longer.**

StudyFlow is an AI-powered educational platform designed to transform lengthy YouTube tutorials into structured learning experiences.

### Current Development Status

🚧 Early Development — Building the Foundation

### Planned Features

- YouTube video integration
- AI-powered chapter generation
- Interactive video player
- Automatic study notes
- Chapter-wise MCQ assessments
- Personal learning dashboard
- Study streaks and analytics
- Persistent learning progress

### Technology Stack

- HTML5, CSS3, JavaScript
- Python and FastAPI
- PostgreSQL
- SQLAlchemy
- AI API integration

### Design Identity

Editorial Academic Dashboard

- Warm Cream
- Forest Green
- Electric Lime

### Development Roadmap

- [x] Part 01 — Project Foundation
- [x] Part 02 — Design System
- [x] Part 03 — Landing Page
- [x] Part 04 — Authentication
- [x] Part 05 — Database Architecture
- [ ] Part 05.5 — Responsive Design and Motion
- [ ] Part 06 — YouTube Integration
- [ ] Part 07 — Transcript Processing
- [ ] Part 08 — AI Chapter Generation
- [ ] Part 09 — Smart Video Player
- [ ] Part 10 — AI Notes
- [ ] Part 11 — MCQ System
- [ ] Part 12 — Learning Dashboard
- [ ] Part 13 — Analytics
- [ ] Part 14 — Progress Synchronisation
- [ ] Part 15 — Advanced Features
- [ ] Part 16 — Testing and Deployment

### Project Vision

Transform long educational videos into organised, interactive and measurable learning journeys.
