from fractions import Fraction
import json
from pathlib import Path


SEED = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "synthetic"
    / "grade5_fractions_seed_v0.1.json"
)


def test_fraction_seed_numeric_examples_match_exact_arithmetic():
    data = json.loads(SEED.read_text(encoding="utf-8"))
    records = {record["id"]: record for record in data["records"]}

    # Compare and equivalence examples.
    assert Fraction(5, 7) > Fraction(2, 7)
    assert "5/7" in records["SYN-G5-FR-003"]["teacher"]
    assert Fraction(3, 4) > Fraction(3, 8)
    assert "3/4 daha böyükdür" in records["SYN-G5-FR-004"]["teacher"]
    assert Fraction(1, 2) == Fraction(2, 4)
    assert "qiymətləri eynidir" in records["SYN-G5-FR-005"]["teacher"]

    # Addition/subtraction and equivalent-form examples.
    assert Fraction(2, 9) + Fraction(4, 9) == Fraction(6, 9)
    assert "6/9" in records["SYN-G5-FR-006"]["teacher"]
    assert Fraction(7, 10) - Fraction(3, 10) == Fraction(4, 10)
    assert "4/10" in records["SYN-G5-FR-007"]["teacher"]
    assert Fraction(1, 2) + Fraction(1, 4) == Fraction(3, 4)
    assert "3/4" in records["SYN-G5-FR-008"]["teacher"]
    assert Fraction(4, 8) == Fraction(1, 2)
    assert "1/2" in records["SYN-G5-FR-009"]["teacher"]
    assert Fraction(6, 9) == Fraction(2, 3)
    assert records["SYN-G5-FR-009"]["follow_up"] == "6/9-u ən sadə şəklə sal."
    assert records["SYN-G5-FR-009"]["follow_up_expected"] == "2/3"

    # Fractions of quantities and whole-number representations.
    assert 20 * Fraction(1, 4) == 5
    assert "5 manat" in records["SYN-G5-FR-010"]["teacher"]
    assert 18 * Fraction(1, 3) == 6
    assert records["SYN-G5-FR-010"]["follow_up_expected"] == "6"
    assert 24 * Fraction(3, 4) == 18
    assert "18 şagirddir" in records["SYN-G5-FR-011"]["teacher"]
    assert 16 * Fraction(3, 4) == 12
    assert records["SYN-G5-FR-011"]["follow_up_expected"] == "12"
    assert Fraction(8, 8) == 1
    assert records["SYN-G5-FR-012"]["follow_up_expected"] == "8/8"

    # Multi-turn arithmetic and remaining-part calculations.
    assert Fraction(3, 8) + Fraction(2, 8) == Fraction(5, 8)
    assert "5/8" in records["SYN-G5-FR-019"]["teacher"]
    assert Fraction(8, 8) - Fraction(5, 8) == Fraction(3, 8)
    assert records["SYN-G5-FR-019"]["follow_up_expected"] == "3/8"
    assert Fraction(5, 8) - Fraction(1, 8) == Fraction(4, 8)
    assert Fraction(4, 8) == Fraction(1, 2)
    assert "1/2" in records["SYN-G5-FR-020"]["teacher"]

    # Error diagnosis examples: the corrected result is not the student's error.
    assert Fraction(1, 3) + Fraction(1, 3) == Fraction(2, 3)
    assert "2/3-dür" in records["SYN-G5-FR-016"]["teacher"]
    assert Fraction(4, 7) + Fraction(2, 7) == Fraction(6, 7)
    assert "6/7" in records["SYN-G5-FR-017"]["follow_up"]
