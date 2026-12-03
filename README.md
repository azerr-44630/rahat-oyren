# Rahat Öyrən

A teacher-led, organization-scoped education support platform focused on assessment, learning progress, and actionable feedback.

## Architecture & Current Capabilities

- **Backend (`backend/`):** FastAPI (`backend/app/main.py`) with PostgreSQL (`psycopg`), SQLAlchemy 2.0 (`backend/app/models.py`), and Alembic migrations (`backend/alembic/`).
- **Authentication & Security:** Argon2id password hashing (with automatic legacy PBKDF2 rehash on login), HMAC-SHA256 bearer tokens, restricted public registration (`student` role only), and environment-based configuration (`APP_ENV`, `LOG_LEVEL`, `CORS_ORIGINS`, `DATABASE_URL`, `JWT_SECRET_KEY`).
- **Organizations & RBAC:**
  - `Organization` (`school` and `education_center`) and `OrganizationMembership` supporting multiple active roles per user, preserved membership history (`is_active`, `ended_at`), and PostgreSQL trigger enforcement for school director/deputy exclusivity.
  - Organization-scoped `Classroom` (`organization_id`, `created_by`, optional `teacher_id`, and `ClassMember` roles), `Assignment`, and `Submission`.
  - Immutable `AuditLog` (`GET /api/v1/audit-logs`, `GET /api/v1/organizations/{organization_id}/audit-logs` restricted to `admin` and active organization `director`).
  - `MeetingRoom` (created by organization `director` with teacher/deputy invitations) and `OrganizationDocument` (documents, summatives, and notices managed by `director` and `deputy` with audience filtering).
- **Frontend (`frontend/`):** React + Vite foundation with an initial `/api/v1/health` status check.
  - Local dev uses the Vite `/api` proxy (`frontend/vite.config.js`, overridable via `VITE_API_PROXY_TARGET`, defaulting to `http://127.0.0.1:8000`).
  - Direct/cross-origin requests can be configured via `VITE_API_BASE_URL` (requires matching `CORS_ORIGINS` on the backend).
- **CI & Deployment:** GitHub Actions (`.github/workflows/ci.yml`) running backend tests against PostgreSQL 16 across Python 3.11–3.13 and Node 22 frontend builds, plus `render.yaml` for API deployment.

## Local Development

- **Backend:**
  ```bash
  pip install -r backend/requirements.txt
  cd backend && alembic upgrade head && cd ..
  uvicorn app.main:app --app-dir backend --reload --port 8000
