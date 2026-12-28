# Rahat AI API Routing and Feedback v1

## Local inference opt-in

Local inference is disabled by default. The existing OpenAI chat path remains
the default until a verified corpus, tokenizer, checkpoint, moderation provider
and calibrated answer validator are configured.

Optional runtime dependencies:

    python -m pip install -r backend/requirements-ai.txt

Environment variables:

- `RAHAT_AI_LOCAL_ENABLED=false` — leave false until the complete local runtime
  is installed and validated.
- `RAHAT_AI_VERIFIED_CORPUS_PATH` — verified-only JSONL export.
- `RAHAT_AI_TOKENIZER_PATH` — tokenizer JSON created from that exact export.
- `RAHAT_AI_MODEL_DIR` — directory containing checkpoint and model manifest.
- `RAHAT_AI_LOCAL_EXACT_MATCH_LR` — explicit likelihood ratio calibrated on
  held-out, teacher-reviewed examples. There is intentionally no default.
- `RAHAT_AI_LOCAL_SUPPORTED_THRESHOLD=0.95`
- `RAHAT_AI_LOCAL_REFUTED_THRESHOLD=0.05`
- `RAHAT_AI_LOCAL_PRIOR=0.5`
- `RAHAT_AI_LOCAL_MAX_NEW_TOKENS=96`
- `RAHAT_AI_LOCAL_TOP_K=3`
- `RAHAT_AI_LOCAL_DEVICE=cpu` (also accepts `cuda` or `auto`).

Enabling local inference requires the OpenAI API key because the current
implementation uses the existing moderation service and provider fallback.
Configuration validation rejects missing artifact paths or an uncalibrated
likelihood ratio. The LR must come from a held-out calibration report; it must
not be copied from the example values in tests.

## Multi-turn conversation context

The chat UI sends the recent bounded dialogue with each request. The provider
adapter now preserves both learner and tutor turns in chronological order so a
short learner reply (for example, "12") remains connected to the tutor's prior
question ("3 × 4 neçədir?").

Browser-supplied history is untrusted. It is serialized into a clearly labelled
user-context transcript and is never replayed as a provider `assistant` role,
so client-side content cannot impersonate trusted model output. The transcript
is moderated before generation. The current local candidate model accepts one
question rather than a dialogue; when prior tutor turns exist, routing uses the
contextual provider fallback instead of generating from an isolated short reply.

Conversation text remains request-scoped and is not persisted in the application
database. Provider storage remains disabled with `store=False`.

## Chat response metadata

`POST /api/v1/ai/chat` now returns:
- `request_id`: ID of the persisted quality/audit record;
- `route`: `local`, `fallback`, or `blocked`;
- `posterior`: probability-engine posterior when a local candidate was evaluated;
- `sources`: record/source IDs, optional source reference, license and human
  review provenance for evidence used by a locally routed answer;
- `fallback_reason`: a machine-readable reason when local output was not used.

BM25 retrieval scores remain relevance values and are not returned as
probabilities.

## Feedback review queue

`POST /api/v1/ai/chat/feedback` accepts a `request_id` and one rating:
`correct`, `incorrect`, or `unclear`.

The endpoint:
- verifies that the request belongs to the authenticated learner;
- accepts one feedback submission per answer;
- records `feedback_pending_review`, rating and timestamp in the existing
  `RahatAIQualityRecord.event_codes`;
- marks the associated knowledge claim `disputed` when the learner reports
  `incorrect` or `unclear`; positive feedback does not automatically promote
  a claim to verified/active;
- rejects blocked responses and duplicate feedback.

The feedback record is a review signal only. It is not copied into a corpus,
does not change model weights, and cannot become training data without a
separate human review and source/license approval. No raw learner prompt or
model answer is stored in this feedback marker.

## Operational boundary

This API step wires the route metadata and feedback marker. It does not claim
that a production Rahat AI checkpoint has been trained. Real local serving must
wait for source-cleared, teacher-reviewed Azerbaijani teaching data and a
calibration report. Until then, local routing stays disabled and the existing
provider fallback remains active.
