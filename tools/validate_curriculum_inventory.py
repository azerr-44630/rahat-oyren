#!/usr/bin/env python3
"""Validate the e-Dərslik portal inventory JSONL using only Python stdlib."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

DATA = Path(__file__).resolve().parents[1] / "data/curriculum_catalog/inventory.az-ru.jsonl"

def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(1)

def main() -> int:
    if not DATA.is_file():
        fail(f"Inventory file not found: {DATA}")
    seen: set[str] = set()
    count = 0
    for line_no, raw in enumerate(DATA.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError as exc:
            fail(f"line {line_no}: invalid JSON: {exc}")
        required = {"record_id","grade","language","book_title","portal_book_id","book_card_url","source_catalog_url","catalog_type","enrichment_filter","inventory_status","toc_status"}
        if not isinstance(row, dict) or required - row.keys():
            fail(f"line {line_no}: record missing required fields")
        parts = row["record_id"].split(".")
        if len(parts) != 5 or parts[0] != "edarslik" or parts[1] != "portal" or not parts[2].startswith("g") or not parts[2][1:].isdigit() or not 1 <= int(parts[2][1:]) <= 11 or parts[3] not in {"aze", "rus"} or not parts[4].isdigit():
            fail(f"line {line_no}: invalid record_id")
        if row["record_id"] in seen:
            fail(f"line {line_no}: duplicate record_id {row['record_id']}")
        seen.add(row["record_id"])
        if not isinstance(row["grade"], int) or not 1 <= row["grade"] <= 11:
            fail(f"line {line_no}: grade outside 1..11")
        if row["language"] not in {"AZE","RUS"}:
            fail(f"line {line_no}: unsupported language")
        if not str(row["portal_book_id"]).isdigit():
            fail(f"line {line_no}: invalid portal_book_id")
        if not row["book_title"].strip():
            fail(f"line {line_no}: empty book title")
        for field in ("book_card_url","source_catalog_url"):
            parsed = urlparse(row[field])
            if parsed.scheme != "https" or parsed.netloc not in {"www.e-derslik.edu.az","e-derslik.edu.az"}:
                fail(f"line {line_no}: {field} must use e-derslik.edu.az")
        if f"book.php?id={row['portal_book_id']}" not in row["book_card_url"]:
            fail(f"line {line_no}: book card URL/id mismatch")
        if row["catalog_type"] != "Dərslik" or row["enrichment_filter"] != "all":
            fail(f"line {line_no}: unexpected catalog scope")
        if row["inventory_status"] != "listed_in_portal":
            fail(f"line {line_no}: unexpected inventory status")
        if row["toc_status"] not in {"not_yet_extracted","extracted_partial","extracted_complete","reader_unavailable"}:
            fail(f"line {line_no}: invalid toc_status")
        count += 1
    if count == 0:
        fail("inventory is empty")
    print(f"OK: validated {count} e-Dərslik inventory records")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
