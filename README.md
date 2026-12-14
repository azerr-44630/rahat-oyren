# Rahat Öyrən

Teacher-led, organization-scoped education support platform focused on assessment, learning progress, and actionable feedback.

## Architecture & Current Capabilities

- **Backend:** FastAPI, PostgreSQL (psycopg), SQLAlchemy 2.0, Alembic.
- **Authentication & Security:** Argon2id password hashing, HMAC-SHA256 bearer tokens, restricted public registration (student role only), organization-scoped RBAC and audit logs.
- **Organizations & Teaching Workflow:** Schools and education centers, classes, memberships, school-managed teacher invitations, assignments, submissions, teacher grading, audited class-scoped CSV gradebook export, meetings, and organization documents.
- **Rahat AI v0.2 foundation:** Student-scoped learning memory, observable learning signals, rule-based daily teaching plans, explainable pedagogical decision map, learner-declared interests and humor preference, internal AI quality score, daily request quota, OpenAI Responses API adapter, and text moderation of input/output.
- **Frontend:** React + Vite, including student-facing Rahat AI workspace and learner-controlled memory/preferences.
- **CI:** GitHub Actions runs backend tests against PostgreSQL 16 on Python 3.11–3.13 and frontend builds on Node 22.

## Rahat AI status and limits

Rahat AI is not yet approved for a real child pilot. Before activation with real learners, the project requires legal review of child data processing and parental consent, provider data-transfer review, retention/deletion controls, curriculum-grounded answer validation, teacher review workflow, and dedicated safety evaluation.

OPENAI_API_KEY is optional for the platform to start. Without it, the authenticated chat endpoint returns HTTP 503 and no fabricated answer is served. Conversation text is not persisted in the app database; structured learning events and a minimal learning memory are stored. OpenAI Responses calls use store=False; this is not a promise that all provider-side abuse-monitoring retention is disabled.

The initial validated dataset scope remains Azerbaijani mathematics for grades 1–4. Other subjects or grade levels must not be presented as validated Rahat Öyrən curriculum content until separately sourced and evaluated.


## Pilot readiness

The repository includes a staged pilot plan and operational/safeguarding documents:
- docs/pilot/RO-PILOT-READINESS-001.md
- docs/pilot/RO-DATA-LIFECYCLE-001.md
- docs/pilot/RO-INCIDENT-RESPONSE-001.md
- docs/pilot/RO-PILOT-EVALUATION-001.md
- docs/pilot/RO-OPS-RUNBOOK-001.md
- docs/pilot/RO-AI-SAFETY-EVAL-001.md
- docs/pilot/RO-TEACHER-QUICKSTART-001.md
- docs/pilot/RO-SUPPORT-PLAYBOOK-001.md
- docs/pilot/RO-TEACHER-INTERVIEW-001.md

A synthetic technical dry run is possible. A real child pilot is **not approved** until legal review, school and parent/guardian consent, data-retention controls, provider data-transfer review, curriculum validation, teacher review workflow, and incident response are complete. See docs/STATUS.md for current blockers.

## AI environment variables

- OPENAI_API_KEY: server-side secret; never expose it to frontend.
- OPENAI_MODEL: defaults to gpt-6-luna.
- OPENAI_TIMEOUT_SECONDS: defaults to 30.
- RAHAT_AI_DAILY_REQUEST_LIMIT: defaults to 25 per learner per UTC day.

## API routes

Student-authenticated:
- GET /api/v1/ai/me/memory
- PATCH /api/v1/ai/me/memory
- DELETE /api/v1/ai/me/memory
- POST /api/v1/ai/me/signals
- POST /api/v1/ai/me/plan
- POST /api/v1/ai/chat

Platform-admin only:
- GET /api/v1/ai/opportunities

## Local development

Backend:
pip install -r backend/requirements.txt
cd backend && alembic upgrade head && cd ..
uvicorn app.main:app --app-dir backend --reload --port 8000

Frontend:
cd frontend
npm ci
npm run dev


### Local PostgreSQL password

Before running `docker compose -f infra/compose.yaml up`, set a unique `POSTGRES_PASSWORD` in your local `.env` file (copy `.env.example` and fill it in). Compose intentionally has no committed default database password.
