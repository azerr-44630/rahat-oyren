"""Deterministic verification for explicit numeric equalities in tutor answers.

This is a narrow arithmetic guard, not a verifier for prose or curriculum facts.
It evaluates only bounded numeric expressions using an AST allowlist; it never evals code.
"""
from __future__ import annotations

import ast
from dataclasses import dataclass
from fractions import Fraction
import math
import re


_EXPRESSION = r"[-−+]?[0-9][0-9\s.,()+/*×÷−·xX-]{0,80}"
_EQUATION_RE = re.compile(
    rf"(?<![<>=])(?P<left>{_EXPRESSION})\s*=(?!=)\s*(?P<right>{_EXPRESSION})"
)
_MAX_EXPRESSION_LENGTH = 100
_MAX_AST_NODES = 64
_MAX_INTEGER_BITS = 256
_QUESTION_EXPRESSION_RE = re.compile(
    r"(?<![\w.])(?P<expression>[-+−]?[0-9]+(?:[.,][0-9]+)?"
    r"(?:\s*[+\-−×xX*/÷·]\s*[0-9]+(?:[.,][0-9]+)?)+)(?![\w.])"
)
_FINAL_ANSWER_RE = re.compile(
    r"(?:cavab(?:ı)?|nəticə|answer|result)\s*[:：-]?\s*"
    r"([-+]?[0-9]+(?:[.,][0-9]+)?)",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ArithmeticVerificationResult:
    passed: bool
    checked_equations: int
    mismatches: tuple[str, ...]


class _UnsupportedExpression(Exception):
    pass


class _InvalidArithmetic(Exception):
    pass


def _normalize_expression(value: str) -> str:
    expression = value.strip().rstrip(".,;!?")
    expression = (
        expression.replace("×", "*")
        .replace("·", "*")
        .replace("÷", "/")
        .replace("−", "-")
    )
    expression = re.sub(r"(?<=\d),(?=\d)", ".", expression)
    expression = re.sub(r"(?<=\d)\s*[xX]\s*(?=\d)", "*", expression)
    return expression.strip()


def _bounded(value: Fraction) -> Fraction:
    if (
        value.numerator.bit_length() > _MAX_INTEGER_BITS
        or value.denominator.bit_length() > _MAX_INTEGER_BITS
    ):
        raise _InvalidArithmetic("numeric result exceeds verifier bounds")
    return value


def _evaluate_node(node: ast.AST) -> Fraction:
    if isinstance(node, ast.Constant):
        if type(node.value) is int:
            return _bounded(Fraction(node.value))
        if type(node.value) is float and math.isfinite(node.value):
            return _bounded(Fraction(str(node.value)))
        raise _UnsupportedExpression

    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate_node(node.operand)
        return _bounded(value if isinstance(node.op, ast.UAdd) else -value)

    if isinstance(node, ast.BinOp):
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)
        if isinstance(node.op, ast.Add):
            return _bounded(left + right)
        if isinstance(node.op, ast.Sub):
            return _bounded(left - right)
        if isinstance(node.op, ast.Mult):
            return _bounded(left * right)
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise _InvalidArithmetic("division by zero")
            return _bounded(left / right)

    raise _UnsupportedExpression


def _evaluate_numeric_expression(value: str) -> Fraction | None:
    expression = _normalize_expression(value)
    if not expression or len(expression) > _MAX_EXPRESSION_LENGTH:
        return None
    try:
        parsed = ast.parse(expression, mode="eval")
    except (SyntaxError, ValueError):
        return None
    if sum(1 for _ in ast.walk(parsed)) > _MAX_AST_NODES:
        return None
    try:
        return _evaluate_node(parsed.body)
    except _UnsupportedExpression:
        return None


def _arithmetic_signature(value: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Return operand and operator tokens for conservative question matching."""
    normalized = _normalize_expression(value)
    numbers = tuple(
        token.replace(",", ".")
        for token in re.findall(r"[0-9]+(?:[.,][0-9]+)?", normalized)
    )
    operators = tuple(
        "*" if token in {"×", "x", "X", "·"} else
        "/" if token in {"÷"} else
        "-" if token in {"−"} else token
        for token in re.findall(r"[+*/×xX÷·−-]", normalized)
    )
    return tuple(sorted(numbers)), operators


def verify_question_answer_alignment(
    question: str,
    answer: str,
) -> ArithmeticVerificationResult:
    """Detect a numerically valid equation that answers a different question.

    This deliberately matches only equations using the same complete operand
    set as the question. Intermediate steps in a longer calculation remain
    valid and are not required to equal the final answer.
    """
    question_expressions = list(_QUESTION_EXPRESSION_RE.finditer(question))
    if len(question_expressions) != 1:
        return ArithmeticVerificationResult(True, 0, ())

    question_expression = question_expressions[0].group("expression")
    try:
        expected = _evaluate_numeric_expression(question_expression)
    except _InvalidArithmetic:
        return ArithmeticVerificationResult(True, 0, ())
    if expected is None:
        return ArithmeticVerificationResult(True, 0, ())

    question_signature = _arithmetic_signature(question_expression)
    checked = 0
    mismatches: list[str] = []

    for raw_line in answer.splitlines():
        line = re.sub(r"^\\s*\\d+[.)]\\s+", "", raw_line)
        for match in _EQUATION_RE.finditer(line):
            left_text = match.group("left").strip()
            right_text = match.group("right").strip()
            left_signature = _arithmetic_signature(left_text)
            # Only compare a complete question-sized expression. This avoids
            # rejecting legitimate intermediate calculations.
            if left_signature[0] != question_signature[0]:
                continue
            checked += 1
            if left_signature[1] != question_signature[1]:
                mismatches.append(
                    f"question={question_expression} answer={left_text}={right_text}"
                )
                continue
            try:
                left = _evaluate_numeric_expression(left_text)
                right = _evaluate_numeric_expression(right_text)
            except _InvalidArithmetic:
                mismatches.append(
                    f"question={question_expression} answer={left_text}={right_text}"
                )
                continue
            if left is not None and right is not None and (
                left != expected or right != expected
            ):
                mismatches.append(
                    f"question={question_expression} answer={left_text}={right_text}"
                )

    if mismatches:
        return ArithmeticVerificationResult(False, checked, tuple(mismatches))

    if checked == 0:
        final_answer = _FINAL_ANSWER_RE.search(answer)
        if final_answer:
            final_value = _evaluate_numeric_expression(final_answer.group(1))
            if final_value is not None and final_value != expected:
                return ArithmeticVerificationResult(
                    False,
                    1,
                    (f"question={question_expression} answer={final_answer.group(1)}",),
                )
            if final_value is not None:
                return ArithmeticVerificationResult(True, 1, ())

    return ArithmeticVerificationResult(True, checked, ())


def verify_numeric_equalities(answer: str) -> ArithmeticVerificationResult:
    """Check explicit, parseable numeric equations; ignore variables and prose claims."""
    checked = 0
    mismatches: list[str] = []

    for raw_line in answer.splitlines():
        line = re.sub(r"^\s*\d+[.)]\s+", "", raw_line)
        line = re.sub(
            r"^\s*(?:addım|step)\s+\d+\s*[:.)-]\s*",
            "",
            line,
            flags=re.IGNORECASE,
        )
        for match in _EQUATION_RE.finditer(line):
            prefix = line[:match.start("left")]
            if re.search(r"\w+\s*[+*/×÷-]\s*$", prefix, flags=re.UNICODE):
                continue
            left_text = match.group("left").strip()
            right_text = match.group("right").strip()
            try:
                left_value = _evaluate_numeric_expression(left_text)
                right_value = _evaluate_numeric_expression(right_text)
            except _InvalidArithmetic:
                checked += 1
                mismatches.append(f"{left_text} = {right_text}"[:160])
                continue

            if left_value is None or right_value is None:
                continue

            checked += 1
            if left_value != right_value:
                mismatches.append(f"{left_text} = {right_text}"[:160])

    return ArithmeticVerificationResult(
        passed=not mismatches,
        checked_equations=checked,
        mismatches=tuple(mismatches),
    )
