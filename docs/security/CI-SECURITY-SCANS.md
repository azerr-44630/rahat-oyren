# Rahat Öyrən CI Security Scans

## Scope

The Security Scans workflow provides repository-level, read-only checks:

- Bandit over `backend/app`.
- Semgrep Python rules over `backend/app`.
- pip-audit over the declared `backend/requirements.txt` dependency set.
- npm audit over the locked `frontend/package-lock.json` dependency tree.
- Gitleaks over the checked-out Git history.
- Dependabot proposals for backend pip packages, frontend npm packages, and GitHub Actions.

The workflow does not run DAST against a live deployment, access production databases, execute application source as a scan target, deploy changes, or auto-fix findings.

## Initial rollout

Bandit, Semgrep, pip-audit, and npm audit are report-only during baseline collection. Findings must be triaged before selected high-confidence rules become blocking checks. Gitleaks remains a failing check if a secret pattern is detected.

Reports are uploaded as workflow artifacts for 14 days. Do not copy credential values into PR comments or issue descriptions. If a real credential is confirmed exposed, rotate it through the secret owner and invalidate affected sessions/tokens as appropriate.

## Limitations

- Gitleaks scans the Git history available to the runner; it does not inspect GitHub server-side reflogs, external forks, or deployment secret stores.
- pip-audit covers packages declared in `backend/requirements.txt`; the repository does not currently commit a fully resolved Python lockfile, so resolved versions may change over time.
- Static analysis produces review signals, not proof of exploitability.
- DAST, authenticated API tests, LLM red teaming, PostgreSQL privilege audit, and production infrastructure review remain separate stages.

## Release gate progression

1. Collect reports and validate findings.
2. Create a documented baseline and suppress only proven false positives with narrow rationale.
3. Add a Python lockfile and pin GitHub Actions to verified commit SHAs.
4. Promote high-confidence rules and dependency thresholds to blocking CI.
5. Run DAST only in an explicitly authorized staging environment with synthetic accounts and data.


See [the initial security baseline and manual review](BASELINE_2026-12-14.md) for the first Bandit, Semgrep, pip-audit, npm audit, and Gitleaks results.
