"""CLI for offline evaluation of a held-out Rahat AI benchmark."""
from __future__ import annotations

import argparse
import json

from .behavioral import run_evaluation


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate saved model responses against a held-out Rahat AI benchmark."
    )
    parser.add_argument("--benchmark", required=True, help="evaluation-only benchmark JSON")
    parser.add_argument("--responses", required=True, help="model responses JSONL")
    parser.add_argument("--output", required=True, help="new report JSON path")
    args = parser.parse_args()
    report = run_evaluation(args.benchmark, args.responses, args.output)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
