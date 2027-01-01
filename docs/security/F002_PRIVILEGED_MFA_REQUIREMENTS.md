# F-002: Mandatory MFA for Platform Admins and School Leadership

**Review date:** 2027-01-01  
**Reviewed source:** `main` at `6dc2d3e87fc2aed53d41c439d9617b8426b5836c`  
**Status:** OPEN / HIGH — implementation required before real-user access.  
**Current implementation:** No MFA enrollment, challenge, TOTP, recovery-code or MFA enforcement flow was found in the reviewed authentication routes, user model or auth dependency.

## 1. Scope and protected identities

MFA must be mandatory for:

1. Every account with platform role `admin`.
2. Every `teacher` account with an active, non-ended organization membership whose role is `director` or `deputy`.

The current account model has only `admin`, `teacher` and `student` roles. Director/deputy are organization-membership roles, not account roles. The policy must therefore be derived from live membership data, not from a client-supplied role or stale JWT claim.

The policy must apply to all privileged operations, including when a normal teacher is promoted to director/deputy while already signed in. A previously issued non-MFA token must not become privileged merely because the database membership changed.

## 2. Recommended factor and recovery model

Use **TOTP authenticator-app MFA** (RFC 6238) as the primary factor.

- Six-digit time-based code, 30-second step, SHA-1 HMAC as specified by the common TOTP interoperability profile, with a narrow clock-skew window (current step ±1).
- Do not use email-only OTP or SMS as the primary MFA factor for administrators and school leadership.
- Generate at least 10 one-time recovery codes during enrollment. Display them once, never store plaintext, store only a strong one-way digest, and atomically mark a code consumed on successful use.
- Require the password plus a current TOTP code to replace or rotate recovery codes.
- Do not provide an unauthenticated self-service MFA disable path for privileged accounts. Lost-device recovery must be an audited support/admin process with identity verification and session revocation.

## 3. Enrollment and login state machine

### First privileged login (MFA not yet enrolled)

1. Verify password, active account and verified email as today.
2. Do not issue a normal access token.
3. Issue a short-lived, one-time, purpose-bound enrollment token with no access to application routes.
4. Allow only MFA enrollment operations with this token.
5. Generate a random TOTP secret; encrypt it at rest with a dedicated application encryption key (not the JWT signing key).
6. Return the secret/otpauth URI once; require a valid TOTP code to confirm enrollment.
7. On confirmation, enable MFA, clear the pending secret, invalidate all pre-enrollment sessions by incrementing `auth_version`, generate recovery codes, audit the enrollment, and issue the first MFA-verified access token.

### Subsequent privileged login (MFA already enrolled)

1. Verify password.
2. Return a short-lived, purpose-bound MFA challenge token; do not issue the normal access token yet.
3. Require a valid TOTP or unused recovery code.
4. Consume the challenge/recovery code atomically and issue an access token explicitly marked MFA-verified.
5. Rate-limit challenge attempts by account and globally; avoid leaking whether an account has MFA enabled.

### Authorization enforcement

- The authentication dependency must re-evaluate the user's current privileged status from the database.
- If the user is privileged and MFA is required, reject a token unless MFA is enabled and the token carries a valid MFA-verified claim.
- Challenge/enrollment tokens must never be accepted by normal `get_current_user` or any business route.
- Promotion to director/deputy must invalidate or render insufficient any token issued before MFA verification.
- Demotion/removal of privileged membership must take effect on the next authorization check.
- Enforce MFA at login and authorization, not only by hiding privileged UI controls.

## 4. Data model and cryptographic requirements

Proposed schema changes:

- `users.mfa_enabled` boolean, default false.
- `users.mfa_secret_encrypted` nullable encrypted TOTP secret.
- `users.mfa_pending_secret_encrypted` nullable encrypted enrollment secret.
- A dedicated recovery-code table containing user ID, one-way code digest, creation time and consumed time; unique constraint per user/digest.
- Extend the purpose allowlist for short-lived enrollment and challenge tokens, or use an equivalent persistent one-time challenge store.

Key handling:

- Add a dedicated high-entropy `MFA_ENCRYPTION_KEY` secret to production deployment configuration.
- Never derive the encryption key from a user password or expose it in source control, logs, API responses or client bundles.
- Production must fail closed if MFA enforcement is enabled but the encryption key is missing or invalid.
- Document key backup/rotation and recovery procedures before enabling MFA for real users.

## 5. API contract (proposed)

- `POST /api/v1/auth/mfa/enroll` — enrollment-token only; returns one-time secret and otpauth URI.
- `POST /api/v1/auth/mfa/enable` — enrollment-token plus TOTP; enables MFA, returns one-time recovery codes and first access token.
- `POST /api/v1/auth/mfa/verify` — challenge-token plus TOTP or recovery code; returns access token.
- `POST /api/v1/auth/mfa/recovery-codes/rotate` — authenticated MFA-verified session plus password and current TOTP; returns new one-time recovery codes.

Login response must be a discriminated response: normal access token for non-privileged users, MFA challenge for enrolled privileged users, or enrollment-required response for privileged users without enrollment. The frontend must handle all three states without storing challenge/enrollment tokens as access tokens.

No public endpoint may return an encrypted/plaintext TOTP secret after enrollment confirmation.

## 6. Required regression and abuse tests

### Enrollment

- Admin and active director/deputy are forced into enrollment before receiving application access.
- Student and ordinary teacher do not receive an MFA enrollment challenge unless policy is deliberately expanded.
- Enrollment token cannot call `/users/me`, organization, class, audit, AI review or other business routes.
- Invalid, expired, replayed and cross-user enrollment tokens are rejected.
- Invalid TOTP, clock-skew boundary and repeated-code attempts are tested.
- TOTP secret is encrypted at rest; plaintext secret never appears in DB, logs or audit details.
- Enrollment confirmation increments `auth_version` and invalidates prior sessions.

### Login and authorization

- Password alone never yields a privileged access token.
- Correct TOTP yields an access token with an MFA-verified claim.
- Invalid/expired/replayed challenge token is rejected.
- Recovery code works once and then fails on replay.
- A normal teacher token is rejected for director/deputy routes immediately after promotion until MFA is completed.
- A removed/demoted leader loses privileged access without waiting for token expiry.
- Admin routes reject old pre-MFA tokens after rollout.
- Rate limits prevent online guessing without creating account-lockout denial of service.

### Recovery and operations

- Recovery-code rotation requires current MFA and password.
- Recovery-code hashes are never returned or logged.
- Lost authenticator recovery is auditable, revokes existing sessions, and requires independent identity verification.
- Key missing/corrupt behavior is fail-closed for privileged accounts.
- Frontend login/enrollment/challenge flows work in supported mobile and desktop browsers.
- Database migration upgrade, downgrade, fresh install and metadata parity are tested.

## 7. Rollout gate

Do not open production registration or privileged school-management access to real users until all of the following are true:

- MFA implementation and migration are merged.
- Production encryption key is configured and backed up securely.
- Existing admin and director/deputy sessions are invalidated or forced through enrollment.
- Browser-level enrollment, login, recovery and logout tests pass.
- CI, migration and security checks pass.
- At least one tested recovery procedure exists for a locked-out platform admin.
- Monitoring and audit events are active without logging secrets or OTP values.

## 8. Implementation boundary

This document is the design/acceptance contract only. It does not implement MFA, change login responses, add database columns, or enable production enforcement. F-002 remains OPEN / HIGH until a separate implementation PR satisfies the complete test matrix above. Do not represent this document as an implemented security control.
