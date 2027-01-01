# Rahat Öyrən — Security & Privacy Baseline

**Baseline date:** 2027-01-01  
**Repository:** `azerr-44630/rahat-oyren`  
**Reviewed ref:** `main` at tree `4fb790fe67c3a2c6c10a5a7ba0a57277752ebca9`  
**Working branch:** `security/privacy-baseline-2027-01-01`  
**Purpose:** Define security and privacy requirements and record what repository evidence currently supports. This document is not a certification, penetration-test report, or claim that production is secure.

## 1. Evidence and status rules

A requirement written here is **not** evidence that it is implemented. A code path is not, by itself, evidence that the control works under realistic conditions. Every control must carry evidence and a scope status.

### Coverage status

- **ANALYZED** — the stated scope was inspected and the conclusion is supported by named evidence. This does not imply the whole system or production environment was assessed.
- **PARTIALLY_ANALYZED** — some relevant code/tests were inspected, but important paths, configurations, runtime behavior, or abuse cases remain unverified.
- **NOT_ANALYZED** — no adequate evidence has been collected.

### Implementation/evidence status

- **SOURCE_PRESENT** — implementation is visible in source/configuration; effectiveness is not yet proven.
- **TESTED** — a relevant automated or manual test was executed and its result is recorded.
- **RUNTIME_VERIFIED** — behavior was verified in an explicitly authorized deployed/staging environment.
- **GAP_CONFIRMED** — source inspection demonstrates a missing control or a concrete weakness.
- **UNKNOWN** — evidence is insufficient.

Never upgrade a control to TESTED or RUNTIME_VERIFIED merely because a test file or configuration exists. Record the exact command, environment, date, result, and artifact/commit for each executed test. Do not run destructive tests against production or real student data.

## 2. Current repository evidence reviewed

The initial source review inspected, among others:

- Authentication and authorization: `backend/app/deps.py`, `backend/app/routers/auth.py`, `backend/app/routers/organizations.py`, `backend/app/routers/users.py`.
- Data model and schema: `backend/app/models.py`, `backend/alembic/versions/c3f4a8e21d09_add_organizations_and_org_memberships.py`, `backend/alembic/versions/d4e5f6a7b8c9_add_audit_logs.py`.
- Audit and rate limits: `backend/app/audit.py`, `backend/app/routers/audit_logs.py`, `backend/app/rate_limit.py`.
- Frontend token handling: `frontend/src/api.js`.
- Deployment and CI: `render.yaml`, `.github/workflows/security-scans.yml`.
- Relevant tests present in the repository: `backend/tests/test_api_rbac.py`, `test_organization_rbac.py`, `test_audit_logs.py`, `test_auth_login_rate_limits.py`, `test_auth_tokens.py`, `test_api_security_headers.py`.

**Execution limitation:** This initial pass is a GitHub source/configuration review. The test suite was not executed in this review; no production database, cloud control plane, provider account, live student account/data, or deployed endpoint was accessed. Presence of tests and CI workflows is recorded only as source evidence.

## 3. Initial control assessment

| ID | Control / requirement | Initial coverage | Source evidence and current assessment |
|---|---|---|---|
| AUTH-01 | Password hashing uses a modern password hash and safe verification | PARTIALLY_ANALYZED | `backend/app/deps.py` uses Argon2 and supports legacy PBKDF2 rehash. Parameters, operational behavior, and production configuration still require test/runtime verification. SOURCE_PRESENT only. |
| AUTH-02 | Password reset and verification tokens are random, hashed at rest, expiring and single-use | PARTIALLY_ANALYZED | `backend/app/routers/auth.py` hashes tokens, expires them and marks use. Relevant tests exist but were not run in this pass. SOURCE_PRESENT only. |
| AUTH-03 | Access tokens can be revoked after account security changes | PARTIALLY_ANALYZED | JWT-like tokens include expiry and `auth_version`; `get_current_user` compares the token version with the database value. Revocation behavior and expiry configuration need executed tests. SOURCE_PRESENT only. |
| AUTH-04 | MFA is enforced for privileged accounts | NOT_ANALYZED | No MFA implementation was identified in the reviewed authentication path. Treat as a confirmed implementation gap for the current inspected path; inspect all auth alternatives before finalizing. GAP_CONFIRMED (scoped source finding). |
| AUTH-05 | Login/registration/token endpoints resist automated abuse | PARTIALLY_ANALYZED | `auth.py` defines per-email/global limits; `rate_limit.py` uses atomic database-backed counters and hashed bucket keys. Limits do not establish protection for general read/export APIs or distributed abuse; tests not executed. |
| AUTH-06 | Session storage resists token theft through same-origin script injection | ANALYZED (frontend storage path only) | `frontend/src/api.js` stores bearer token in `localStorage`. This is an architecture risk if script injection occurs. HttpOnly cookie migration, CSRF design and XSS review are not performed. GAP_CONFIRMED for localStorage-based token storage. |
| AUTHZ-01 | Authorization is enforced server-side, not only in the frontend | PARTIALLY_ANALYZED | `deps.py` contains server-side user/org/class access checks. `test_api_rbac.py` and `test_organization_rbac.py` contain negative scenarios, but were not executed and not every endpoint was exhaustively reviewed. |
| TENANT-01 | A school cannot access another school's users, classes, submissions or records | PARTIALLY_ANALYZED | Organization membership filters and class access helpers are present; organization RBAC tests cover isolation scenarios. Need endpoint-by-endpoint IDOR matrix, test execution, and staging verification. |
| TENANT-02 | Unassigned student lookup cannot disclose accounts linked to another tenant | PARTIALLY_ANALYZED | `users.py` excludes accounts with any organization membership when `include_unassigned` is requested. Tests exist in lookup/RBAC suites; not executed in this pass. |
| ROLE-01 | Psychologist access is restricted to explicitly authorized safeguarding cases | NOT_ANALYZED | The inspected top-level `User.role` constraint currently lists admin/teacher/student, and organization membership roles list director/deputy/teacher/student. No dedicated psychologist authorization model was identified in this review. This must be designed and tested before any psychologist access is enabled. |
| DATA-01 | Data inventory, classification and purpose limitation exist | PARTIALLY_ANALYZED | User/profile, organization, submission, document, AI memory, review and chat-session models exist. No complete field-level data inventory/classification or purpose/retention register was verified. |
| DATA-02 | Personal/profile data, learning content, safeguarding signals and security logs have appropriately separated access boundaries | PARTIALLY_ANALYZED | Data is represented by multiple tables/models, but separate tables alone do not prove isolation. Cross-domain access policy and database-role boundaries have not been verified. |
| DATA-03 | Sensitive data is encrypted at rest and in backups | NOT_ANALYZED | Application source does not prove managed-database disk encryption, backup encryption, key custody or restore controls. Requires provider/database configuration evidence. |
| DATA-04 | Data retention and deletion are enforced for every sensitive data category | PARTIALLY_ANALYZED | AI chat sessions have expiry fields and a retention service exists; audit logs have no expiry/retention mechanism visible in the inspected model/migration. Full retention schedule, scheduled cleanup execution and backup expiry remain unverified. |
| LOG-01 | Sensitive actions are auditable and logs are tenant-scoped | PARTIALLY_ANALYZED | Audit model, helper, read routes and isolation tests exist. Tests were not run. Completeness of security-sensitive event coverage and log tamper resistance are unverified. |
| LOG-02 | Audit details do not accidentally store passwords, tokens, chat text or unnecessary personal data | NOT_ANALYZED | `AuditLog.details` is a general JSON field. A producer-by-producer payload review and redaction tests are required. |
| LOG-03 | Log access, integrity, retention and alerting are protected | PARTIALLY_ANALYZED | Read access is restricted in inspected routes; append-only behavior, remote immutable storage, retention, alert rules and operational monitoring are not established by the reviewed source. |
| RATE-01 | High-volume reads, exports and scraping are rate-limited and monitored | NOT_ANALYZED | Auth-specific limits were found. A global/API-level policy for sensitive read, search, report and export endpoints was not established. |
| OPS-01 | Production database access follows least privilege and just-in-time approval | NOT_ANALYZED | Repository source cannot establish actual staff access, provider IAM, database roles, break-glass workflow or access reviews. |
| OPS-02 | Secrets are kept out of source and rotated after compromise | PARTIALLY_ANALYZED | Environment-based configuration is present; CI secret scanning exists. Actual provider secret inventory, access policy, rotation history and historical exposure review are outside repository evidence. |
| OPS-03 | Deployment security configuration is verified | PARTIALLY_ANALYZED | `render.yaml` declares production environment, generated JWT secret, database binding and CORS supplied externally. Actual Render settings, TLS, database network rules, backups, MFA and operator permissions were not inspected. |
| CI-01 | Security scanning detects secrets, code issues and dependency vulnerabilities | PARTIALLY_ANALYZED | `.github/workflows/security-scans.yml` configures Gitleaks, Bandit, Semgrep, pip-audit and npm audit. Several checks are explicitly report-only; workflow run evidence and enforcement behavior must be checked. |
| IR-01 | Incident response, breach assessment and user notification are rehearsed | NOT_ANALYZED | No verified end-to-end incident runbook or exercise evidence was found in the reviewed paths. |
| TEST-01 | Security regression tests cover negative, cross-tenant and privilege-escalation scenarios | PARTIALLY_ANALYZED | Relevant test files exist, including RBAC, auth, rate limit and audit tests. Test execution, coverage mapping, mutation resistance and CI gating are not verified. |

## 4. Mandatory verification rules

1. **No documentation-only pass:** A requirement is not complete because this file describes it.
2. **No test-file-only pass:** A test is not evidence until it has been run successfully against the intended test environment.
3. **No frontend-only authorization:** Every protected object/API request must be checked on the server using user, tenant, resource and action context.
4. **No blanket green status:** Uninspected paths remain PARTIALLY_ANALYZED or NOT_ANALYZED.
5. **No production assumptions:** Provider-managed encryption, backup retention, TLS, IAM, MFA and database roles require provider-side evidence.
6. **No sensitive test data:** Use synthetic accounts and data. Destructive database tests must be restricted to a verified local test database.
7. **No silent risk acceptance:** Any accepted risk must name an owner, rationale, compensating control and review/expiry date.
8. **No automatic fixes during discovery:** First record the finding and reproduce it safely; implement changes in a separate, reviewable patch with regression tests.

## 5. Prioritized audit backlog

### P0 — Verify before enabling broader real-user use

- Complete endpoint-to-role-to-tenant authorization matrix, including submissions, files, documents, exports and AI chat/session access.
- Execute existing authentication, RBAC, organization-isolation and audit tests in a verified isolated test database.
- Review all audit-log producers for secrets, personal data and free-form user content.
- Confirm production database/backup encryption, access roles, network exposure and backup restore controls with provider evidence.
- Review privileged account MFA and administrative access. Add MFA before granting broad production access.
- Define and test a safeguarding-data access model; psychologist access must be case-scoped and explicitly authorized, not school-wide by default.

### P1 — Reduce data-exfiltration and operational risk

- Define a field-level data inventory, classification, purpose, retention and deletion schedule.
- Implement and verify retention/cleanup for chat, learning signals, audit/security logs and backups.
- Add rate limits and anomaly alerts for bulk reads, search, exports and administrative access.
- Review localStorage bearer-token risk and design an HttpOnly/Secure/SameSite session migration with CSRF protection.
- Add immutable/remote audit-log storage and alerting for suspicious access/export patterns.
- Verify incident-response contacts, containment actions, evidence preservation and user communication process.

### P2 — Improve assurance

- Turn high-risk security scans from report-only into policy gates after triage and baseline cleanup.
- Add security regression tests for every confirmed finding and critical authorization boundary.
- Run DAST and authorized penetration tests only in staging with synthetic data.
- Add periodic access reviews, secret rotation drills, backup restore exercises and incident simulations.

## 6. Required evidence record for every control

For each control, maintain:

- Control ID and exact requirement.
- Coverage status: ANALYZED / PARTIALLY_ANALYZED / NOT_ANALYZED.
- Implementation/evidence status: SOURCE_PRESENT / TESTED / RUNTIME_VERIFIED / GAP_CONFIRMED / UNKNOWN.
- Exact files, functions, routes, migrations and test names.
- Test command, timestamp, environment, result and CI run/artifact link (if executed).
- Residual scope limitations and related findings.
- Owner, remediation PR/commit and re-verification date.

## 7. External verification framework

Use **OWASP Application Security Verification Standard (ASVS) 5.0.0** as a technical verification reference, tailoring requirements to the platform's risks. Prioritize architecture/threat modeling, authentication, session management, access control, logging/error handling, data protection, API security and configuration. ASVS alignment is not a certification and does not replace Azerbaijan-specific legal review.

Reference: https://asvs.owasp.org/ (ASVS 5.0.0, published 2025-05-30).

## 8. Current conclusion

This first pass establishes that the repository already contains meaningful security mechanisms: Argon2 password hashing, hashed one-time auth tokens, auth rate-limit buckets, server-side organization/class authorization helpers, audit-log routes, and automated security-scan workflows.

It also establishes material gaps and unknowns: bearer tokens in browser localStorage, no MFA evidenced in the reviewed auth path, no verified production/database/backup controls, incomplete retention and audit-log protection evidence, no demonstrated bulk-export monitoring, and no verified incident-response exercise.

**Overall result: PARTIALLY_ANALYZED.** This is a source-level initial baseline only. It is not a security clearance, production audit, penetration test, or claim that the listed controls are fully effective.
