import json
from pathlib import Path


SEED = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "synthetic"
    / "grade5_fractions_seed_v0.1.json"
)


def test_grade5_fraction_seed_is_structurally_complete_and_not_trainable():
    data = json.loads(SEED.read_text(encoding="utf-8"))
    assert data["record_count"] == 20
    assert len(data["records"]) == 20
    assert data["data_type"] == "synthetic"
    assert data["training_eligible"] is False
    assert data["rights_status"] == "pending_review"
    assert data["content_review_status"] == "pending_review"
    assert data["curriculum_alignment_status"] == "provisional_not_verified"
    assert data["split_assignment"] == "not_assigned"

    ids = [record["id"] for record in data["records"]]
    assert len(ids) == len(set(ids))
    for record in data["records"]:
        for field in ("student", "teacher", "follow_up", "expected"):
            assert isinstance(record[field], str)
            assert record[field].strip()


def test_grade5_fraction_seed_uses_only_declared_curriculum_standard_refs():
    data = json.loads(SEED.read_text(encoding="utf-8"))
    allowed = set(data["curriculum_alignment_reference"]["standards"])
    assert data["curriculum_alignment_reference"]["review_status"] == "provisional_mapping_only"
    assert data["curriculum_alignment_reference"]["reviewer_status"] == "teacher_review_pending"
    for record in data["records"]:
        refs = record["curriculum_standard_refs"]
        assert isinstance(refs, list)
        assert set(refs).issubset(allowed)
