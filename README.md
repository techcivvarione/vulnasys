# VULNASYS

AI-powered Vulnerability Assessment & Penetration Testing (VAPT) platform.

## Status

This repository is on **v2.0 Phase 1** (Foundation & Trust hardening). See
`docs/VULNASYS_Audit_Report.docx` for the full engineering/security audit
and `docs/VULNASYS_v2_Phase1_Plan.md` for what Phase 1 covers and why.

## Running locally with Docker Compose (recommended)

This brings up Postgres, the backend, and the frontend together, matching
what a real deployment looks like.

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Backend interactive docs: http://localhost:8000/docs

On first boot, the backend creates a bootstrap admin account with a random
one-time password. **Watch the backend container's logs** for it:

```bash
docker compose logs backend | grep -A5 "bootstrap admin"
```

You'll be required to set a real password on first login.

## Running locally without Docker

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Migrations run automatically on startup. To run them manually:

```bash
alembic upgrade head
```

### Frontend

```bash
cd frontend
npm install
npm start
```

### Tests

```bash
# Backend
cd backend && pytest -v

# Frontend
cd frontend && npm test
```

## Environment configuration

All backend configuration is environment-variable driven -- see
`backend/.env.example` for the full list. Nothing is hardcoded in source
(this was a Phase 1 fix; see the audit report for what it replaced).

## Project structure

```
backend/    FastAPI + SQLAlchemy + Alembic + Postgres/SQLite
frontend/   React (Create React App) + react-router-dom
docs/       Audit report and phase plans
```
