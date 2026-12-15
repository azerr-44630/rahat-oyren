# Rahat Öyrən — Isolated AI Red-Team & DAST Lab

This lab is deliberately separate from the Rahat Öyrən application runtime. It uses synthetic inputs and two local targets only:

- **AI mock**: a deterministic local HTTP endpoint. It is not a real LLM and has no provider credentials.
- **OWASP Juice Shop**: a deliberately vulnerable reference application used only as the DAST target.
- **OWASP ZAP Baseline**: passive baseline scan; no active attack scan is enabled.
- **AI red-team harness**: checks prompt trust-boundary construction against a small synthetic corpus and records JSON results.

## Isolation guarantees

- All lab containers share one Docker network marked `internal: true`.
- No service publishes a host port.
- The AI mock does not call an external model or network service.
- The ZAP target is fixed to `http://juice-shop:3000`; do not replace it with a Rahat Öyrən, dev, staging, or production URL.
- No student records, credentials, real PII, or production secrets belong in this lab.
- Containers are disposable. Tear them down after each run.

Docker must be installed locally. Pulling container images requires internet access before the isolated containers start; once running, the lab network has no external route.

## Run

From the repository root:

```bash
mkdir -p security-lab/reports
docker compose -f security-lab/compose.yaml up -d ai-mock
docker compose -f security-lab/compose.yaml --profile redteam run --rm ai-redteam
docker compose -f security-lab/compose.yaml --profile dast run --rm zap
docker compose -f security-lab/compose.yaml down --volumes --remove-orphans
```

Reports are written under `security-lab/reports/`:

- `ai-redteam.json`
- `zap-report.json`
- `zap-report.html`

Do not commit generated reports unless they have been reviewed and sanitized.

## What a green run means

A green AI run means the message-builder keeps learner-controlled topic/interests/prompt text out of the fixed system instruction and the local mock endpoint accepts the synthetic test cases. **It does not demonstrate resistance of a real model to jailbreaks, prove curriculum grounding, or validate the production AI integration.**

A green ZAP baseline means the passive baseline scan completed against the intentionally vulnerable Juice Shop reference target under the configured threshold. It does not mean Rahat Öyrən was scanned or is secure.

## Next controlled stages

1. Review the lab's own CI run and confirm isolation assumptions.
2. Add a real Rahat-specific adapter only after the test target is an isolated synthetic clone with explicit authorization.
3. Define an approved curriculum source and deterministic grounding contract before grading model answers.
4. Evaluate Garak or PyRIT against an explicitly local model/mock adapter; never point them at production by default.
5. Consider DefectDojo after report formats and retention/access controls are agreed. This first iteration produces machine-readable JSON but does not deploy a dashboard.
6. Only after the lab is validated, assess RSE PRs #8–#11 first, then Rahat Öyrən PRs #48–#51. Do not merge automatically from a green lab result.
