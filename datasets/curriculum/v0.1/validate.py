#!/usr/bin/env python3
"""Validate the Rahat Öyrən curriculum JSON/JSONL datasets."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
BOOKS_FILE = ROOT / "catalog" / "books.jsonl"
INVENTORY_FILE = ROOT / "catalog" / "book_inventory.jsonl"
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


def is_portal_url(value: str) -> bool:
    return value.startswith("https://www.e-derslik.edu.az/") or value.startswith(
        "https://e-derslik.edu.az/"
    )


def validate_seed_books(books: list[dict[str, Any]]) -> None:
    book_ids = [book.get("record_id") for book in books]
    if None in book_ids or len(book_ids) != len(set(book_ids)):
        raise ValueError("TOC seed record_id values must be present and unique")

    for book in books:
        if not 1 <= int(book["grade"]) <= 11:
            raise ValueError(f"Invalid grade in TOC seed {book.get('record_id')}")
        if not is_portal_url(book.get("source_url", "")):
            raise ValueError(f"Untrusted or missing source URL in {book.get('record_id')}")
        if not book.get("toc_sections"):
            raise ValueError(f"Missing section headings in TOC seed {book.get('record_id')}")


def validate_inventory(
    inventory: list[dict[str, Any]], manifest: dict[str, Any]
) -> None:
    record_ids = [book.get("record_id") for book in inventory]
    if None in record_ids or len(record_ids) != len(set(record_ids)):
        raise ValueError("Inventory record_id values must be present and unique")

    membership_keys = [
        (book.get("collection"), book.get("portal_book_id")) for book in inventory
    ]
    if len(membership_keys) != len(set(membership_keys)):
        raise ValueError("A portal book may appear only once within the same collection")

    valid_collections = {"standard_electronic_textbooks", "enriched_textbooks"}
    valid_statuses = {
        "pending_extraction",
        "extracted",
        "reader_zero_pages",
        "reader_fetch_failed",
        "toc_panel_empty",
        "reader_no_toc_panel",
    }

    status_counts: dict[str, Counter[str]] = {}
    for book in inventory:
        if not 1 <= int(book["grade"]) <= 11:
            raise ValueError(f"Invalid inventory grade in {book.get('record_id')}")
        if book.get("collection") not in valid_collections:
            raise ValueError(f"Invalid collection in {book.get('record_id')}")
        if not isinstance(book.get("portal_book_id"), int):
            raise ValueError(f"portal_book_id must be an integer in {book.get('record_id')}")
        if not book.get("title"):
            raise ValueError(f"Missing title in {book.get('record_id')}")
        if not is_portal_url(book.get("detail_url", "")) or not is_portal_url(
            book.get("reader_url", "")
        ):
            raise ValueError(f"Invalid source URL in {book.get('record_id')}")
        status = book.get("toc_status")
        if status not in valid_statuses:
            raise ValueError(f"Invalid TOC status {status!r} in {book.get('record_id')}")
        collection = book["collection"]
        status_counts.setdefault(collection, Counter())[status] += 1

        entries = book.get("toc_entries", [])
        if status == "extracted":
            if not isinstance(entries, list) or not entries:
                raise ValueError(f"Extracted book has no TOC entries: {book.get('record_id')}")
            if book.get("toc_entry_count") != len(entries):
                raise ValueError(f"TOC entry count mismatch: {book.get('record_id')}")
            expected_orders = list(range(1, len(entries) + 1))
            actual_orders = [entry.get("order") for entry in entries]
            if actual_orders != expected_orders:
                raise ValueError(f"TOC order is invalid: {book.get('record_id')}")
            for entry in entries:
                if not entry.get("title") or entry.get("kind") not in {"section", "lesson"}:
                    raise ValueError(f"Invalid TOC entry in {book.get('record_id')}")
        elif entries:
            raise ValueError(
                f"Non-extracted book must not have partial TOC entries: {book.get('record_id')}"
            )

    catalog_counts = manifest.get("catalog_inventory", {})
    standard = [b for b in inventory if b["collection"] == "standard_electronic_textbooks"]
    enriched = [b for b in inventory if b["collection"] == "enriched_textbooks"]

    if len(standard) != catalog_counts.get("standard_grade_book_cards"):
        raise ValueError("Standard textbook inventory count does not match manifest")
    if len(enriched) != catalog_counts.get("enriched_book_cards"):
        raise ValueError("Enriched textbook inventory count does not match manifest")
    if len(inventory) != catalog_counts.get("total_inventory_records"):
        raise ValueError("Total inventory record count does not match manifest")

    expected_statuses = {
        "standard_electronic_textbooks": catalog_counts.get("standard_toc_status_counts", {}),
        "enriched_textbooks": catalog_counts.get("enriched_toc_status_counts", {}),
    }
    for collection, expected in expected_statuses.items():
        actual = dict(status_counts.get(collection, Counter()))
        for status in set(actual) | set(expected):
            if actual.get(status, 0) != expected.get(status, 0):
                raise ValueError(
                    f"{collection} TOC status count mismatch for {status}: "
                    f"actual={actual.get(status, 0)}, expected={expected.get(status, 0)}"
                )


def validate_examples(
    examples: list[dict[str, Any]], seed_books: list[dict[str, Any]]
) -> None:
    example_ids = [item.get("id") for item in examples]
    if None in example_ids or len(example_ids) != len(set(example_ids)):
        raise ValueError("Learning item IDs must be present and unique")

    known_books = {book["record_id"] for book in seed_books}
    for item in examples:
        if not 1 <= int(item["grade"]) <= 11:
            raise ValueError(f"Invalid grade in example {item.get('id')}")
        if item["source_ref"]["book_record_id"] not in known_books:
            raise ValueError(f"Unknown book reference in example {item.get('id')}")
        if len(item["messages"]) < 3 or [m["role"] for m in item["messages"][:3]] != [
            "system", "user", "assistant"
        ]:
            raise ValueError(f"Expected system/user/assistant messages in {item.get('id')}")
        if item["provenance"]["textbook_text_copied"] is not False:
            raise ValueError(f"Textbook text must not be copied in {item.get('id')}")
        if item["review"]["status"] != "draft" or item["review"]["teacher_approved"] is not False:
            raise ValueError(f"Seed examples must remain unapproved drafts: {item.get('id')}")


def main() -> int:
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    subjects = json.loads((ROOT / "catalog" / "subjects.json").read_text(encoding="utf-8"))
    books = read_jsonl(BOOKS_FILE)
    inventory = read_jsonl(INVENTORY_FILE)
    examples = read_jsonl(EXAMPLES_FILE)

    validate_seed_books(books)
    validate_inventory(inventory, manifest)
    validate_examples(examples, books)

    if manifest["counts"]["book_records"] != len(books):
        raise ValueError("Manifest TOC seed count does not match books.jsonl")
    if manifest["counts"]["original_training_examples"] != len(examples):
        raise ValueError("Manifest training example count does not match JSONL")
    if len(subjects["subjects"]) != 26:
        raise ValueError("Expected 26 subject labels from portal filter")

    print(
        "PASS: "
        f"{len(books)} TOC seed records, "
        f"{len(inventory)} collection inventory records, "
        f"{len(examples)} original draft examples, "
        f"{len(subjects['subjects'])} subject labels."
    )
    print(
        "NOTE: structural validation only; 12 zero-page readers, one inaccessible reader, "
        "teacher approval, and rights review remain tracked separately."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
