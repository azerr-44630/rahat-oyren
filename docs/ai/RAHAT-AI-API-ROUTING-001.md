# Rahat AI API Routing and Feedback v1

## Local inference opt-in

Local inference is disabled by default. The existing provider-backed teaching path remains the default until a verified corpus, tokenizer, checkpoint, moderation provider, and calibrated answer validator are configured.

Optional runtime dependencies:

    python -m pip install -r backend/requirements-ai.txt

Environment variables:

- `RAHAT_AI_LOCAL_ENABLED=false` — leave false until the complete local runtime is installed and validated.
- `RAHAT_AI_VERIFIED_CORPUS_PATH` — verified-only JSONL export.
- `RAHAT_AI_TOKENIZER_PATH` — tokenizer JSON created from that exact export.
- `RAHAT_AI_MODEL_DIR` — directory containing checkpoint and model manifest.
- `RAHAT_AI_LOCAL_EXACT_MATCH_LR` — explicit likelihood ratio calibrated on held-out, teacher-reviewed examples. There is intentionally no default.
- `RAHAT_AI_LOCAL_SUPPORTED_THRESHOLD=0.95`
- `RAHAT_AI_LOCAL_REFUTED_THRESHOLD=0.05`
- `RAHAT_AI_LOCAL_PRIOR=0.5`
- `RAHAT_AI_LOCAL_MAX_NEW_TOKENS=96`
- `RAHAT_AI_LOCAL_TOP_K=3`
- `RAHAT_AI_LOCAL_DEVICE=cpu` (also accepts `cuda` or `auto`).

Enabling local inference requires the OpenAI API key because the current implementation uses the existing moderation service and provider fallback. Configuration validation rejects missing artifact paths or an uncalibrated likelihood ratio. The likelihood ratio must come from a held-out calibration report; it must not be copied from example values in tests.

## Verified school-class grade context

The learner may send an optional `class_id` with a chat request. The backend resolves it through the authenticated learner's school/class membership and reads the teacher-managed `grade_level` from the class record. The client cannot submit an authoritative grade number directly. The request also carries a subject code (the current pilot uses `az-math`) and an explicit answer language (`az`, `ru` or `en`; Azerbaijani is the default).

- If the learner has no selected class, the prompt receives no verified grade and must not claim grade-specific curriculum alignment.
- If the selected class has no grade level, the explanation remains general.
- The learner's class selector is locked once a class is selected and the conversation has started; a new conversation is required before changing classes, so one dialogue does not silently switch grade context.
- The answer-language selector is also locked after the first turn to keep one dialogue language-consistent.
- The UI labels provider fallback answers as general explanations when no verified Rahat Öyrən source was used, and displays curriculum/source metadata for verified local evidence.
- The response includes the server-resolved `grade_level`; source metadata may also include the grade of each retrieved evidence record.

For local RAG, a grade-scoped request retrieves only records whose `curriculum_ref.grade_level`, `curriculum_ref.subject_code`, and top-level `language` exactly match the server-resolved grade, requested subject and answer language, in addition to the exact `topic_id` filter. Records without matching grade, subject, language or curriculum-verification metadata are excluded. The grade value must be an integer from 1 to 11; malformed metadata is rejected by corpus validation. Example metadata shape:

    "curriculum_ref": {
      "grade_level": 5,
      "subject_code": "az-math",
      "standard_code": "5-1.3.3",
      "source_reference": "official curriculum source URL",
      "source_revision": "ARTI-2024-02-22",
      "status": "verified",
      "reviewed_by": "curriculum reviewer",
      "reviewed_at": "2026-12-28T12:00:00+04:00"
    }

A curriculum mapping defaults to `hold` unless it carries `status: verified`. Verified mappings require a grade, subject, standard code, official source reference, source revision, reviewer and timezone-aware review timestamp. A class grade by itself does not verify a curriculum standard. Hold/excluded/incomplete mappings are not used as grade-scoped local evidence.

## Multi-turn conversation context

The chat request accepts up to eight recent turns. If the learner supplies an existing server-side session ID, the backend ignores browser-supplied history and reconstructs context from that learner-owned session. Without a session ID, the bounded recent turns are request-scoped input.

The provider adapter preserves learner and tutor turns in chronological order but serializes them as explicitly untrusted user context. Client-supplied tutor text is never replayed as a trusted provider `assistant` message, so a forged browser turn cannot impersonate the model. The transcript and current learner message are moderated before generation. The local candidate model currently accepts one question rather than a dialogue; when prior tutor and learner turns exist, routing uses the contextual provider path instead of answering from an isolated short reply.

Persistent chat sessions are opt-in. The learner must explicitly confirm persistent storage before creating one. Sessions are learner-owned, bounded, and expire after 30 days of inactivity. Provider-side conversation storage remains disabled with `store=False`.

## Chat response metadata

`POST /api/v1/ai/chat` returns:

- `request_id`: ID of the persisted quality/audit record;
- `route`: `local`, `fallback`, or `blocked`;
- `posterior`: probability-engine posterior when a local candidate was evaluated;
- `sources`: source IDs, optional source reference, license and human-review provenance for evidence used by a locally routed answer;
- `fallback_reason`: machine-readable reason when local output was not used;
- `context_messages`: the bounded prior turns actually used by the backend for this answer. The client uses this exact context when the learner explicitly requests teacher review.

BM25 retrieval scores are relevance values and are not probabilities. A retrieval score is never accepted as answer confidence.

Local RAG retrieval also applies an exact, case-insensitive `topic_id` scope before ranking. A matching keyword from another topic is not enough to enter the evidence set. If no verified record exists for the requested topic, local routing abstains and uses the provider fallback; it does not borrow evidence from a neighboring topic.

## Learner feedback and teacher review

`POST /api/v1/ai/chat/feedback` accepts a `request_id` and one rating: `correct`, `incorrect`, or `unclear`. The endpoint verifies that the request belongs to the authenticated learner and accepts only one feedback submission per answer.

Private feedback stores rating and audit metadata plus keyed HMAC digests of the question, answer and bounded context. It does not store the raw dialogue text. Incorrect or unclear feedback marks the associated knowledge claim as disputed; positive feedback does not automatically promote a claim to verified or active.

For incorrect or unclear feedback, the learner may explicitly choose to share one exact question/answer/context snapshot with a selected school. Before creating a case, the API verifies the submitted snapshot against the HMACs recorded when the AI answer was generated and rejects obvious email/phone contact details. Only the selected school's active teacher, director or deputy may list and resolve its cases. Platform administrator role alone does not grant access to this queue.

A shared case:
- stores the question, answer, up to eight prior turns, optional learner comment, rating, school, consent timestamp and review result;
- expires 30 days after consent and is included in the retention cleanup;
- may be withdrawn by the learner while it is still pending;
- supports teacher outcomes `confirmed`, `refuted` and `needs_correction`;
- is an audit/review signal only and is never automatically copied into a training corpus or model weights.

### Guardian-consent deployment gate

Teacher sharing is disabled by default:

- `RAHAT_AI_TEACHER_REVIEW_ENABLED=false`
- `GET /api/v1/ai/teacher-review/availability` reports whether the server-side feature flag is enabled to the authenticated student UI.
- The API rejects teacher-sharing requests while the flag is false; hiding the control in the browser is not the security boundary.
- Do not enable the flag until legal review, a verified parent/guardian consent process for minors, and the school's sharing policy are implemented and approved. A learner's checkbox is not proof of guardian consent.

## Operational boundary

The provider-backed tutor and the small local model are separate parts of the system. The local model remains disabled until the verified corpus, tokenizer, checkpoint and held-out calibration requirements are met. Teacher review outcomes do not train the model. Any later training export must pass the independent rights, provenance, teacher-review and curriculum checks.


## Local moderation dependency — explicit safety boundary

The current local route is **not independent of the external moderation provider**. Before local candidate generation, `routing.py` creates the provider client and moderates learner-controlled input/context. After generation, it moderates the candidate through the same provider before applying the basic phrase guard and evidence validation.

If external moderation is unavailable, the local candidate is not served; routing attempts the normal provider-backed tutor path. If all configured providers are unavailable, the request fails and the learner cannot continue that turn. This is a deliberate fail-closed behavior, not offline continuity.

The local `check_message` function is a phrase-based guard only. It does not provide semantic moderation, prompt-injection detection, or equivalent coverage to a trained moderation system. It must never be used alone to authorize local model output.

Local-model independence is therefore **not supported today**. It requires either a separately reviewed local moderation implementation with versioned model/policy provenance and adversarial evaluation, or an explicit product decision to keep local generation unavailable whenever external moderation is unavailable. See [Issue #130](https://github.com/azerr-44630/rahat-oyren/issues/130).


## P0 code checkpoint — local moderation and provider budgets

The current implementation now distinguishes two moderation gates on the local RAG path:

1. **Input gate:** learner message, bounded learner history and untrusted learning context are moderated before local inference.
2. **Output gate:** the generated local candidate is moderated separately before evidence validation and serving.

If input moderation is unavailable, the system may attempt the normal provider route, which performs its own input/output moderation. If that route is also unavailable, a deterministic `route=blocked` response is returned with `moderation_mode:fail_closed` and a teacher referral. If output moderation for a local candidate is unavailable, the candidate is discarded and the same fail-closed response is returned. The candidate is never served on an unknown moderation result.

A successful local candidate carries `moderation_mode:provider_verified`. The existing phrase-only `check_message` is an additional basic guard, not the moderator. There is no `degraded_local_moderation` mode in this implementation.

Provider fallback now applies one total deadline across each provider's input moderation, generation and output moderation calls. Each provider attempt is bounded by the smaller of its per-provider budget and the remaining total budget. SDK automatic retries are disabled; failover to the next configured provider is the explicit retry path. A process-local tenant/provider circuit breaker supports closed/open/half-open with one probe and ignores non-retryable client errors.

**Important remaining limitations:** circuit state is not shared across workers or instances; local inference and the local route's first moderation call are not yet covered by one request-wide deadline; quota refund is not idempotent per request; no live secondary-provider contract test or full timeout/circuit/quota/audit integration test has passed. These are release blockers tracked in Issues #130 and #131.


## Request-idempotent quota accounting

The chat endpoint accepts the optional `Idempotency-Key` header (1–128 characters). The frontend supplies a stable key when the learner retries the same message within the active component session. The database uniqueness boundary is `(learner_id, idempotency_key)`; the internal `request_id` remains the response/quality-record identifier.

A reservation is created before provider execution. The ledger and UTC daily aggregate counter are changed in the same database transaction. The aggregate counter is incremented only if it is below the configured daily limit. Duplicate keys return HTTP 409 with the existing request ID/state and do not invoke a provider again.

State transitions are conditional:
- `reserved → committed` after a provider answer has been generated and recorded.
- `reserved → refunded` for provider/configuration/safety failure paths.
- A terminal state cannot be transitioned again. Refund decrements the aggregate counter in the same transaction and floors it at zero.

PostgreSQL transactions use `lock_timeout=1500ms` and `statement_timeout=5000ms` for quota operations.

**User-visible limitation:** a duplicate request currently returns HTTP 409 rather than replaying the original answer. If the provider succeeded but the HTTP response was lost, a learner may not see the answer even though the provider was called and quota committed. The ledger deliberately does not persist answer text. A privacy-compatible recovery design remains required.

**Operational limitations:** a process crash can leave a reservation in `reserved` until the UTC day changes; no lease/reaper exists yet. Idempotency keys are not currently expired or partitioned, so ledger retention and growth need a policy. The frontend stores the key plus a SHA-256 message/topic fingerprint (not message text) in sessionStorage when Web Crypto and storage are available; fallback protection is limited to the mounted component. PostgreSQL race tests exercise 40 concurrent reservations, same-key races, commit/refund races and lock timeout; these tests are release evidence only after final CI passes.


### Latest verification evidence — 2026-12-30

Final tested commit `5628724da5fbaa8b12c6c23866ed375268ce607d` passed:
- 399 backend tests on each Python 3.11, 3.12 and 3.13 (10 warnings per run).
- Frontend Node 22 build.
- Tokenizer tooling tests.
- PostgreSQL backup/restore smoke test.
- Security scans and Compose configuration.

The first CI attempts exposed test maintenance gaps (old quota mocks) and an invalid local-moderation test fixture (a plain object was passed where a LearningMemory instance is required). Those were corrected, then the final commit passed. The 399-test result is branch-specific and must not be conflated with the earlier 512-test result from another commit/branch.

No production migration/deployment, live secondary-provider contract test, or real learner pilot is claimed.
