# Rahat AI Source Claim Guard 001

**Status:** Initial deterministic source-honesty layer

## Behavior

When a generated answer makes an explicit claim about an official curriculum, a named education authority, a textbook, or a coded learning standard, the chat boundary requires at least one verified source to be attached by the retrieval route.

If no verified source is attached, the answer is blocked and replaced with a short explanation that the official claim cannot be confirmed. The quality audit records unsupported_claim and the matched source-claim rule IDs. This is not classified as a child-safety violation.

General explanations without official-source claims remain available and must be described as general knowledge when verified curriculum evidence is absent.

## Limits

This guard is lexical and conservative. It does not prove that an attached source entails every claim in the answer. A future semantic claim-to-evidence verifier must check each material claim against the exact retrieved source and curriculum scope. This guard must not be described as complete curriculum grounding.
