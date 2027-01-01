# Provider-scoped moderation

## Decision

Moderation belongs to the generation provider by default. OpenAI generation uses
`OpenAIModerationAdapter` and the `omni-moderation-latest` model by default.
This keeps the existing OpenAI protection in place; it does not make OpenAI
moderation a global dependency for every model.

Every future provider integration must explicitly supply its own
`ModerationAdapter` to its generation path:

- OpenAI generation: OpenAI moderation adapter (default).
- Gemini generation: Gemini's own safety/moderation adapter.
- DeepSeek generation: a DeepSeek-compatible safety adapter selected for that
  integration.
- A provider must not silently call another provider's moderation API as a
  fallback. Missing or unavailable moderation for that provider is a
  fail-closed provider error, not permission to borrow another provider's
  moderation service.

## Shared Rahat AI policy

Provider-owned moderation supplements, but does not replace, Rahat AI's
provider-independent policy checks. The common policy layer remains responsible
for platform rules, child-safety escalation, privacy boundaries, and the final
student-facing response decision.

Provider-specific moderation semantics and availability must not leak across
providers. A Gemini moderation outage must not block an OpenAI answer, and an
OpenAI moderation outage must not block a Gemini or future DeepSeek answer.

## Implementation contract

`ModerationAdapter` is defined in
`backend/app/services/rahat_ai/moderation.py`. Implementations expose:

- `provider`: stable provider identifier.
- `flags(text)`: one decision per supplied non-empty input.
- `is_flagged(text)`: aggregate decision for generated output.

The OpenAI adapter is selected by default only inside the OpenAI generation
adapter. `get_moderation_adapter(provider, adapters)` resolves an exact provider
key and rejects missing or mismatched adapters. A future Gemini or DeepSeek
generation adapter must register and select its own implementation; there is
no fallback to the OpenAI or Gemini entry.

The current local-inference route continues to use its explicitly configured
OpenAI moderation client until a separately reviewed local moderation
implementation is available. This is a deliberate existing local-route
dependency, not a cross-provider fallback for Gemini or DeepSeek.

## Failure handling

A moderation exception, malformed result, or missing per-input decision must
not be interpreted as `not flagged`. The generation path must fail closed and
must not return an unchecked answer. Provider fallback may select another
generation provider only when that provider can run its own configured safety
adapter and the common Rahat AI policy layer.
