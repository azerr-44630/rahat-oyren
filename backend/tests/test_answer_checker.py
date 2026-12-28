from decimal import Decimal

import pytest

from app.services.answer_checker import CheckStatus, check_answer


@pytest.mark.parametrize(
    ("answer", "expected"),
    [("B", CheckStatus.CORRECT), (" b ", CheckStatus.CORRECT), ("A", CheckStatus.INCORRECT)],
)
def test_multiple_choice_matches_only_the_configured_option(answer, expected):
    result = check_answer(
        question_type="multiple_choice",
        answer_key={"option_id": "B"},
        submitted_answer=answer,
        options=[{"id": "A", "text": "Bir"}, {"id": "B", "text": "İki"}],
    )
    assert result.status is expected


def test_multiple_choice_rejects_case_insensitive_duplicate_option_ids():
    result = check_answer(
        question_type="multiple_choice",
        answer_key={"option_id": "A"},
        submitted_answer="A",
        options=[{"id": "A", "text": "Bir"}, {"id": "a", "text": "İki"}],
    )
    assert result.status is CheckStatus.MANUAL_REVIEW


def test_multiple_choice_unknown_option_is_incorrect():
    result = check_answer(
        question_type="multiple_choice",
        answer_key={"option_id": "B"},
        submitted_answer="C",
        options=[{"id": "A", "text": "Bir"}, {"id": "B", "text": "İki"}],
    )
    assert result.status is CheckStatus.INCORRECT


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (True, CheckStatus.CORRECT),
        ("doğru", CheckStatus.CORRECT),
        ("TRUE", CheckStatus.CORRECT),
        (False, CheckStatus.INCORRECT),
        ("yanlış", CheckStatus.INCORRECT),
    ],
)
def test_true_false_accepts_explicit_boolean_forms(answer, expected):
    result = check_answer(
        question_type="true_false",
        answer_key={"value": True},
        submitted_answer=answer,
    )
    assert result.status is expected


def test_true_false_does_not_coerce_arbitrary_values():
    result = check_answer(
        question_type="true_false",
        answer_key={"value": True},
        submitted_answer="bəlkə",
    )
    assert result.status is CheckStatus.MANUAL_REVIEW


@pytest.mark.parametrize("answer", ["12.5", "12,5", " 12,500 "])
def test_numeric_accepts_dot_or_comma_decimal(answer):
    result = check_answer(
        question_type="numeric",
        answer_key={"value": 12.5, "tolerance": 0},
        submitted_answer=answer,
    )
    assert result.status is CheckStatus.CORRECT


def test_numeric_uses_decimal_tolerance_without_float_rounding():
    result = check_answer(
        question_type="numeric",
        answer_key={"value": 12.5, "tolerance": 0.01},
        submitted_answer="12,509",
    )
    assert result.status is CheckStatus.CORRECT


def test_numeric_rejects_value_outside_tolerance():
    result = check_answer(
        question_type="numeric",
        answer_key={"value": 12.5, "tolerance": 0.01},
        submitted_answer="12.52",
    )
    assert result.status is CheckStatus.INCORRECT


def test_numeric_wrong_unit_is_incorrect():
    result = check_answer(
        question_type="numeric",
        answer_key={"value": 12, "unit": "sm"},
        submitted_answer="12 mm",
    )
    assert result.status is CheckStatus.INCORRECT


def test_numeric_missing_required_unit_requires_manual_review():
    result = check_answer(
        question_type="numeric",
        answer_key={"value": 12, "unit": "sm"},
        submitted_answer="12",
    )
    assert result.status is CheckStatus.MANUAL_REVIEW


@pytest.mark.parametrize("answer", ["12,5.0", "on iki", "NaN", "Infinity"])
def test_ambiguous_or_non_numeric_answer_is_not_auto_graded(answer):
    result = check_answer(
        question_type="numeric",
        answer_key={"value": 12.5},
        submitted_answer=answer,
    )
    assert result.status is CheckStatus.MANUAL_REVIEW


def test_numeric_accepts_a_decimal_object_as_a_server_side_value():
    result = check_answer(
        question_type="numeric",
        answer_key={"value": Decimal("2.5")},
        submitted_answer=Decimal("2.5"),
    )
    assert result.status is CheckStatus.CORRECT


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("  BEŞ  ", CheckStatus.CORRECT),
        ("beş", CheckStatus.CORRECT),
        ("dörd", CheckStatus.INCORRECT),
    ],
)
def test_short_text_uses_unicode_and_whitespace_normalization_only(answer, expected):
    result = check_answer(
        question_type="short_text",
        answer_key={"accepted_answers": ["beş", "5"]},
        submitted_answer=answer,
    )
    assert result.status is expected


def test_short_text_does_not_use_fuzzy_matching():
    result = check_answer(
        question_type="short_text",
        answer_key={"accepted_answers": ["beş"]},
        submitted_answer="beşş",
    )
    assert result.status is CheckStatus.INCORRECT


def test_missing_or_malformed_answer_key_requires_manual_review():
    result = check_answer(
        question_type="numeric",
        answer_key={"expected": 5},
        submitted_answer="5",
    )
    assert result.status is CheckStatus.MANUAL_REVIEW


def test_unsupported_question_type_requires_manual_review():
    result = check_answer(
        question_type="essay",
        answer_key={},
        submitted_answer="Cavab",
    )
    assert result.status is CheckStatus.MANUAL_REVIEW


def test_none_submission_is_incorrect_not_silently_correct():
    result = check_answer(
        question_type="multiple_choice",
        answer_key={"option_id": "A"},
        submitted_answer=None,
        options=[{"id": "A", "text": "Bir"}, {"id": "B", "text": "İki"}],
    )
    assert result.status is CheckStatus.INCORRECT
