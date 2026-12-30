# Rahat Öyrən

Teacher-led, organization-scoped education support platform focused on assessment, learning progress, and actionable feedback.

## Mission and public-interest direction

Rahat Öyrən is a public-interest education platform. Its first strategic priority is to make quality learning accessible to every student, regardless of family income or location.

- Student access to the platform's core learning services is free; students are not the paying customer.
- The product is judged by demonstrated learning, accessibility, safety, and trust—not screen time, upselling, or raw user growth.
- Teachers remain responsible for pedagogical decisions. AI supports learning and teacher workflows; it does not replace teachers.
- Student data is not sold and must not be used for targeted advertising.
- The platform will seek a diversified, sustainable operating model through institutional partnerships, private schools and education networks, company social-impact programmes, and local/international education foundations. It will not depend on state funding as its primary operating assumption.
- Growth is gated by evidence: first establish a safe and useful foundation, then validate learning impact, and only then expand.

The approved three-stage strategy and its scope boundaries are documented in [RO-STRATEGY-001](docs/strategy/RO-STRATEGY-001.md).

## Architecture & Current Capabilities

- **Backend:** FastAPI, PostgreSQL (psycopg), SQLAlchemy 2.0, Alembic.
- **Authentication & Security:** Argon2id password hashing, HMAC-SHA256 bearer tokens, restricted public registration (student role only), organization-scoped RBAC and audit logs.
- **Organizations & Teaching Workflow:** Schools and education centers, classes, memberships, school-managed teacher invitations, assignments, submissions, teacher grading, audited class-scoped CSV gradebook export, meetings, and organization documents.
- **Rahat AI v0.2 foundation:** Student-scoped learning memory, observable learning signals, rule-based daily teaching plans, explainable pedagogical decision map, learner-declared interests and humor preference, internal AI quality score, daily request quota, OpenAI Responses API adapter, and text moderation of input/output.
- **Frontend:** React + Vite, including student-facing Rahat AI workspace and learner-controlled memory/preferences.
- **CI:** GitHub Actions runs backend tests against PostgreSQL 16 on Python 3.11–3.13 and frontend builds on Node 22.

## Rahat AI status and limits

Rahat AI is not yet approved for a real child pilot. Before activation with real learners, the project requires legal review of child data processing and parental consent, provider data-transfer review, retention/deletion controls, curriculum-grounded answer validation, teacher review workflow, and dedicated safety evaluation.

OPENAI_API_KEY is optional for the platform to start. The authenticated chat endpoint can use an optional secondary OpenAI-compatible provider configured with RAHAT_AI_SECONDARY_API_KEY, RAHAT_AI_SECONDARY_BASE_URL, and RAHAT_AI_SECONDARY_MODEL when the primary provider has a retryable transport, rate-limit, or server-side failure. Permanent request/authentication failures do not trigger cross-provider failover. The secondary endpoint must support both the Responses API and the Moderations API; otherwise the request fails closed. A second endpoint does not guarantee resilience if it shares the same upstream vendor, region, network, or account dependency. Provider failover is sequential and request-driven (not an active health-check/circuit-breaker system); each provider may make separate moderation/generation calls, so a failover can noticeably increase response latency, and no secondary provider is considered production-verified until its credentials, endpoint compatibility, data-transfer terms, retention, and child-safety behavior have been reviewed. When no provider is configured or all configured providers fail, the API returns an error rather than inventing a learning answer. Conversation text is not persisted in the app database unless the learner explicitly opts into a server-side chat session; structured learning events and a minimal learning memory are stored. OpenAI Responses calls use store=False; this is not a promise that all provider-side abuse-monitoring retention is disabled.

The initial validated dataset scope remains Azerbaijani mathematics for grades 1–4. Other subjects or grade levels must not be presented as validated Rahat Öyrən curriculum content until separately sourced and evaluated.

## Proposed learning research and future capabilities

The following four concepts are proposed research and product directions for future Rahat AI development. They are **not implemented or currently available features**. Each must pass a separate feasibility review, pedagogical validation, privacy and child-safety review, and staged testing before being included in a learner-facing release.

### 1. Cross-Domain Resonator

**Goal:** Help learners transfer an established concept from one subject to another by identifying meaningful similarities in their underlying structures—not merely matching keywords or surface-level analogies.

Potential capabilities:
- Compare concepts through their components, relationships, dependencies, constraints, and dynamic behavior.
- Build a "resonance bridge" containing a side-by-side structural map, carefully qualified transfer rules, and short validation exercises.
- Present explanations through suitable formal notation, diagrams, concise text, and grounded real-world examples.
- Measure whether the learner can correctly apply the transferred principle in a new context, and revise the explanation when misconceptions appear.
- Adjust abstraction and explanation depth to the learner's demonstrated knowledge.

**Reliability requirement:** The system must distinguish a true structural correspondence from a loose analogy, state where the comparison breaks down, and never imply that two different mechanisms are identical without evidence.

### 2. Inner Council (Cognitive Conflict Engine)

**Goal:** Develop critical thinking and metacognition by presenting a topic through several explicitly artificial reasoning perspectives.

Potential capabilities:
- Use a configurable set of reasoning roles, such as Skeptic, Practical Thinker, Context Analyst, Optimizer, and Empathy Advocate.
- Let these roles present competing arguments, identify assumptions, question evidence, and expose trade-offs.
- Ask the learner to evaluate the arguments, justify a decision, or synthesize a better-supported conclusion.
- Track learning evidence about reasoning strategies and use it to select future exercises.
- Revisit earlier decisions through retrieval and reflection activities.

**Reliability and safeguarding requirements:** These roles are learning tools, not real inner voices, identities, diagnoses, or independent personalities inside the learner. The system must not pressure learners to disclose private thoughts or frame disagreement as a psychological assessment. It must reward evidence-based reasoning rather than agreement with a preferred persona.

### 3. Shadow Knowledge Engine

**Goal:** Identify useful prerequisite, adjacent, and potentially future-relevant knowledge alongside the learner's main learning path.

Potential capabilities:
- Build a transparent map of prerequisite concepts and carefully selected cross-subject connections.
- Offer optional "shadow questions" that test whether the learner can apply current knowledge in a less familiar context.
- Explain why a connection may be useful and distinguish established applications from speculative future relevance.
- Detect recurring conceptual gaps and recommend an explicit, reviewable activity to address them.
- Offer collaborative activities only where age-appropriate, consented, moderated, and consistent with school-level access controls.

**Reliability requirement:** The shadow path must not silently change the learner's curriculum or interrupt core instruction. Recommendations must be explainable, optional, proportionate to the learner's level, and subordinate to validated learning objectives. Labour-market and technology forecasts, if ever added, must be dated, sourced, and presented with uncertainty.

### 4. Life-Signal Forgetting Rescue Engine

**Goal:** Improve durable recall by using appropriate learning evidence and optional learner-controlled context to identify when previously learned material may need review.

Potential capabilities:
- Estimate review needs using demonstrated recall, error patterns, elapsed time, and prior retrieval performance.
- Offer short, contextual retrieval-practice or application missions when a concept appears at risk of being forgotten.
- Adjust task format and difficulty based on learning performance and learner feedback.
- Explain which concepts need reinforcement and let the learner control review timing and intensity.
- Evaluate retention through later, low-pressure checks rather than relying on a single immediate score.

**Safety and privacy requirements:** The platform must never deliberately weaken a learner's memory, manufacture a "memory emergency", impose emotional stakes, or use artificial urgency and high-pressure scenarios. Sleep, stress, health, wearable, phone-usage, and other sensitive life signals must not be collected by default or inferred as diagnoses. Any future contextual integration would require a clear purpose, explicit and revocable consent, data minimization, age-appropriate safeguards, and legal review. The baseline design should work without such signals.

### Development and validation principles

These concepts will be evaluated independently and may be simplified, postponed, or rejected if evidence does not support them. A concept is not considered complete because a demo or AI-generated explanation exists.

Before release, each capability must have:
- A documented learning objective, scope, and age-appropriate use case.
- A source-backed pedagogical rationale and a review of existing research and comparable products.
- A clear architecture, data-flow description, threat model, and privacy assessment.
- Tests for correctness, hallucination, failure modes, accessibility, and misuse.
- Evaluation with representative learning tasks and human educator review.
- A feature flag and staged rollout plan, with monitoring and a rollback path.

The teacher remains responsible for pedagogical decisions. These capabilities must support—not replace—teacher guidance, validated curriculum content, and learner agency.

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
```bash
pip install -r backend/requirements.txt
cd backend && alembic upgrade head && cd ..
uvicorn app.main:app --app-dir backend --reload --port 8000
```

Frontend:
```bash
cd frontend
npm ci
npm run dev
```

### Local PostgreSQL password

Copy `.env.example` to `.env`, set a unique `POSTGRES_PASSWORD`, then run `docker compose --env-file .env -f infra/compose.yaml up`. Compose intentionally has no committed default database password.
