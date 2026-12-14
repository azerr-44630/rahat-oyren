#!/usr/bin/env python3
"""Validate the Rahat Öyrən e-Derslik catalog JSONL without third-party packages."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "curriculum_catalog" / "catalog.az.jsonl"
REQUIRED = {
    "record_id", "source", "grade", "subject", "language", "book_title",
    "toc_sections", "completeness", "rights_status", "dataset_scope",
}
VALID_LANGUAGES = {"AZE", "RUS", "OTHER"}
VALID_COMPLETENESS = {"complete", "partial", "metadata_only", "unverified"}
VALID_RIGHTS = {"review_required", "permission_confirmed", "public_domain", "metadata_only"}


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    if not DATA.is_file():
        fail(f"Dataset file not found: {DATA}")

    seen_ids: set[str] = set()
    seen_source_variants: set[tuple[str, str]] = set()
    count = 0

    for line_number, raw in enumerate(DATA.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            fail(f"line {line_number}: invalid JSON: {exc}")

        if not isinstance(item, dict):
            fail(f"line {line_number}: record must be an object")
        missing = REQUIRED - item.keys()
        if missing:
            fail(f"line {line_number}: missing fields: {sorted(missing)}")
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]+", item["record_id"]):
            fail(f"line {line_number}: invalid record_id")
        if item["record_id"] in seen_ids:
            fail(f"line {line_number}: duplicate record_id {item['record_id']}")
        seen_ids.add(item["record_id"])

        source = item["source"]
        if not isinstance(source, dict) or source.get("provider") != "e-derslik.edu.az":
            fail(f"line {line_number}: unsupported source provider")
        book_id = str(source.get("book_id", ""))
        if not book_id.isdigit():
            fail(f"line {line_number}: source.book_id must be numeric")
        parsed_url = urlparse(str(source.get("url", "")))
        if parsed_url.scheme != "https" or parsed_url.netloc not in {"e-derslik.edu.az", "www.e-derslik.edu.az"}:
            fail(f"line {line_number}: source URL must point to e-derslik.edu.az")
        if (book_id, item["record_id"]) in seen_source_variants:
            fail(f"line {line_number}: duplicate source variant")
        seen_source_variants.add((book_id, item["record_id"]))

        if not isinstance(item["grade"], int) or not 1 <= item["grade"] <= 11:
            fail(f"line {line_number}: grade must be between 1 and 11")
        if item["language"] not in VALID_LANGUAGES:
            fail(f"line {line_number}: invalid language")
        if item["completeness"] not in VALID_COMPLETENESS:
            fail(f"line {line_number}: invalid completeness")
        if item["rights_status"] not in VALID_RIGHTS:
            fail(f"line {line_number}: invalid rights_status")
        if item["dataset_scope"] != "catalog_metadata_and_toc_headings":
            fail(f"line {line_number}: unexpected dataset_scope")

        sections = item["toc_sections"]
        if not isinstance(sections, list):
            fail(f"line {line_number}: toc_sections must be an array")
        for section in sections:
            if not isinstance(section, dict) or not isinstance(section.get("title"), str):
                fail(f"line {line_number}: each section requires a title")
            topics = section.get("topics")
            if not isinstance(topics, list) or any(not isinstance(t, str) or not t.strip() for t in topics):
                fail(f"line {line_number}: section topics must be non-empty strings")

        count += 1

    if count == 0:
        fail("dataset contains no records")
    print(f"OK: validated {count} curriculum catalog records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
