# Rahat Öyrən

A teacher-led education support platform focused on assessment,
learning progress and actionable feedback.

## Initial technical foundation

- Backend: FastAPI (`backend/app/main.py`) with environment-based configuration (`APP_ENV`, `LOG_LEVEL`, `CORS_ORIGINS`) in `backend/app/config.py`
- Frontend: React + Vite (`frontend/`) with an initial `/api/v1/health` status check
  - Local dev uses the Vite `/api` proxy (`frontend/vite.config.js`, overridable via `VITE_API_PROXY_TARGET`, defaulting to `http://127.0.0.1:8000`)
  - Direct/cross-origin requests can be configured via `VITE_API_BASE_URL` (requires matching `CORS_ORIGINS` on the backend)
- Tests: `pytest` (`backend/tests`)
- CI: GitHub Actions (`.github/workflows/ci.yml`)
- Database integration: planned for a later stage

## Local development

- **Backend:**
  ```bash
  pip install -r backend/requirements.txt
  uvicorn app.main:app --app-dir backend --reload --port 8000
  ```
- **Frontend:**
  ```bash
  cd frontend
  npm ci
  npm run dev
  ```
- **Checks:**
  ```bash
  python -m pytest -q
  cd frontend && npm run build
  ```

## Privacy principles

- Collect only data necessary for approved product functions.
- Avoid unnecessary personal identifiers.
- Keep teachers in control of learning workflows.
- Do not expose public teacher rankings or comparisons.

This repository currently contains the initial backend and frontend foundation.
It does not yet represent the complete MVP.
