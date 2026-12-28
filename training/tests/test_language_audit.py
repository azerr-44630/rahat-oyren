import json
from pathlib import Path

import pytest

from training.rahat_ai.language_audit import audit_jsonl


def _write_jsonl(path: Path, records):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")


def test_audit_reports_script_dialogue_duplicates_and_privacy(tmp_path):
    source = tmp_path / "source.jsonl"
    report = tmp_path / "report.json"
    sample = tmp_path / "sample.jsonl"
    _write_jsonl(source, [
        {"id": "1", "source": "books", "text": "Azərbaycan dilində ə, ğ, ş hərfləri var."},
        {"id": "2", "source": "chat", "text": "Salam, sən necəsən? Mən yaxşıyam!"},
        {"id": "3", "source": "chat", "text": "Salam, sən necəsən? Mən yaxşıyam!"},
        {"id": "4", "source": "web", "text": "Əlaqə: test@example.org, telefon +994 50 123 45 67"},
    ])
    result = audit_jsonl(source, report, sample, sample_size=4)
    assert result["records_seen"] == 4
    assert result["duplicates"]["exact_normalized_duplicates_after_first_occurrence"] == 1
    assert result["conversational_signals"]["records_with_simple_dialogue_signal"] >= 2
    assert result["language_script_signals"]["records_with_az_special_letters"] >= 2
    assert result["privacy_screening"]["records_with_email_pattern"] == 1
    assert result["privacy_screening"]["records_with_phone_pattern"] == 1
    assert result["training_eligibility"] is False
    sample_text = sample.read_text(encoding="utf-8")
    sample_rows = [json.loads(line) for line in sample_text.splitlines()]
    assert len(sample_rows) == 4
    assert "test@example.org" not in sample_text
    assert "+994 50 123 45 67" not in sample_text
    assert any("[EMAIL_REDACTED]" in row["text"] for row in sample_rows)
    assert any("[PHONE_REDACTED]" in row["text"] for row in sample_rows)
    assert all("source_record_id" not in row for row in sample_rows)
    assert all("source_line_number" in row for row in sample_rows)
    assert json.loads(report.read_text(encoding="utf-8"))["audit_version"] == "rahat-ai-language-audit-v1"


def test_sample_is_deterministic_and_spreads_across_sources(tmp_path):
    source = tmp_path / "source.jsonl"
    _write_jsonl(source, [
        {"id": str(i), "source": "large", "text": f"Mətn nümunəsi {i} Azərbaycan dilindədir."}
        for i in range(20)
    ] + [{"id": "small-1", "source": "small", "text": "Salam, necəsən?"}])
    sample_a = tmp_path / "a.jsonl"
    sample_b = tmp_path / "b.jsonl"
    audit_jsonl(source, tmp_path / "a.json", sample_a, sample_size=5, seed="fixed")
    audit_jsonl(source, tmp_path / "b.json", sample_b, sample_size=5, seed="fixed")
    assert sample_a.read_text(encoding="utf-8") == sample_b.read_text(encoding="utf-8")
    rows = [json.loads(line) for line in sample_a.read_text(encoding="utf-8").splitlines()]
    assert any(row["source"] == "small" for row in rows)


def test_invalid_jsonl_fails_closed(tmp_path):
    source = tmp_path / "bad.jsonl"
    source.write_text('{"text": "ok"}\n{bad json}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="sətir 2"):
        audit_jsonl(source, tmp_path / "report.json", tmp_path / "sample.jsonl")


def test_negative_sample_size_rejected(tmp_path):
    source = tmp_path / "source.jsonl"
    _write_jsonl(source, [{"text": "salam"}])
    with pytest.raises(ValueError, match="mənfi"):
        audit_jsonl(source, tmp_path / "report.json", tmp_path / "sample.jsonl", sample_size=-1)


def test_multiword_dialogue_markers_are_detected():
    from training.rahat_ai.language_audit import _text_signals

    signals = _text_signals("Çox sağ ol, kömək etdin. Nə üçün belədir?")
    assert "çox sağ ol" in signals["dialogue_marker_hits"]["greetings"]
    assert "nə üçün" in signals["dialogue_marker_hits"]["question_words"]
