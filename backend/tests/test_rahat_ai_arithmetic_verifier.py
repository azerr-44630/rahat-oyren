import pytest

from app.services.rahat_ai.arithmetic_verifier import verify_numeric_equalities


@pytest.mark.parametrize(
    "answer",
    [
        "3 × 4 = 12",
        "3 x 4 = 12",
        "1/2 + 1/3 = 5/6",
        "0,5 + 0,5 = 1",
        "2 + (3 × 4) = 14",
        "−2 + 5 = 3",
        "3 ÷ 2 = 1.5",
    ],
)
def test_verifier_accepts_correct_numeric_equalities(answer):
    result = verify_numeric_equalities(answer)
    assert result.passed is True
    assert result.checked_equations == 1
    assert result.mismatches == ()


@pytest.mark.parametrize(
    "answer",
    [
        "3 × 4 = 11",
        "2 + 2 = 5",
        "1/2 + 1/3 = 4/6",
        "1/0 = 2",
    ],
)
def test_verifier_rejects_incorrect_numeric_equalities(answer):
    result = verify_numeric_equalities(answer)
    assert result.passed is False
    assert result.checked_equations == 1
    assert result.mismatches


def test_verifier_ignores_prose_and_symbolic_equations_it_cannot_evaluate():
    result = verify_numeric_equalities(
        "Gəlin tənliyi həll edək.\nx + 2 = 5\nCavab 7-dir."
    )
    assert result.passed is True
    assert result.checked_equations == 0


def test_verifier_does_not_execute_expression_payloads():
    result = verify_numeric_equalities(
        "__import__('os').system('echo unsafe') = 0"
    )
    assert result.passed is True
    assert result.checked_equations == 0


def test_verifier_checks_multiple_numeric_equations_in_separate_lines():
    result = verify_numeric_equalities("2 + 2 = 4\n3 × 3 = 8")
    assert result.passed is False
    assert result.checked_equations == 2
    assert result.mismatches == ("3 × 3 = 8",)
