import pytest
from pydantic import ValidationError

from app.schemas import QuestionBankItemCreate


BASE = {
    "organization_id": "00000000-0000-4000-8000-000000000001",
    "grade_level": 2,
    "prompt": "Sınaq sualı",
}


def test_multiple_choice_requires_a_real_option_id():
    payload = QuestionBankItemCreate(
        **BASE,
        question_type="multiple_choice",
        options=[
            {"id": "A", "text": "Cavab A"},
            {"id": "B", "text": "Cavab B"},
        ],
        answer_key={"option_id": "B"},
    )
    assert payload.answer_key == {"option_id": "B"}

    with pytest.raises(ValidationError):
        QuestionBankItemCreate(
            **BASE,
            question_type="multiple_choice",
            options=[
                {"id": "A", "text": "Cavab A"},
                {"id": "B", "text": "Cavab B"},
            ],
            answer_key={"option_id": "C"},
        )


def test_true_false_requires_boolean_answer():
    payload = QuestionBankItemCreate(
        **BASE,
        question_type="true_false",
        answer_key={"value": False},
    )
    assert payload.answer_key["value"] is False

    with pytest.raises(ValidationError):
        QuestionBankItemCreate(
            **BASE,
            question_type="true_false",
            answer_key={"value": "false"},
        )


def test_numeric_question_rejects_boolean_and_negative_tolerance():
    payload = QuestionBankItemCreate(
        **BASE,
        question_type="numeric",
        answer_key={"value": 12.5, "unit": "sm", "tolerance": 0.1},
    )
    assert payload.answer_key["value"] == 12.5

    with pytest.raises(ValidationError):
        QuestionBankItemCreate(
            **BASE,
            question_type="numeric",
            answer_key={"value": True},
        )

    with pytest.raises(ValidationError):
        QuestionBankItemCreate(
            **BASE,
            question_type="numeric",
            answer_key={"value": 12, "tolerance": -1},
        )


def test_short_text_requires_unique_nonempty_accepted_answers():
    payload = QuestionBankItemCreate(
        **BASE,
        question_type="short_text",
        answer_key={"accepted_answers": ["beş", "5"]},
    )
    assert len(payload.answer_key["accepted_answers"]) == 2

    with pytest.raises(ValidationError):
        QuestionBankItemCreate(
            **BASE,
            question_type="short_text",
            answer_key={"accepted_answers": ["beş", " BEŞ "]},
        )


@pytest.mark.parametrize("grade_level", [1, 5, 11])
def test_question_bank_accepts_supported_grade_levels(grade_level):
    payload = QuestionBankItemCreate(
        **{**BASE, "grade_level": grade_level},
        question_type="numeric",
        answer_key={"value": 12},
    )
    assert payload.grade_level == grade_level


@pytest.mark.parametrize("grade_level", [0, 12])
def test_question_bank_rejects_out_of_range_grade_levels(grade_level):
    with pytest.raises(ValidationError):
        QuestionBankItemCreate(
            **{**BASE, "grade_level": grade_level},
            question_type="numeric",
            answer_key={"value": 12},
        )


def test_question_bank_preserves_curriculum_learning_outcome_code():
    payload = QuestionBankItemCreate(
        **BASE,
        question_type="numeric",
        learning_outcome_code="5-1.3.1",
        answer_key={"value": 12},
    )
    assert payload.learning_outcome_code == "5-1.3.1"
