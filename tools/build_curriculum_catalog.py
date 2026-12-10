#!/usr/bin/env python3
"""Build or check the joined grade-title-TOC JSONL view."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "curriculum_catalog"
INVENTORY = BASE / "inventory.az-ru.jsonl"
TOC = BASE / "catalog.az.jsonl"
OUTPUT = BASE / "catalog.az-ru.jsonl"

def read_jsonl(path: Path) -> list[dict]:
    rows = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path.name}:{line_no}: {exc}") from exc
        if not isinstance(value, dict):
            raise ValueError(f"{path.name}:{line_no}: expected object")
        rows.append(value)
    return rows

def build() -> str:
    inventory = read_jsonl(INVENTORY)
    toc_rows = read_jsonl(TOC)
    toc_by_id = {}
    for row in toc_rows:
        book_id = str(row["source"]["book_id"])
        if book_id in toc_by_id:
            raise ValueError(f"duplicate TOC source book_id: {book_id}")
        toc_by_id[book_id] = row
    joined = []
    for row in inventory:
        book_id = str(row["portal_book_id"])
        toc = toc_by_id.get(book_id)
        joined.append({
            "record_id": row["record_id"],
            "grade": row["grade"],
            "book_title": row["book_title"],
            "language": row["language"],
            "portal_book_id": book_id,
            "book_card_url": row["book_card_url"],
            "toc_sections": toc["toc_sections"] if toc else [],
            "toc_status": "extracted_partial" if toc else row["toc_status"],
            "toc_source_url": toc["source"]["url"] if toc else None,
            "rights_status": "review_required",
            "dataset_scope": "catalog_metadata_and_toc_headings",
        })
    return "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in joined)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="fail if the committed output differs from generated data")
    args = parser.parse_args()
    generated = build()
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != generated:
            print("ERROR: joined catalog is stale; regenerate with python tools/build_curriculum_catalog.py", file=sys.stderr)
            return 1
        print("OK: joined catalog matches inventory and TOC sources")
        return 0
    OUTPUT.write_text(generated, encoding="utf-8")
    print(f"Built {len(generated.splitlines())} joined catalog records")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
