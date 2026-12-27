"""CLI: python -m training.rahat_ai.tokenizer.measure"""
from __future__ import annotations

import argparse
import json

from .metrics import measure_exported_corpus, write_measurement_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure a tokenizer on a verified Rahat AI corpus export.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--tokenizer", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-tokens", type=int, nargs="*", default=None)
    args = parser.parse_args()
    report = measure_exported_corpus(
        args.dataset,
        args.tokenizer,
        max_tokens=args.max_tokens,
    )
    write_measurement_report(report, args.output)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
