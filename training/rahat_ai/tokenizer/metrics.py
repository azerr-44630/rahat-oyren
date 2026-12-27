"""Tokenizer evaluation metrics for an audited Rahat AI corpus export."""
from __future__ import annotations

from math import ceil
from pathlib import Path
from typing import Any, Iterable, Protocol
import hashlib
import json

from app.services.rahat_ai.corpus import CorpusRecord, manifest_path_for, read_jsonl, verify_export
from training.rahat_ai.text_format import format_training_text


class EncodingLike(Protocol):
    ids: list[int]


class TokenizerLike(Protocol):
    def encode(self, text: str) -> EncodingLike: ...
    def token_to_id(self, token: str) -> int | None: ...
    def get_vocab_size(self, with_added_tokens: bool = True) -> int: ...


def _validate_limits(max_tokens: Iterable[int] | None) -> tuple[int, ...]:
    if max_tokens is None:
        return ()
    values = tuple(max_tokens)
    if any(isinstance(value, bool) or not isinstance(value, int) or value <= 0 for value in values):
        raise ValueError("max_tokens dəyərləri müsbət tam ədədlər olmalıdır")
    if len(set(values)) != len(values):
        raise ValueError("max_tokens təkrar dəyər daşıya bilməz")
    return tuple(sorted(values))


def _percentile(sorted_values: list[int], quantile: float) -> int:
    if not sorted_values:
        return 0
    index = max(0, ceil(quantile * len(sorted_values)) - 1)
    return sorted_values[index]


def _length_distribution(lengths: list[int]) -> dict[str, int | float]:
    ordered = sorted(lengths)
    if not ordered:
        return {
            "min": 0, "max": 0, "mean": 0.0,
            "p50": 0, "p90": 0, "p95": 0, "p99": 0,
        }
    return {
        "min": ordered[0],
        "max": ordered[-1],
        "mean": round(sum(ordered) / len(ordered), 4),
        "p50": _percentile(ordered, 0.50),
        "p90": _percentile(ordered, 0.90),
        "p95": _percentile(ordered, 0.95),
        "p99": _percentile(ordered, 0.99),
    }


def _truncation_metrics(lengths: list[int], limits: tuple[int, ...]) -> dict[str, dict[str, int | float]]:
    total_tokens = sum(lengths)
    result: dict[str, dict[str, int | float]] = {}
    for limit in limits:
        truncated_records = sum(length > limit for length in lengths)
        tokens_removed = sum(max(0, length - limit) for length in lengths)
        result[str(limit)] = {
            "max_tokens": limit,
            "truncated_records": truncated_records,
            "truncation_rate": round(truncated_records / len(lengths), 6) if lengths else 0.0,
            "tokens_removed": tokens_removed,
            "token_loss_rate": round(tokens_removed / total_tokens, 6) if total_tokens else 0.0,
        }
    return result


def measure_records(
    records: Iterable[CorpusRecord],
    tokenizer: TokenizerLike,
    *,
    max_tokens: Iterable[int] | None = None,
) -> dict[str, Any]:
    """Measure token lengths, unknown-token rate, and candidate truncation limits.

    Original record text is measured; normalization v1 is not applied to model
    input. The corpus reader/export verifier is responsible for provenance and
    review gates before this function is called on production data.
    """
    limits = _validate_limits(max_tokens)
    unknown_id = tokenizer.token_to_id("[UNK]")
    by_split: dict[str, dict[str, Any]] = {}
    all_lengths: list[int] = []
    total_unknown = 0
    total_tokens = 0
    record_count = 0

    for record in records:
        pieces = [piece for piece in (record.context, record.prompt, record.target) if piece]
        text = "\n".join(pieces)
        ids = list(tokenizer.encode(text).ids)
        length = len(ids)
        unknown_count = sum(token_id == unknown_id for token_id in ids) if unknown_id is not None else 0

        bucket = by_split.setdefault(
            record.split,
            {"lengths": [], "unknown_tokens": 0, "total_tokens": 0, "records": 0},
        )
        bucket["lengths"].append(length)
        bucket["unknown_tokens"] += unknown_count
        bucket["total_tokens"] += length
        bucket["records"] += 1

        all_lengths.append(length)
        total_unknown += unknown_count
        total_tokens += length
        record_count += 1

    if record_count == 0:
        raise ValueError("tokenizer ölçməsi üçün korpus boş ola bilməz")

    split_report: dict[str, Any] = {}
    for split, bucket in sorted(by_split.items()):
        lengths = bucket["lengths"]
        split_report[split] = {
            "record_count": bucket["records"],
            "total_tokens": bucket["total_tokens"],
            "unk_count": bucket["unknown_tokens"],
            "unk_rate": (
                round(bucket["unknown_tokens"] / bucket["total_tokens"], 8)
                if unknown_id is not None and bucket["total_tokens"] else (0.0 if unknown_id is not None else None)
            ),
            "length_distribution": _length_distribution(lengths),
            "truncation": _truncation_metrics(lengths, limits),
        }

    vocab_size = tokenizer.get_vocab_size(with_added_tokens=True)
    if isinstance(vocab_size, bool) or not isinstance(vocab_size, int) or vocab_size <= 0:
        raise ValueError("tokenizer vocab_size müsbət tam ədəd olmalıdır")

    return {
        "report_version": "1.0",
        "record_count": record_count,
        "tokenizer_vocab_size": vocab_size,
        "unk_token_available": unknown_id is not None,
        "unk_count": total_unknown,
        "total_tokens": total_tokens,
        "unk_rate": (
            round(total_unknown / total_tokens, 8)
            if unknown_id is not None and total_tokens else (0.0 if unknown_id is not None else None)
        ),
        "length_distribution": _length_distribution(all_lengths),
        "truncation": _truncation_metrics(all_lengths, limits),
        "by_split": split_report,
    }


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_tokenizer_artifact(
    tokenizer_path: str | Path,
    dataset_path: str | Path,
    *,
    corpus_manifest: Any | None = None,
) -> dict[str, Any]:
    """Verify tokenizer manifest hashes and its link to the supplied corpus."""
    tokenizer_file = Path(tokenizer_path)
    dataset = Path(dataset_path)
    manifest_file = tokenizer_file.with_name("tokenizer_manifest.json")
    try:
        manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"tokenizer manifest oxuna bilmədi: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("manifest_version") != "1.0":
        raise ValueError("tokenizer manifest formatı və ya versiyası yanlışdır")
    if manifest.get("tokenizer_sha256") != _sha256_file(tokenizer_file):
        raise ValueError("tokenizer SHA-256 manifest ilə uyğun gəlmir")

    corpus_manifest = corpus_manifest or verify_export(dataset)
    if manifest.get("dataset_sha256") != corpus_manifest.dataset_sha256:
        raise ValueError("tokenizer başqa corpus dataset versiyasına bağlıdır")
    expected_corpus_manifest_hash = _sha256_file(manifest_path_for(dataset))
    if manifest.get("corpus_manifest_sha256") != expected_corpus_manifest_hash:
        raise ValueError("tokenizer corpus audit manifest versiyası ilə uyğun gəlmir")
    return manifest


def measure_exported_corpus(
    dataset_path: str | Path,
    tokenizer_path: str | Path,
    *,
    max_tokens: Iterable[int] | None = None,
) -> dict[str, Any]:
    """Load a local tokenizer and measure only a hash-verified corpus export."""
    dataset = Path(dataset_path)
    tokenizer_file = Path(tokenizer_path)
    corpus_manifest = verify_export(dataset)
    tokenizer_manifest = verify_tokenizer_artifact(
        tokenizer_file, dataset, corpus_manifest=corpus_manifest
    )
    try:
        from tokenizers import Tokenizer
    except ImportError as exc:
        raise RuntimeError(
            "Tokenizer ölçməsi üçün training/requirements.txt paketlərini quraşdırın"
        ) from exc

    tokenizer = Tokenizer.from_file(str(tokenizer_file))
    if tokenizer.get_vocab_size(with_added_tokens=True) != tokenizer_manifest.get("actual_vocab_size"):
        raise ValueError("tokenizer vocab_size manifest ilə uyğun gəlmir")
    report = measure_records(read_jsonl(dataset), tokenizer, max_tokens=max_tokens)
    report.update({
        "dataset_sha256": corpus_manifest.dataset_sha256,
        "corpus_manifest_sha256": _sha256_file(manifest_path_for(dataset)),
        "corpus_schema_version": corpus_manifest.corpus_schema_version,
        "normalization_contract_version": corpus_manifest.normalization_contract_version,
        "tokenizer_sha256": _sha256_file(tokenizer_file),
        "tokenizer_manifest_sha256": _sha256_file(
            tokenizer_file.with_name("tokenizer_manifest.json")
        ),
        "tokenizer_manifest_version": tokenizer_manifest["manifest_version"],
        "tokenizer_file": tokenizer_file.name,
    })
    return report


def write_measurement_report(report: dict[str, Any], output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
