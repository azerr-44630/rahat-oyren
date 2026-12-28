"""Deterministic, conservative answer checking for supported question types.

This module is deliberately independent of HTTP, persistence, and AI providers.
Ambiguous inputs or malformed answer keys are routed to teacher review rather
than guessed.
"""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import Enum
import math
import re
import unicodedata
from typing import Any


class CheckStatus(str, Enum):
    CORRECT = "correct"
    INCORRECT = "incorrect"
    MANUAL_REVIEW = "manual_review"


@dataclass(frozen=True)
class AnswerCheckResult:
    status: CheckStatus
    reason_code: str


_NUMBER_WITH_OPTIONAL_UNIT = re.compile(
    r"^([+-]?(?:[0-9]+(?:[.,][0-9]+)?|[.,][0-9]+))(?:\s+(.+))?$"
)
_TRUE_VALUES = {"true", "doğru", "düzdür"}
_FALSE_VALUES = {"false", "səhv", "yanlış"}


def _result(status: CheckStatus, reason: str) -> AnswerCheckResult:
    return AnswerCheckResult(status=status, reason_code=reason)


def _normalized_text(value: str) -> str:
    normalized = unicodedata.normalize("NFC", value)
    return " ".join(normalized.split()).casefold()


def _decimal_value(value: Any) -> Decimal | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return parsed if parsed.is_finite() else None


def _parse_numeric_submission(value: Any) -> tuple[Decimal, str | None] | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float, Decimal)):
        number = _decimal_value(value)
        return (number, None) if number is not None else None
    if not isinstance(value, str):
        return None

    candidate = unicodedata.normalize("NFKC", value).strip().replace("−", "-")
    if not candidate:
        return None
    match = _NUMBER_WITH_OPTIONAL_UNIT.fullmatch(candidate)
    if match is None:
        return None

    numeric_text, unit = match.groups()
    # A single comma is the Azerbaijani decimal separator. Mixed separators
    # and grouping notation are intentionally rejected as ambiguous.
    try:
        number = Decimal(numeric_text.replace(",", "."))
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    normalized_unit = _normalized_text(unit) if unit else None
    return number, normalized_unit


def check_answer(
    *,
    question_type: str,
    answer_key: dict[str, Any],
    submitted_answer: Any,
    options: list[dict[str, Any]] | None = None,
) -> AnswerCheckResult:
    """Check one answer without probabilistic or fuzzy matching.

    manual_review is a deliberate fail-closed outcome for unsupported,
    malformed, or ambiguous data. It must never be converted to correct.
    """
    if not isinstance(answer_key, dict):
        return _result(CheckStatus.MANUAL_REVIEW, "invalid_answer_key")

    if question_type == "multiple_choice":
        if set(answer_key) != {"option_id"} or not isinstance(answer_key["option_id"], str):
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_answer_key")
        if not isinstance(options, list) or len(options) < 2:
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_options")
        option_ids = [
            item.get("id") for item in options
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        ]
        normalized_option_ids = [option_id.strip().casefold() for option_id in option_ids]
        if (
            len(option_ids) != len(options)
            or any(not option_id for option_id in option_ids)
            or len(set(normalized_option_ids)) != len(normalized_option_ids)
        ):
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_options")
        correct_id = answer_key["option_id"]
        if correct_id.strip().casefold() not in normalized_option_ids:
            return _result(CheckStatus.MANUAL_REVIEW, "answer_key_option_missing")
        if not isinstance(submitted_answer, str):
            return _result(CheckStatus.INCORRECT, "answer_not_option_id")
        matched = submitted_answer.strip().casefold() == correct_id.casefold()
        return _result(
            CheckStatus.CORRECT if matched else CheckStatus.INCORRECT,
            "option_match" if matched else "option_mismatch",
        )

    if question_type == "true_false":
        if set(answer_key) != {"value"} or type(answer_key.get("value")) is not bool:
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_answer_key")
        if type(submitted_answer) is bool:
            parsed_answer = submitted_answer
        elif isinstance(submitted_answer, str):
            normalized = _normalized_text(submitted_answer)
            if normalized in _TRUE_VALUES:
                parsed_answer = True
            elif normalized in _FALSE_VALUES:
                parsed_answer = False
            else:
                return _result(CheckStatus.MANUAL_REVIEW, "ambiguous_boolean_answer")
        else:
            return _result(CheckStatus.MANUAL_REVIEW, "ambiguous_boolean_answer")
        matched = parsed_answer is answer_key["value"]
        return _result(
            CheckStatus.CORRECT if matched else CheckStatus.INCORRECT,
            "boolean_match" if matched else "boolean_mismatch",
        )

    if question_type == "numeric":
        if set(answer_key) - {"value", "unit", "tolerance"} or "value" not in answer_key:
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_answer_key")
        expected = _decimal_value(answer_key.get("value"))
        tolerance = _decimal_value(answer_key.get("tolerance", 0))
        unit = answer_key.get("unit")
        if expected is None or tolerance is None or tolerance < 0:
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_numeric_answer_key")
        if unit is not None and (not isinstance(unit, str) or not unit.strip()):
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_answer_unit")

        parsed = _parse_numeric_submission(submitted_answer)
        if parsed is None:
            return _result(CheckStatus.MANUAL_REVIEW, "ambiguous_numeric_answer")
        actual, submitted_unit = parsed
        expected_unit = _normalized_text(unit) if isinstance(unit, str) else None
        if expected_unit and submitted_unit is None:
            return _result(CheckStatus.MANUAL_REVIEW, "answer_unit_missing")
        if not expected_unit and submitted_unit is not None:
            return _result(CheckStatus.MANUAL_REVIEW, "answer_unit_not_configured")
        if expected_unit and submitted_unit != expected_unit:
            return _result(CheckStatus.INCORRECT, "answer_unit_mismatch")
        matched = abs(actual - expected) <= tolerance
        return _result(
            CheckStatus.CORRECT if matched else CheckStatus.INCORRECT,
            "numeric_match" if matched else "numeric_mismatch",
        )

    if question_type == "short_text":
        accepted = answer_key.get("accepted_answers")
        if (
            set(answer_key) != {"accepted_answers"}
            or not isinstance(accepted, list)
            or not accepted
            or any(not isinstance(item, str) or not item.strip() for item in accepted)
        ):
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_answer_key")
        normalized_accepted = {_normalized_text(item) for item in accepted}
        if "" in normalized_accepted or len(normalized_accepted) != len(accepted):
            return _result(CheckStatus.MANUAL_REVIEW, "invalid_answer_key")
        if not isinstance(submitted_answer, str):
            return _result(CheckStatus.INCORRECT, "answer_not_text")
        matched = _normalized_text(submitted_answer) in normalized_accepted
        return _result(
            CheckStatus.CORRECT if matched else CheckStatus.INCORRECT,
            "accepted_text_match" if matched else "accepted_text_mismatch",
        )

    return _result(CheckStatus.MANUAL_REVIEW, "unsupported_question_type")
