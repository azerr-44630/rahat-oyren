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
        for field in ("student", "teacher", "follow_up", "follow_up_expected"):
            assert isinstance(record[field], str)
            assert record[field].strip()


def test_grade5_fraction_seed_uses_only_declared_curriculum_standard_refs():
    data = json.loads(SEED.read_text(encoding="utf-8"))
    allowed = set(data["curriculum_alignment_reference"]["standards"])
    assert data["curriculum_alignment_reference"]["review_status"] == "provisional_mapping_only"
    assert data["curriculum_alignment_reference"]["reviewer_status"] == "teacher_review_pending"
    assert data["curriculum_alignment_reference"]["source_version"].startswith("Bakı, 2024")
    assert "2024" in data["curriculum_alignment_reference"]["source_url"]
    for record in data["records"]:
        refs = record["curriculum_standard_refs"]
        assert isinstance(refs, list)
        assert set(refs).issubset(allowed)
        assert "expected" not in record
        assert isinstance(record["follow_up_expected"], str)
        assert record["follow_up_expected"].strip()

    records = {record["id"]: record for record in data["records"]}
    assert records["SYN-G5-FR-001"]["curriculum_standard_refs"] == ["3-1.3.1"]
    assert records["SYN-G5-FR-002"]["curriculum_standard_refs"] == ["3-1.3.1"]
    assert records["SYN-G5-FR-005"]["curriculum_standard_refs"] == ["4-1.3.1"]
    assert records["SYN-G5-FR-009"]["curriculum_standard_refs"] == ["4-1.3.1"]
    assert records["SYN-G5-FR-010"]["curriculum_standard_refs"] == ["3-1.3.3"]
    assert records["SYN-G5-FR-011"]["curriculum_standard_refs"] == ["3-1.3.3"]
    assert records["SYN-G5-FR-013"]["curriculum_standard_refs"] == ["5-1.3.1"]
    assert data["curriculum_alignment_reference"]["not_covered_standards"] == ["5-1.3.4"]
    assert all(
        "5-1.3.4" not in record["curriculum_standard_refs"]
        for record in data["records"]
    )


def test_teacher_review_worksheet_covers_every_seed_record_and_starts_pending():
    import csv

    worksheet = SEED.with_name("grade5_fractions_teacher_review_v0.1.csv")
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    with worksheet.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert {row["record_id"] for row in rows} == {record["id"] for record in seed["records"]}
    assert len(rows) == 20
    assert all(row["decision"] == "pending" for row in rows)
    assert all(not row["reviewer"] and not row["reviewed_at"] for row in rows)
