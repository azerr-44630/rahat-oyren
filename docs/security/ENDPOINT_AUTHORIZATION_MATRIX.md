# Backend Endpoint Authorization Matrix

**Reviewed source ref:** `main` after PR #153 merge (`4d1b6d66294e9e6c38b7dd88c406b99132c97f46`); includes PR #152 merge (`7ac8d9c42172e425d97896a7c75e07f32e4adcb9`)  
**Review date:** 2027-01-01  
**Scope:** All route decorators in `backend/app/routers/*.py` (76 route operations found).  
**Status:** Route inventory completed at source level; authorization behavior is PARTIALLY_ANALYZED until every route's positive and negative tests are executed and mapped.

## 1. Role model

The current account-level database constraint allows only `admin`, `teacher`, and `student` (`backend/app/models.py: User`). School roles are organization memberships: `director`, `deputy`, `teacher`, `student`. Therefore “director” and “deputy” are not standalone account roles; they require a teacher account plus an active organization membership. No psychologist role or case-scoped psychologist grant was found in the current model.

- **Admin** — platform-wide role; organization helper `require_org_role` grants admin bypass for organization-scoped operations; class-manager helper also grants admin access. Some class-teacher-only operations intentionally require an assigned/active teacher and do not grant admin bypass.
- **Director** — teacher account with active director membership in the specified organization.
- **Deputy** — teacher account with active deputy membership in the specified organization.
- **Teacher** — teacher account with active teacher membership and, for class-teacher actions, assignment as class teacher or class teacher membership.
- **Student** — student account with active student organization membership where required, and class membership for class resources.
- **Unauthenticated** — only explicitly listed account/token bootstrap endpoints.

## 2. Endpoint inventory

| # | Method and endpoint | Source handler | Current access rule observed |
|---:|---|---|---|
| 1 | POST /api/v1/auth/register | `auth.register` | Public; server assigns student role; email verification required before login. |
| 2 | POST /api/v1/auth/login | `auth.login` | Public credential exchange; email and global rate-limit buckets. |
| 3 | POST /api/v1/auth/verify-email | `auth.verify_email` | Public single-use verification token. |
| 4 | POST /api/v1/auth/resend-verification | `auth.resend_verification` | Public; global and email delivery limits. |
| 5 | POST /api/v1/auth/forgot-password | `auth.forgot_password` | Public; email delivery limits and non-disclosing response. |
| 6 | POST /api/v1/auth/accept-teacher-invitation | `auth.accept_teacher_invitation` | Public single-use invitation token; teacher account flow. |
| 7 | POST /api/v1/auth/reset-password | `auth.reset_password` | Public single-use password-reset token. |
| 8 | POST /api/v1/ai/chat/sessions | `ai.create_rahat_ai_chat_session` | Authenticated student only; session owner is current user. |
| 9 | GET /api/v1/ai/chat/sessions/{session_id} | `ai.read_rahat_ai_chat_session` | Authenticated student; query filters by current learner ID. |
| 10 | DELETE /api/v1/ai/chat/sessions/{session_id} | `ai.delete_rahat_ai_chat_session` | Authenticated student; query filters by current learner ID. |
| 11 | GET /api/v1/ai/me/memory | `ai.get_my_learning_memory` | Authenticated student only; own memory. |
| 12 | PATCH /api/v1/ai/me/memory | `ai.update_my_learning_preferences` | Authenticated student only; own memory. |
| 13 | DELETE /api/v1/ai/me/memory | `ai.delete_my_learning_memory` | Authenticated student only; own learning memory/history. |
| 14 | POST /api/v1/ai/me/signals | `ai.record_learner_signal` | Authenticated student only; current learner ID is used. |
| 15 | POST /api/v1/ai/me/plan | `ai.get_my_daily_teaching_plan` | Authenticated student only; own learning plan. |
| 16 | POST /api/v1/ai/chat | `ai.chat_with_rahat_ai` | Authenticated student only; learner ID comes from current account. |
| 17 | GET /api/v1/ai/teacher-review/availability | `ai.read_rahat_ai_teacher_review_availability` | Authenticated student only; exposes feature flag. |
| 18 | POST /api/v1/ai/chat/feedback | `ai.submit_rahat_ai_feedback` | Authenticated student; feedback record must belong to current learner. Sharing is feature-flagged and requires content HMAC checks and student membership. |
| 19 | GET /api/v1/ai/chat/feedback/{request_id}/review-case | `ai.get_my_rahat_ai_teacher_review_case` | Authenticated student; case must belong to current learner. |
| 20 | DELETE /api/v1/ai/chat/feedback/{request_id}/review-case | `ai.revoke_rahat_ai_teacher_review_share` | Authenticated student; own pending case only. |
| 21 | GET /api/v1/ai/review-queue | `ai.list_rahat_ai_teacher_review_cases` | Teacher account with active director/deputy/teacher membership in requested organization; max 100 cases. |
| 22 | POST /api/v1/ai/review-queue/{case_id}/resolve | `ai.resolve_rahat_ai_teacher_review_case` | Same organization staff gate; case must match organization and be pending. |
| 23 | GET /api/v1/ai/opportunities | `ai.read_ai_opportunities` | Platform admin only. |
| 24 | POST /api/v1/classes | `classes.create_class` | Active organization director/deputy/teacher; ordinary teacher cannot assign class to another teacher. Admin bypass through org helper. |
| 25 | POST /api/v1/classes/join | `classes.join_class_by_code` | Verified student only; join-code rate limit. |
| 26 | GET /api/v1/classes | `classes.list_classes` | Authenticated; admin sees all; others receive membership/organization-scoped classes. |
| 27 | GET /api/v1/classes/{class_id} | `classes.get_class` | Admin, active org director/deputy, assigned class teacher, or class member. |
| 28 | PATCH /api/v1/classes/{class_id} | `classes.update_class_grade` | Admin, active org director/deputy, or assigned class teacher/class teacher member. |
| 29 | POST /api/v1/classes/{class_id}/members | `classes.add_member` | Same class-manager gate; target account role and organization membership are checked. |
| 30 | DELETE /api/v1/classes/{class_id}/members/{user_id} | `classes.remove_member` | Same class-manager gate. |
| 31 | POST /api/v1/assignments/{assignment_id}/questions | `assignments.attach_assignment_questions` | Class teacher gate; approved/eligible question and assignment state checks apply. |
| 32 | GET /api/v1/assignments/{assignment_id}/questions | `assignments.list_assignment_questions` | Admin/org leader/class teacher/class member through class access helper. |
| 33 | POST /api/v1/classes/{class_id}/assignments | `assignments.create_assignment` | Class teacher gate. |
| 34 | GET /api/v1/classes/{class_id}/assignments | `assignments.list_assignments` | Class access; non-teachers see published assignments only. |
| 35 | GET /api/v1/assignments/{assignment_id} | `assignments.get_assignment` | Class access; non-teachers see published assignments only. |
| 36 | PATCH /api/v1/assignments/{assignment_id} | `assignments.update_assignment` | Class teacher gate. |
| 37 | DELETE /api/v1/assignments/{assignment_id} | `assignments.delete_assignment` | Class teacher gate. |
| 38 | GET /api/v1/classes/{class_id}/gradebook.csv | `assignments.export_class_gradebook` | Class teacher gate; CSV cells are formula-escaped. |
| 39 | GET /api/v1/audit-logs | `audit_logs.list_audit_logs` | Admin globally; director for own organization(s); other roles denied. |
| 40 | GET /api/v1/audit-logs/{log_id} | `audit_logs.get_audit_log` | Admin or director of the record's organization. |
| 41 | POST /api/v1/organizations | `organizations.create_organization` | Platform admin only. |
| 42 | GET /api/v1/organizations | `organizations.list_organizations` | Admin globally; other users only active organizations with qualifying membership. |
| 43 | GET /api/v1/organizations/{organization_id} | `organizations.get_organization` | Admin or active organization member. |
| 44 | POST /api/v1/organizations/{organization_id}/teacher-invitations | `organizations.invite_teacher` | Organization director only; organization/email rate limits. |
| 45 | GET /api/v1/organizations/{organization_id}/members | `organizations.list_organization_members` | Director or deputy in that organization. |
| 46 | POST /api/v1/organizations/{organization_id}/members | `organizations.add_organization_member` | Director/deputy; deputy can add students only; only admin can grant director role. |
| 47 | DELETE /api/v1/organizations/{organization_id}/members/{membership_id} | `organizations.end_organization_member` | Director; ending director membership is admin-only. |
| 48 | GET /api/v1/organizations/{organization_id}/audit-logs | `organizations.list_organization_audit_logs` | Organization director only. |
| 49 | POST /api/v1/organizations/{organization_id}/documents | `documents.create_organization_document` | Director or deputy in organization. |
| 50 | GET /api/v1/organizations/{organization_id}/documents | `documents.list_organization_documents` | Admin or active organization member; audience filtering for non-admin. |
| 51 | DELETE /api/v1/documents/{document_id} | `documents.delete_organization_document` | Director/deputy; deputy limited to own-created document; admin bypass. |
| 52 | POST /api/v1/organizations/{organization_id}/meetings | `meetings.create_meeting_room` | Director only. |
| 53 | GET /api/v1/organizations/{organization_id}/meetings | `meetings.list_meeting_rooms` | Admin or active org member; audience/role filtering. |
| 54 | POST /api/v1/meetings/{meeting_id}/participants | `meetings.invite_meeting_participant` | Director only; invitee must be active teacher/deputy member of same organization. |
| 55 | PATCH /api/v1/meetings/{meeting_id}/participants/me | `meetings.respond_to_meeting` | Authenticated user with organization membership; participant record is scoped to current user. |
| 56 | POST /api/v1/question-bank/items | `question_bank.create_question_bank_item` | Director or teacher in organization; admin bypass via organization helper. |
| 57 | GET /api/v1/question-bank/items | `question_bank.list_question_bank_items` | Director/deputy/teacher in requested organization; admin bypass. |
| 58 | POST /api/v1/question-bank/items/{item_id}/pedagogical-review | `question_bank.review_question_pedagogy` | Teacher in item's organization; creator cannot review own item. |
| 59 | POST /api/v1/question-bank/items/{item_id}/rights-review | `question_bank.review_question_rights` | Director or admin; creator cannot approve own item. |
| 60 | POST /api/v1/assignments/{assignment_id}/questions/{snapshot_id}/answer | `submissions.submit_question_answer` | Student in class; published assignment; snapshot bound to assignment; server-side grading and attempt limit. |
| 61 | GET /api/v1/assignments/{assignment_id}/attempts/me | `submissions.list_my_assignment_answer_attempts` | Student in class; own attempts only. |
| 62 | POST /api/v1/assignments/{assignment_id}/submissions | `submissions.create_submission` | Student in class; own submission only. |
| 63 | GET /api/v1/assignments/{assignment_id}/submissions | `submissions.list_assignment_submissions` | Class teacher only. |
| 64 | GET /api/v1/assignments/{assignment_id}/submissions/me | `submissions.get_my_submission` | Student in class; own submission only. |
| 65 | PATCH /api/v1/submissions/{submission_id} | `submissions.update_submission` | Student only; submission owner; reviewed work is immutable. |
| 66 | POST /api/v1/submissions/{submission_id}/grade | `submissions.grade_submission` | Class teacher only; score and correction constraints. |
| 67 | GET /api/v1/students/me/learning-history | `submissions.get_my_learning_history` | Student only; current student's own history, capped at 200. |
| 68 | GET /api/v1/classes/{class_id}/learning-analytics | `submissions.get_class_learning_analytics` | Class teacher only; aggregate results. |
| 69 | POST /api/v1/students/me/recall/reviews | `submissions.create_recall_review` | Student only; evidence tied to server-graded attempt. |
| 70 | GET /api/v1/students/me/recall | `submissions.list_my_recall_reviews` | Student only; own recall schedule. |
| 71 | DELETE /api/v1/students/me/recall | `submissions.delete_my_recall_reviews` | Student only; own recall schedule/history. |
| 72 | POST /api/v1/students/me/recall/{review_id}/complete | `submissions.complete_due_recall_review` | Student only; review and evidence bound to current student. |
| 73 | GET /api/v1/classes/{class_id}/recall-analytics | `submissions.get_class_recall_analytics` | Class teacher only; class-scoped aggregate/student schedule data. |
| 74 | GET /api/v1/users/me | `users.read_me` | Authenticated account; current user only. |
| 75 | PATCH /api/v1/users/me | `users.update_me` | Authenticated account; currently updates display name only. |
| 76 | GET /api/v1/users/lookup | `users.lookup_users` | Admin or director/deputy/teacher in requested org; non-admin requires org and target role; unassigned lookup is director/deputy only; result cap 10. |

## 3. Role-level negative test matrix

These are required scenarios, not claims that all have already been tested. Use two organizations (A and B), two classes, unrelated students, and distinct staff accounts. Every denial must also assert that no database mutation or data leakage occurred.

| Actor | Must be denied / constrained | Required assertion |
|---|---|---|
| Unauthenticated | Any protected AI, user, class, organization, submission, document, meeting, audit or question-bank route | 401; no resource disclosure. |
| Student | Create/update/delete class; add/remove class members; create/edit/delete assignment; attach questions; grade submissions; export gradebook; read other students' submissions/history/AI sessions/memory; read organization audit logs; access another tenant | 403 or non-disclosing 404; database unchanged. |
| Student | Submit answer or submission for unpublished assignment, another class, another student's resource, or mismatched question snapshot | Denied; no attempt/submission row created. |
| Teacher | Access another school's classes, learners, documents, audit logs, submissions, AI review queue or question bank | Denied; no cross-tenant data. |
| Teacher | Grade or export class where they are not assigned/member teacher; review own question; approve rights | Denied. |
| Teacher | Promote a member to director/deputy or end director membership | Denied. |
| Deputy | Create meeting, invite meeting participant, invite teacher, end staff membership, read audit logs, approve rights | Denied. |
| Deputy | Add teacher/director/deputy membership or remove a different person's document | Denied. |
| Deputy | Add student to own organization/class where permitted; ensure cannot add student from another organization | Allowed only for same tenant and valid account. |
| Director | Read/manage another organization's membership, audit logs, documents, meetings, review cases, question bank or students | Denied. |
| Director | Grant director role, end director membership, approve own question rights, or access unassigned accounts belonging to another tenant | Denied. |
| Admin | Access platform-admin endpoints; verify organization scoping when a tenant ID is supplied; ensure admin cannot impersonate a student or bypass student ownership checks accidentally | Expected admin capability only where source explicitly grants it; student-only self-service routes remain student-only. |
| Any authenticated role | Change `role`, `auth_version`, `email_verified`, `is_active`, organization membership or ownership through `PATCH /users/me` | Request schema must reject/ignore forbidden fields; database values unchanged. |
| Any actor | Guess UUIDs, replay expired/revoked tokens, change path IDs, tamper with organization_id, send duplicate/concurrent membership changes | Denial or conflict; no partial writes; audit evidence recorded where applicable. |

## 4. Sensitive-data boundaries

### AI transcripts and learning data

- Chat transcript rows are keyed to `learner_id`; session read/delete queries include the authenticated learner ID.
- Chat sessions have a 30-day expiry and a maximum of 80 stored messages; recent server-owned messages are used for context. Browser-supplied assistant messages must never be trusted as history.
- Learning memory and learner signals are current-user scoped.
- AI feedback is scoped to the learner's quality record. Teacher sharing is gated by a disabled-by-default feature flag, HMAC comparison of question/answer/context, contact-info screening and active student membership.
- Review cases are organization-scoped and have a 30-day expiry. Review queue is limited to 100 records per query.
- The teacher-review flag being disabled is not proof of parental consent. Do not enable teacher sharing until a separate, auditable guardian-consent and school-policy process is designed and verified.
- No psychologist role or case-scoped psychologist grant exists in the inspected model. Do not expose all student or AI-risk data to a school psychologist by adding a broad role; design a minimum-necessary, time-bounded, case-specific grant with audit and revocation first.

### Other sensitive records

- Submission content, answer attempts, recall history and gradebook data are educational records. Keep student self-service endpoints owner-scoped and teacher endpoints class-scoped.
- Audit logs can contain actor, target, organization and JSON details. Review every log producer for accidental chat content, access tokens, email/phone or student narrative.
- Organization membership listing returns staff/student display name and email to director/deputy; validate this against minimum-necessary disclosure and the platform's legal basis.
- User lookup returns email and display name to authorized organization staff. The current result cap is 10; test role and tenant filtering with historical/ended memberships.
- No production encryption, key-management, database-role or backup access guarantees can be inferred from ORM models.

## 5. Source-level findings requiring follow-up

| ID | Finding | Evidence | Priority | Next action |
|---|---|---|---|---|
| F-001 | Browser bearer token is stored in `localStorage`, exposing it to successful same-origin script injection. | `frontend/src/api.js`: `getToken`, `setToken`, `clearToken`. | High | Review CSP/XSS exposure and design HttpOnly/Secure/SameSite cookie migration plus CSRF protections. Do not switch storage without end-to-end auth tests. |
| F-002 | No MFA implementation was found in the reviewed authentication and user models. | `backend/app/deps.py`, `backend/app/routers/auth.py`, `backend/app/models.py`. | High | Add MFA for platform admins and privileged school staff; recovery, enrollment, step-up and session revocation tests. |
| F-003 | No dedicated psychologist identity/authorization model or case-scoped grant was found. | User role constraint and organization membership role constraint in `backend/app/models.py`. | High | Keep access disabled; design case-scoped access with explicit referral, minimum data, expiry, audit and revocation. |
| F-004 | Teacher AI review sharing depends on a feature flag and learner action; guardian-consent evidence is not represented in the reviewed flow. | `backend/app/routers/ai.py: submit_rahat_ai_feedback`. | High | Keep flag off until guardian consent and school policy are represented and verified. |
| F-005 | Global protection against bulk reads/exports and anomaly detection is not established by the reviewed route code. | Auth rate limits exist; gradebook CSV and multiple list/search routes need dedicated monitoring/rate policies. | High | Define per-user/per-tenant export limits, alerts, and audit events; test concurrency and abuse. |
| F-006 | Audit details are an unrestricted JSON field; producer-level redaction and tamper-resistance are not established. | `AuditLog.details` model and `record_audit_log` call sites. | High | Inventory every producer; enforce allow-listed structured fields and redaction tests; protect logs externally. |
| F-007 | Retention is visible for AI chat/review records but no complete lifecycle is proven for audit logs, backups and all learning records. | AI retention service; audit model/migration and provider controls require review. | Medium | Define data-class retention and deletion evidence, including backup expiry. |
| F-008 | Security scans are report-only for Bandit, Semgrep, pip-audit and npm audit. | `.github/workflows/security-scans.yml`. | Medium | Triage current reports and then introduce severity-based CI gates. |
| F-009 | `require_class_teacher` does not grant admin bypass, unlike `get_class_for_user` and `require_class_manager`. | `backend/app/deps.py`. | Review | Confirm this is intentional for assignment grading/export/teacher operations; add explicit admin-negative/positive tests and document the policy. |

## 6. Database and migration verification scope

There are 20 migration files in the current main tree. Existing `backend/tests/test_migrations.py` runs upgrade to head, verifies expected tables/columns/check constraints, downgrades to base, then upgrades again. It uses a dedicated local PostgreSQL database name and refuses non-local hosts; do not weaken these safeguards.

Additional verification still required:

1. Check Alembic revision graph for a single head, missing parents, duplicate revision IDs and cycles.
2. Compare current SQLAlchemy metadata with the migrated PostgreSQL schema (including indexes, unique partial indexes, check constraints, foreign keys and server defaults).
3. Test tenant-bound foreign-key relationships and delete/cascade behavior.
4. Test race conditions for membership grants, join codes, attempt limits, review-case resolution and quota counters.
5. Test retention cleanup against expired and unexpired synthetic rows.
6. Inspect provider encryption, backup retention, restore access and production database roles separately.

## 7. Test execution evidence

The baseline PR commit triggered GitHub Actions:

- CI run: `53078737863` — completed successfully.
- Backend Python 3.11, 3.12 and 3.13 jobs — successful.
- Backend Python 3.13 log: **379 passed, 10 warnings in 18.39s**.
- Frontend Node 22 build — successful.
- Tokenizer tooling tests — successful.
- PostgreSQL backup/restore smoke test — successful with synthetic data.
- Security Scans run: `53078737904` — successful; note that the configured SAST/dependency checks are report-only, so workflow success is not equivalent to zero findings.

This CI execution ran on a documentation-only PR commit whose application source matches the reviewed `main` source. It verifies the existing test suite against that source snapshot; it does not mean the new negative scenarios in section 3 have all been added or individually mapped.



## 7.1. HTTP authorization regression coverage added after baseline

PR #152 was merged as `7ac8d9c42172e425d97896a7c75e07f32e4adcb9`. Its tests use FastAPI `TestClient`, the real login endpoint and bearer JWTs; they do not call route handlers directly. The test file's shared `client` fixture enables `rahat_ai_teacher_review_enabled=True`, so the flag is active for every test in that module (test configuration only; no production setting is changed).

| Route | HTTP negative coverage | Positive control | Persistence / side-effect assertion | Evidence |
|---|---|---|---|---|
| `POST /api/v1/ai/review-queue/{case_id}/resolve` | Outsider teacher using owner's organization ID receives 403 with exact detail; outsider using own organization ID with another school's case ID receives 404 with exact detail. | Owner-school teacher resolves the same case with 200. | After both denials, `status=pending`, `reviewed_by=null`, `review_outcome=null`, `resolution_note=null`; after owner resolve, DB values match response. | `backend/tests/test_api_rbac.py::test_teacher_review_resolve_is_http_authenticated_org_scoped_and_non_mutating_on_denial` |
| `DELETE /api/v1/ai/chat/sessions/{session_id}` | Another student receives 404 with exact detail when deleting the owner's session. | Owner reads the session with 200 and deletes it with 204. | After denial, session and message history remain unchanged; after owner deletion, session row is absent. | `backend/tests/test_api_rbac.py::test_chat_session_delete_is_http_owner_scoped_and_preserves_messages_on_denial` |
| `GET /api/v1/ai/chat/sessions/{session_id}` | No explicit foreign-owner GET denial assertion was added by PR #152; do not mark as HTTP-negative-covered based on the DELETE test. | Owner reads the session with 200. | Message history returned by HTTP matches persisted messages. | Same chat-session test above |

**CI evidence for PR #152:** all 12 GitHub check runs completed with `success`, including backend Python 3.11/3.12/3.13, tokenizer tooling, frontend build, PostgreSQL backup/restore, SAST/dependency audit and secret scan. This is evidence for this commit's workflow checks, not a claim that every endpoint in the 76-route inventory is covered.

## 7.2. Previously identified routes still lacking direct HTTP invocation coverage

The following five routes were the targeted HTTP-test backlog from the route-handler invocation audit. PR #153 has now merged real login/token/TestClient tests for them into `main`; the exact scenarios and merge evidence are recorded in section 7.3 below.

| Route | Source-observed access rule | Minimum HTTP test focus |
|---|---|---|
| `POST /api/v1/ai/me/signals` | Authenticated student only; signal is recorded for current learner. | Student can record own signal; non-student and unauthenticated requests denied; verify no signal is attributed to another learner. |
| `GET /api/v1/ai/opportunities` | Platform admin only. | Admin positive control; teacher/student denied; unauthenticated denied. |
| `GET /api/v1/assignments/{assignment_id}` | Class access; non-teachers see published assignments only. | Assigned teacher and enrolled student positive controls; foreign-school teacher, same-school non-class teacher, and same-school non-class student denied; unpublished assignment visibility constrained. |
| `DELETE /api/v1/assignments/{assignment_id}` | Class teacher gate. | Assigned class teacher can delete; enrolled student, foreign-school teacher, and same-school non-class teacher denied; assert assignment state unchanged after every denial. |
| `GET /api/v1/organizations/{organization_id}` | Admin or active organization member. | Active member and admin positive controls; non-member denied; ended membership does not retain access. |

### PR #153 coverage status — merged and verified in main

PR #153 adds real HTTP tests for all five routes above. Its assignment test now includes the additional school/class boundary cases:
- student in the class attempts `DELETE` and must receive 403;
- same-school teacher not assigned to the class attempts both `GET` and `DELETE`, each with exact denial detail;
- same-school student not enrolled in the class attempts to read a published assignment and must be denied;
- foreign-school teacher's `GET` and `DELETE` 403 responses assert exact `detail` values.

**Status:** merged into `main` by PR #153. Squash merge commit: `4d1b6d66294e9e6c38b7dd88c406b99132c97f46`. Tested source head: `a2f1db505e85fdb90dfc9283f4e4b91959a1de5b`. GitHub reported all 12 check runs completed with `success`, including backend Python 3.11/3.12/3.13, tokenizer, frontend build, PostgreSQL backup/restore, SAST/dependency audit and secret scan. The five routes above now have the stated HTTP positive/negative coverage in `main`.

## 8. Completion criteria

- Every endpoint has an explicit role/tenant/resource/action policy.
- Every endpoint is linked to at least one positive and one negative test where applicable.
- Cross-tenant and object-owner denial tests assert both response and absence of side effects.
- All migrations pass fresh install, upgrade and downgrade/re-upgrade tests on isolated PostgreSQL.
- Frontend auth behavior and API authorization are tested together.
- Runtime checks are performed only in staging with synthetic data.
- Each confirmed issue is fixed in a separate PR with a regression test; no blanket “security complete” claim is made while any high-risk control remains unverified.
