#!/usr/bin/env python3
"""Validate the initial Rahat Öyrən curriculum JSON/JSONL dataset."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
BOOKS_FILE = ROOT / "catalog" / "books.jsonl"
EXAMPLES_FILE = ROOT / "training" / "learning_examples.jsonl"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw_line.strip():
            continue
        try:
            value = json.loads(raw_line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path}:{line_number}: each JSONL line must be an object")
        records.append(value)
    return records


def main() -> int:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    subjects = json.loads((ROOT / "catalog" / "subjects.json").read_text(encoding="utf-8"))
    books = read_jsonl(BOOKS_FILE)
    examples = read_jsonl(EXAMPLES_FILE)

    book_ids = [book.get("record_id") for book in books]
    if None in book_ids or len(book_ids) != len(set(book_ids)):
        raise ValueError("Book record_id values must be present and unique")

    for book in books:
        if not 1 <= int(book["grade"]) <= 11:
            raise ValueError(f"Invalid grade in book {book.get('record_id')}")
        if not book.get("source_url", "").startswith("https://www.e-derslik.edu.az/") and not book.get("source_url", "").startswith("https://e-derslik.edu.az/"):
            raise ValueError(f"Untrusted or missing source URL in {book.get('record_id')}")
        if not book.get("toc_sections"):
            raise ValueError(f"Missing section headings in {book.get('record_id')}")

    example_ids = [item.get("id") for item in examples]
    if None in example_ids or len(example_ids) != len(set(example_ids)):
        raise ValueError("Learning item IDs must be present and unique")

    known_books = set(book_ids)
    for item in examples:
        if not 1 <= int(item["grade"]) <= 11:
            raise ValueError(f"Invalid grade in example {item.get('id')}")
        if item["source_ref"]["book_record_id"] not in known_books:
            raise ValueError(f"Unknown book reference in example {item.get('id')}")
        if len(item["messages"]) < 3 or [m["role"] for m in item["messages"][:3]] != ["system", "user", "assistant"]:
            raise ValueError(f"Expected system/user/assistant messages in {item.get('id')}")
        if item["provenance"]["textbook_text_copied"] is not False:
            raise ValueError(f"Textbook text must not be copied in {item.get('id')}")
        if item["review"]["status"] != "draft" or item["review"]["teacher_approved"] is not False:
            raise ValueError(f"Seed examples must remain unapproved drafts: {item.get('id')}")

    if manifest["counts"]["book_records"] != len(books):
        raise ValueError("Manifest book_records count does not match books.jsonl")
    if manifest["counts"]["original_training_examples"] != len(examples):
        raise ValueError("Manifest training example count does not match JSONL")
    if len(subjects["subjects"]) != 26:
        raise ValueError("Expected 26 subject labels from portal filter")

    print(
        "PASS: "
        f"{len(books)} book records, {len(examples)} original draft examples, "
        f"{len(subjects['subjects'])} subject labels."
    )
    print("NOTE: structural validation only; teacher review and rights review remain required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
