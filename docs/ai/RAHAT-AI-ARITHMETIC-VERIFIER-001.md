# Rahat AI Arithmetic Answer Verifier 001

**Status:** Initial deterministic guard  
**Scope:** Explicit numeric equalities in generated tutor answers

## What it verifies

The verifier parses bounded numeric expressions containing integers, decimals, fractions, parentheses, addition, subtraction, multiplication, and division. It supports common Azerbaijani mathematical symbols (×, ÷, ·) and decimal commas. Expressions are evaluated with exact rational arithmetic using a restricted Python AST allowlist.

If a parseable equality is incorrect, Rahat AI does not show the generated answer. It returns a safe explanation that the calculation could not be accepted, marks the route as blocked, and records unsupported_claim plus arithmetic_verification_failed in the quality audit. This is not classified as a child-safety violation.

## Security

- No dynamic evaluation, command execution, imports, function calls, names, or attribute access are evaluated.
- Expression length, AST node count, and integer size are bounded.
- Division by zero and oversized arithmetic fail closed.

## Known limitations

This is deliberately a narrow first layer. It does not verify prose claims, scientific facts, geometry proofs, curriculum alignment, units, or symbolic algebra. Equations that cannot be parsed by the allowlist are ignored rather than treated as verified. The system must not describe this guard as a complete answer verifier.

Next verifier layers require reviewed test sets and must be built separately for curriculum alignment, source grounding, and subject-specific reasoning.
