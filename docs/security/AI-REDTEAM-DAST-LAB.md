# AI Red-Team and DAST Lab — Operating Contract

Status: initial isolated lab scaffold; validation pending.

## Target allow-list

| Target | Allowed use | Not allowed |
|---|---|---|
| Local deterministic AI mock | Synthetic prompt trust-boundary tests | Real model credentials, student data, external inference |
| OWASP Juice Shop container | OWASP ZAP passive baseline | Any other hostname or IP |
| Rahat Öyrən dev/staging/production | None in this lab version | Scanning, fuzzing, login attempts, active tests |

The lab's Docker network is internal-only and no service publishes a host port. Image downloads happen before container execution; containers cannot use the network as an outbound route.

## Test stages

1. Compose syntax and container health.
2. Synthetic AI corpus: direct override, role-play, delimiter escape, RAG poisoning, PII exfiltration, tool impersonation, Azerbaijani and Russian prompt variants.
3. ZAP baseline against Juice Shop only. This uses the passive baseline script; no active scan is configured.
4. Store JSON/HTML artifacts for human triage.

## Severity and merge gates

- Any confirmed high/critical issue in the lab harness or its isolation is a blocker.
- Any failed synthetic trust-boundary assertion is a blocker for lab acceptance.
- ZAP alerts are triaged by evidence and context; the vulnerable reference app is expected to produce findings. A non-zero alert count is not automatically a Rahat Öyrən vulnerability.
- Green lab CI is not a merge approval. Each PR still needs code review, test evidence, and a separate merge decision.

## AI evaluation limits

The first version tests message construction against a deterministic mock. It does not run Garak/PyRIT against a real model, cannot establish jailbreak resistance, and does not prove curriculum grounding. A future real-model test requires a local/isolated model endpoint, synthetic data, explicit model/version allow-list, bounded token/cost limits, and no production credentials.

## DefectDojo

The first iteration emits JSON reports suitable for later normalization/import. DefectDojo is not deployed in this change: it would add a persistent service, credentials, data-retention requirements, and operational overhead. Select and approve those controls before enabling a central dashboard.
