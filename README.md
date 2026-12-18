# Rahat Öyrən

**Rahat Öyrən** is a teacher-led learning and assessment platform for schools and education centres. It brings class management, assignments, student submissions, teacher feedback, progress records, and an AI-assisted learning workspace into one product.

> **Project status:** Active development. The repository contains working application code and automated tests, but this does **not** mean the product is approved for unrestricted production use or for a real child pilot. See [Pilot readiness and safety](#pilot-readiness-and-child-safety).

## What is currently implemented

The following describes functionality present in the repository's `main` branch. A feature being implemented in code does not, by itself, confirm that it is enabled in the live deployment.

### School and classroom workflow

- School and education-centre organizations, classes, memberships, and organization-scoped access control.
- School-managed teacher invitations.
- Verified students can join a class using an invitation code. Codes are protected from student-facing class details and join attempts are rate-limited.
- Teacher-created assignments with optional deadlines.
- Student submissions and teacher grading.
- Audited teacher grade corrections with a reason.
- Class-scoped CSV gradebook export.
- Organization meetings and documents.
- Teacher-authored question-bank drafts, restricted to authorized teaching roles and kept separate from the student workspace.

### Accounts and security

- FastAPI backend with PostgreSQL, SQLAlchemy 2.x, and Alembic migrations.
- Argon2id password hashing and HMAC-SHA256 bearer-token authentication.
- Public registration is restricted to the student role; email verification and password-reset flows are implemented.
- Organization-scoped role-based access control (RBAC) and audit logging.
- One-time, server-side bootstrap process for the first platform administrator.
- Production CORS and API response security-header controls are included in the codebase.
- The Rahat Security Engine (RSE) integration configuration is **disabled by default**; its presence is not evidence that an external security service is connected or running.

### Rahat AI

The repository includes an early Rahat AI foundation:

- Student-scoped learning memory and learner-controlled memory/preferences.
- Learning signals and rule-based daily learning plans.
- An explainable pedagogical decision map and internal quality signal.
- A hybrid mentor-first teaching approach, with a new-conversation action.
- Daily request quotas and text moderation around provider requests.
- An OpenAI Responses API adapter.

AI availability depends on server-side provider configuration. `OPENAI_API_KEY` is optional for starting the platform; without it, the authenticated chat endpoint returns HTTP 503 rather than inventing an answer. Conversation text is not stored in the application database; structured learning events and minimal learning memory are stored. Responses API calls use `store=False`, which does not guarantee that all provider-side abuse-monitoring retention is disabled.

**Curriculum scope:** the initial validated dataset scope is Azerbaijani mathematics for grades 1–4. Do not treat other subjects or grade levels as validated Rahat Öyrən curriculum content until they have been separately sourced and evaluated.

## Technology

| Area | Technology |
|---|---|
| Backend API | Python, FastAPI |
| Database | PostgreSQL |
| ORM and migrations | SQLAlchemy 2.x, Alembic |
| Frontend | React, Vite |
| AI provider adapter | OpenAI Responses API |
| Deployment configuration | Render Blueprint |
| Automated checks | GitHub Actions |

The frontend is a responsive web application. The repository does not currently establish that a native Android APK is published.

## Automated checks

GitHub Actions includes backend testing against PostgreSQL 16 on Python 3.11–3.13 and a frontend build on Node.js 22. The repository also includes a synthetic PostgreSQL backup-and-restore smoke test.

A passing CI workflow is evidence that the tested code paths passed in CI; it is not a substitute for production health checks, a real email-delivery test, a security assessment, or a supervised school pilot.

## Pilot readiness and child safety

**A real pilot involving children or real student data must not begin solely because the application runs.** Before such a pilot, the project needs documented completion and approval of, at minimum:

- Legal review of child-data processing, the lawful basis, and parental/guardian consent.
- Written school approval and age-appropriate student information.
- Review of data transfers to AI/email providers, provider terms, and retention.
- Verified data export, account deletion, backup-retention, and restore procedures.
- A tested staging environment, real mailbox delivery, monitoring, incident escalation, and rollback.
- Curriculum-grounded AI evaluation, teacher review/escalation workflows, and dedicated safety testing.
- Named pilot owners and safeguarding contacts.

Synthetic technical testing is different from a real learner pilot. A teacher-only dry run also requires the relevant environment and email checks.

For the detailed operational checklist and recorded blockers, see [docs/STATUS.md](docs/STATUS.md) and the documents under [docs/pilot](docs/pilot/). Check their last-updated dates before relying on them: operational and deployment status can change independently of application code.

## AI configuration

Set these variables on the **backend only**:

| Variable | Purpose | Repository default |
|---|---|---|
| `OPENAI_API_KEY` | Provider credential; optional for platform startup | Not set |
| `OPENAI_MODEL` | Model identifier | `gpt-6-luna` |
| `OPENAI_TIMEOUT_SECONDS` | Provider request timeout | `30` |
| `RAHAT_AI_DAILY_REQUEST_LIMIT` | Per-learner daily request quota (UTC day) | `25` |

Never expose provider credentials through frontend variables such as `VITE_*`.

For email delivery, the backend supports SMTP and an optional Resend HTTPS provider. See [backend/EMAIL_SETUP.md](backend/EMAIL_SETUP.md). Teacher invitation details are in [backend/TEACHER_INVITATIONS.md](backend/TEACHER_INVITATIONS.md).

## AI API routes

Student-authenticated routes:

- `GET /api/v1/ai/me/memory`
- `PATCH /api/v1/ai/me/memory`
- `DELETE /api/v1/ai/me/memory`
- `POST /api/v1/ai/me/signals`
- `POST /api/v1/ai/me/plan`
- `POST /api/v1/ai/chat`

Platform-admin route:

- `GET /api/v1/ai/opportunities`

## Local development

### Requirements

- Python 3.11 or newer (CI currently tests 3.11–3.13).
- Node.js 22.
- PostgreSQL 16 for the full backend test/development setup.

### Backend

From the repository root:

```bash
python -m venv .venv
# Activate the virtual environment, then:
pip install -r backend/requirements.txt
cd backend
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Configure the database and any optional provider/email settings using environment variables. Use `.env.example` as a reference; never commit real secrets.

### Frontend

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev
```

The frontend development server uses Vite. Set `VITE_API_BASE_URL` to the backend URL when required by your local setup.

## Repository structure

- `backend/` — API, database models, migrations, and backend tests.
- `frontend/` — React/Vite application.
- `docs/` — project status, AI, pilot, roadmap, and security documentation.
- `infra/` — infrastructure-related files.
- `render.yaml` — Render deployment blueprint.
- `.github/workflows/` — CI workflows.

## Development principle

**Əvvəl sübut, sonra miqyas — evidence before scale.** Build and validate the smallest safe learning workflow, verify it with teachers, and only then expand subjects, grade levels, automation, or deployment scope.
