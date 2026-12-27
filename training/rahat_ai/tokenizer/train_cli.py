"""CLI: python -m training.rahat_ai.tokenizer.train"""
from __future__ import annotations

import argparse
import json

from .train import train_bpe_tokenizer


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a BPE tokenizer from verified Rahat AI JSONL.")
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--vocab-size", type=int, required=True)
    parser.add_argument("--min-frequency", type=int, default=2)
    args = parser.parse_args()
    result = train_bpe_tokenizer(
        args.dataset,
        args.output_dir,
        vocab_size=args.vocab_size,
        min_frequency=args.min_frequency,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
