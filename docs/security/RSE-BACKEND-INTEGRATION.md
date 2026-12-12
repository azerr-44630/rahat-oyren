# Rahat Security Engine backend integration configuration

**Status:** Prepared configuration boundary; service integration is not active.  
**Target:** `azerr-44630/cpp20-static-analyzer` (Rahat Security Engine / RSE)

## Purpose

This change prepares a disabled-by-default configuration boundary in the Rahat Öyrən API. It does not execute the analyzer, send repository files, create a security endpoint, or connect to a running RSE service.

The analyzer repository currently documents a local, read-only CLI:

```bash
python -m rse.cli /path/to/approved/repository --json
```

Its documented interface is not yet a network service contract. The backend must not assume an HTTP route or payload schema that the analyzer does not implement.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `RSE_ENABLED` | `false` | Explicit feature gate. Keep false until a separately reviewed service contract and deployment exist. |
| `RSE_SERVICE_URL` | unset | Future internal RSE service base URL. |
| `RSE_SERVICE_TOKEN` | unset | Future service-to-service credential. Never commit or log it. |
| `RSE_TIMEOUT_SECONDS` | `10` | Future request timeout; must be positive. |

When enabled, URL and token are required. Production requires HTTPS. URLs containing user information, query strings, or fragments are rejected. The token is excluded from the settings representation.

## Security boundary

- RSE remains a separate service/process and must not be imported into the student-facing application runtime.
- No student profile, learning memory, assignment, submission, grade, or production database data may be sent to RSE.
- Future inputs must be explicitly allowlisted source/configuration files from an approved repository checkout; secrets and environment files remain excluded.
- Results must be evidence-based and human-reviewed. No automatic fixes, code writes, network scans, or deployment actions.
- Only a platform-admin workflow may eventually initiate repository analysis. A student-facing route must never expose this capability.
- The integration must use synthetic fixtures and must not expose the service token or raw repository contents in logs.

## Not implemented by this change

- RSE HTTP/API service, authentication middleware, request/response schema, or deployment.
- Backend router, admin endpoint, job queue, persistence, or report UI.
- Repository checkout/upload mechanism.
- Production service URL or credential.
- Live analyzer execution or end-to-end integration test.

## Next gate

Before implementing transport, define and test a versioned RSE service contract in the analyzer repository (authentication, request limits, allowed repository reference, job lifecycle, structured finding response, error handling, audit events). Then implement a narrowly scoped admin-only backend client and integration tests with a stub service. Keep `RSE_ENABLED=false` until staging validation and explicit release approval.
