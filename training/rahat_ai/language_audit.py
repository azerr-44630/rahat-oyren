"""Offline, non-destructive language-corpus audit for Azerbaijani text JSONL.

This module measures coarse linguistic signals only. It is not a language
identifier, rights review, PII detector, content validator, or training gate.
"""
from __future__ import annotations

import argparse
import hashlib
import heapq
import json
import math
import re
import sqlite3
import tempfile
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

AZ_SPECIAL = set("əğıöüşç")
CYRILLIC_RE = re.compile(r"[\u0400-\u04FF]")
LATIN_RE = re.compile(r"[A-Za-zƏəĞğİıÖöŞşÜüÇç]")
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
PHONE_RE = re.compile(r"(?<!\w)(?:\+?994|0)(?:\s|\(|-)*\d(?:[\s()-]*\d){8,}(?!\w)")
DIALOGUE_MARKERS = {
    "pronouns": {"mən", "sən", "biz", "siz", "məni", "səni", "mənə", "sənə"},
    "discourse": {"yəni", "deməli", "bəs", "axı", "görəsən", "elə", "hə", "yox", "aha"},
    "greetings": {"salam", "sağ ol", "təşəkkür", "çox sağ ol"},
    "question_words": {"nə", "necə", "niyə", "nə üçün", "harada", "hansı", "kim"},
}
TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def _norm(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold().strip()


def _text_signals(text: str) -> dict[str, Any]:
    normalized = _norm(text)
    tokens = TOKEN_RE.findall(normalized)
    token_set = set(tokens)
    az_special_count = sum(ch in AZ_SPECIAL for ch in normalized)
    letters = [ch for ch in normalized if ch.isalpha()]
    latin_count = sum(bool(LATIN_RE.fullmatch(ch)) for ch in letters)
    cyrillic_count = sum(bool(CYRILLIC_RE.fullmatch(ch)) for ch in letters)
    marker_hits = {
        group: sorted(
            marker for marker in markers
            if (
                marker in token_set
                if " " not in marker
                else re.search(rf"(?<!\w){re.escape(marker)}(?!\w)", normalized) is not None
            )
        )
        for group, markers in DIALOGUE_MARKERS.items()
    }
    question_count = text.count("?") + text.count("？")
    exclamation_count = text.count("!") + text.count("！")
    dialogue_group_count = sum(bool(v) for k, v in marker_hits.items() if k != "question_words")
    dialogue_signal = dialogue_group_count >= 2 or bool(marker_hits["greetings"])
    return {
        "characters": len(text), "words": len(tokens), "letters": len(letters),
        "az_special_letter_count": az_special_count, "latin_letter_count": latin_count,
        "cyrillic_letter_count": cyrillic_count, "question_count": question_count,
        "exclamation_count": exclamation_count, "dialogue_marker_hits": marker_hits,
        "dialogue_signal": dialogue_signal, "email_pattern_detected": bool(EMAIL_RE.search(text)),
        "phone_pattern_detected": bool(PHONE_RE.search(text)),
        "text_sha256": hashlib.sha256(normalized.encode("utf-8")).hexdigest(),
    }


def _percentile_from_histogram(histogram: Counter[int], total: int, p: float) -> int | None:
    if total == 0:
        return None
    target = max(1, math.ceil(p * total))
    cumulative = 0
    for length, count in sorted(histogram.items()):
        cumulative += count
        if cumulative >= target:
            return length
    return max(histogram)


def audit_jsonl(input_path: Path, report_path: Path, sample_path: Path,
                sample_size: int = 200, seed: str = "rahat-ai-language-audit-v1") -> dict[str, Any]:
    if sample_size < 0:
        raise ValueError("sample_size mənfi ola bilməz")
    counts: Counter[str] = Counter()
    source_counts: Counter[str] = Counter()
    marker_counts: Counter[str] = Counter()
    length_histogram: Counter[int] = Counter()
    total_characters = total_letters = 0
    min_length: int | None = None
    max_length: int | None = None
    duplicate_count = unique_count = pii_email_count = pii_phone_count = 0
    latin_letters = cyrillic_letters = az_special_letters = 0
    sample_candidates: dict[str, list[tuple[int, int, dict[str, Any]]]] = defaultdict(list)

    # Use a disk-backed index: millions of SHA-256 values should not live in RAM.
    with tempfile.TemporaryDirectory(prefix="rahat-ai-language-audit-") as temp_dir:
        db_path = Path(temp_dir) / "seen-hashes.sqlite3"
        connection = sqlite3.connect(db_path)
        try:
            connection.execute("PRAGMA journal_mode=OFF")
            connection.execute("PRAGMA synchronous=OFF")
            connection.execute("CREATE TABLE seen (digest TEXT PRIMARY KEY) WITHOUT ROWID")
            with input_path.open("r", encoding="utf-8") as stream:
                for line_number, line in enumerate(stream, start=1):
                    if not line.strip():
                        continue
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"JSONL xətası, sətir {line_number}: {exc.msg}") from exc
                    if not isinstance(record, dict):
                        raise ValueError(f"JSONL sətir {line_number}: obyekt gözlənilirdi")
                    text = record.get("text")
                    if not isinstance(text, str) or not text.strip():
                        counts["records_missing_text"] += 1
                        continue

                    signals = _text_signals(text)
                    counts["records_seen"] += 1
                    source = str(record.get("source") or record.get("source_id") or "unknown")
                    source_counts[source] += 1
                    text_length = signals["characters"]
                    length_histogram[text_length] += 1
                    total_characters += text_length
                    min_length = text_length if min_length is None else min(min_length, text_length)
                    max_length = text_length if max_length is None else max(max_length, text_length)
                    total_letters += signals["letters"]
                    latin_letters += signals["latin_letter_count"]
                    cyrillic_letters += signals["cyrillic_letter_count"]
                    az_special_letters += signals["az_special_letter_count"]
                    pii_email_count += int(signals["email_pattern_detected"])
                    pii_phone_count += int(signals["phone_pattern_detected"])
                    counts["question_records"] += int(signals["question_count"] > 0)
                    counts["exclamation_records"] += int(signals["exclamation_count"] > 0)
                    counts["dialogue_signal_records"] += int(signals["dialogue_signal"])
                    counts["records_with_az_special_letters"] += int(signals["az_special_letter_count"] > 0)
                    counts["records_with_cyrillic_letters"] += int(signals["cyrillic_letter_count"] > 0)
                    counts["records_with_email_pattern"] += int(signals["email_pattern_detected"])
                    counts["records_with_phone_pattern"] += int(signals["phone_pattern_detected"])
                    for group, hits in signals["dialogue_marker_hits"].items():
                        if hits:
                            marker_counts[group] += 1

                    inserted = connection.execute(
                        "INSERT OR IGNORE INTO seen(digest) VALUES (?)", (signals["text_sha256"],)
                    ).rowcount
                    if inserted:
                        unique_count += 1
                    else:
                        duplicate_count += 1
                    if line_number % 5000 == 0:
                        connection.commit()

                    length_band = "short" if text_length < 160 else "medium" if text_length < 800 else "long"
                    stratum = f"{source}|{length_band}|{'dialogue_signal' if signals['dialogue_signal'] else 'no_simple_dialogue_signal'}"
                    rank = int(hashlib.sha256(f"{seed}|{line_number}|{signals['text_sha256']}".encode("utf-8")).hexdigest(), 16)
                    # Remove obvious contact details from exported review samples.
                    # This is only a narrow pattern redaction, not comprehensive PII detection.
                    redacted_text = EMAIL_RE.sub("[EMAIL_REDACTED]", text)
                    redacted_text = PHONE_RE.sub("[PHONE_REDACTED]", redacted_text)
                    sample_record = {
                        "source": source,
                        "source_line_number": line_number,
                        "text": redacted_text,
                        "text_sha256": signals["text_sha256"],
                        "selection_stratum": stratum,
                        "manual_review_status": "pending",
                        "manual_label": None,
                        "privacy_redaction": "obvious_email_phone_patterns_only",
                    }
                    # Keep only the best deterministic sample_size candidates per stratum.
                    bucket = sample_candidates[stratum]
                    item = (-rank, line_number, sample_record)
                    if len(bucket) < sample_size:
                        heapq.heappush(bucket, item)
                    elif sample_size and item > bucket[0]:
                        heapq.heapreplace(bucket, item)
            connection.commit()
        finally:
            connection.close()

    total = counts["records_seen"]
    selected: list[dict[str, Any]] = []
    if sample_size and total:
        buckets = {
            key: [item[2] for item in sorted(values, key=lambda item: (-item[0], item[1]))]
            for key, values in sorted(sample_candidates.items()) if values
        }
        while len(selected) < min(sample_size, total) and buckets:
            for key in list(buckets):
                if buckets[key] and len(selected) < min(sample_size, total):
                    selected.append(buckets[key].pop(0))
                if not buckets[key]:
                    del buckets[key]

    report = {
        "audit_version": "rahat-ai-language-audit-v1", "input_file": input_path.name,
        "records_seen": total, "records_missing_text": counts["records_missing_text"],
        "source_record_counts": dict(sorted(source_counts.items())),
        "text_length_characters": {
            "min": min_length, "p50": _percentile_from_histogram(length_histogram, total, 0.50),
            "p90": _percentile_from_histogram(length_histogram, total, 0.90),
            "max": max_length, "mean": round(total_characters / total, 2) if total else None,
        },
        "language_script_signals": {
            "latin_letter_count": latin_letters, "cyrillic_letter_count": cyrillic_letters,
            "az_special_letter_count": az_special_letters, "total_letter_count": total_letters,
            "records_with_az_special_letters": counts["records_with_az_special_letters"],
            "records_with_cyrillic_letters": counts["records_with_cyrillic_letters"],
            "latin_letter_share": round(latin_letters / total_letters, 6) if total_letters else None,
            "cyrillic_letter_share": round(cyrillic_letters / total_letters, 6) if total_letters else None,
        },
        "conversational_signals": {
            "records_with_question_marks": counts["question_records"],
            "records_with_exclamation_marks": counts["exclamation_records"],
            "records_with_simple_dialogue_signal": counts["dialogue_signal_records"],
            "records_with_marker_groups": dict(sorted(marker_counts.items())),
            "interpretation": "Heuristic screening only; these counts do not establish spoken-language share or Azerbaijani language identity.",
        },
        "duplicates": {
            "exact_normalized_duplicates_after_first_occurrence": duplicate_count,
            "unique_normalized_texts": unique_count,
            "method": "disk-backed SQLite index of SHA-256 hashes after NFKC/casefold/strip normalization",
        },
        "privacy_screening": {
            "records_with_email_pattern": pii_email_count, "records_with_phone_pattern": pii_phone_count,
            "warning": "Regex flags and sample redaction cover only obvious email/phone patterns; other personal data may remain. Manual PII review and access controls remain required.",
        },
        "sample": {
            "requested_size": sample_size, "written_size": len(selected), "seed": seed,
            "method": "deterministic round-robin across source, length, and dialogue-signal strata; bounded heap per stratum",
            "review_status": "pending_manual_review",
        },
        "training_eligibility": False,
        "limitations": [
            "This tool is not a language identifier or a legal rights review.",
            "Azerbaijani-specific letter and dialogue-marker counts are screening signals only.",
            "No source is made trainable by this report; use existing corpus admission and verified-export gates.",
            "Only obvious email and phone patterns are redacted from sample text; other personal or copyrighted material may remain. Keep samples access-controlled until reviewed.",
        ],
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    sample_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with sample_path.open("w", encoding="utf-8") as output:
        for record in selected:
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="JSONL file with a text field")
    parser.add_argument("--report", type=Path, default=Path("reports/language_quality_report.json"))
    parser.add_argument("--sample", type=Path, default=Path("reports/language_manual_review_sample.jsonl"))
    parser.add_argument("--sample-size", type=int, default=200)
    parser.add_argument("--seed", default="rahat-ai-language-audit-v1")
    args = parser.parse_args(argv)
    if not args.input.is_file():
        parser.error(f"Input file does not exist: {args.input}")
    report = audit_jsonl(args.input, args.report, args.sample, args.sample_size, args.seed)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
