import uuid

import pytest
from pydantic import ValidationError

from app.schemas import ClassCreate, ClassGradeUpdate


def test_class_create_accepts_optional_supported_grade_level():
    organization_id = uuid.uuid4()
    legacy_payload = ClassCreate(organization_id=organization_id, name="Legacy class")
    grade_five_payload = ClassCreate(
        organization_id=organization_id,
        name="Riyaziyyat 5A",
        grade_level=5,
    )

    assert legacy_payload.grade_level is None
    assert grade_five_payload.grade_level == 5


@pytest.mark.parametrize("grade_level", [0, 12])
def test_class_create_rejects_grade_outside_school_range(grade_level):
    with pytest.raises(ValidationError):
        ClassCreate(
            organization_id=uuid.uuid4(),
            name="Invalid class",
            grade_level=grade_level,
        )


def test_class_grade_update_accepts_explicit_clear_and_grade():
    assert ClassGradeUpdate(grade_level=None).grade_level is None
    assert ClassGradeUpdate(grade_level=11).grade_level == 11


@pytest.mark.parametrize("grade_level", [0, 12])
def test_class_grade_update_rejects_grade_outside_school_range(grade_level):
    with pytest.raises(ValidationError):
        ClassGradeUpdate(grade_level=grade_level)
