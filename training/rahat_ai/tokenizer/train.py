"""Train a configurable BPE tokenizer from a verified corpus export."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Iterator

from app.services.rahat_ai.corpus import manifest_path_for, read_jsonl, verify_export
from training.rahat_ai.text_format import format_training_text


SPECIAL_TOKENS = ("[PAD]", "[UNK]", "[BOS]", "[EOS]")


class TokenizerTrainingError(ValueError):
    """A tokenizer training run cannot proceed safely."""


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _training_texts(dataset_path: Path, count: dict[str, int]) -> Iterator[str]:
    for record in read_jsonl(dataset_path):
        if record.split != "train":
            continue
        pieces = [piece for piece in (record.context, record.prompt, record.target) if piece]
        text = "\n".join(pieces)
        if text.strip():
            count["records"] += 1
            yield text


def train_bpe_tokenizer(
    dataset_path: str | Path,
    output_dir: str | Path,
    *,
    vocab_size: int,
    min_frequency: int = 2,
) -> dict[str, object]:
    """Train BPE on train-split records only; validation/test remain unseen."""
    if isinstance(vocab_size, bool) or not isinstance(vocab_size, int) or vocab_size <= len(SPECIAL_TOKENS):
        raise TokenizerTrainingError(
            f"vocab_size {len(SPECIAL_TOKENS) + 1} və ya daha böyük tam ədəd olmalıdır"
        )
    if isinstance(min_frequency, bool) or not isinstance(min_frequency, int) or min_frequency <= 0:
        raise TokenizerTrainingError("min_frequency müsbət tam ədəd olmalıdır")

    dataset = Path(dataset_path)
    corpus_manifest = verify_export(dataset)
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    tokenizer_path = destination / "tokenizer.json"
    manifest_path = destination / "tokenizer_manifest.json"
    if tokenizer_path.exists() or manifest_path.exists():
        raise TokenizerTrainingError("tokenizer artefaktları artıq mövcuddur; yeni versiya qovluğu seçin")

    try:
        from tokenizers import Tokenizer, decoders, models, normalizers, pre_tokenizers, trainers
        import tokenizers
    except ImportError as exc:
        raise RuntimeError(
            "Tokenizer təlimi üçün training/requirements.txt paketlərini quraşdırın"
        ) from exc

    tokenizer = Tokenizer(models.BPE(unk_token="[UNK]"))
    tokenizer.normalizer = normalizers.NFC()
    tokenizer.pre_tokenizer = pre_tokenizers.Metaspace()
    tokenizer.decoder = decoders.Metaspace()
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        min_frequency=min_frequency,
        special_tokens=list(SPECIAL_TOKENS),
    )

    count = {"records": 0}
    try:
        tokenizer.train_from_iterator(
            _training_texts(dataset, count),
            trainer=trainer,
        )
    except Exception as exc:
        raise TokenizerTrainingError(f"BPE tokenizer təlimi uğursuz oldu: {exc}") from exc
    if count["records"] == 0:
        raise TokenizerTrainingError("train split-də təlim üçün verified qeyd yoxdur")

    actual_vocab_size = tokenizer.get_vocab_size(with_added_tokens=True)
    staged_tokenizer: Path | None = None
    staged_manifest: Path | None = None
    tokenizer_published = False
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            prefix=".tokenizer.",
            suffix=".tmp",
            dir=destination,
            delete=False,
            encoding="utf-8",
        ) as staged:
            staged_tokenizer = Path(staged.name)
            tokenizer.save(str(staged_tokenizer))

        tokenizer_sha = _sha256_file(staged_tokenizer)
        manifest = {
            "manifest_version": "1.0",
            "algorithm": "BPE",
            "normalizer": "Unicode NFC",
            "pre_tokenizer": "Metaspace",
            "training_split": "train",
            "training_record_count": count["records"],
            "requested_vocab_size": vocab_size,
            "actual_vocab_size": actual_vocab_size,
            "min_frequency": min_frequency,
            "special_tokens": list(SPECIAL_TOKENS),
            "tokenizers_library_version": tokenizers.__version__,
            "dataset_sha256": corpus_manifest.dataset_sha256,
            "corpus_manifest_sha256": _sha256_file(manifest_path_for(dataset)),
            "license_refs": list(corpus_manifest.license_refs),
            "source_ids": list(corpus_manifest.source_ids),
            "corpus_schema_version": corpus_manifest.corpus_schema_version,
            "normalization_contract_version": corpus_manifest.normalization_contract_version,
            "tokenizer_sha256": tokenizer_sha,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        with tempfile.NamedTemporaryFile(
            mode="w",
            prefix=".tokenizer-manifest.",
            suffix=".tmp",
            dir=destination,
            delete=False,
            encoding="utf-8",
        ) as staged:
            staged_manifest = Path(staged.name)
            json.dump(manifest, staged, ensure_ascii=False, sort_keys=True, indent=2)
            staged.write("\n")
            staged.flush()
            os.fsync(staged.fileno())

        os.replace(staged_tokenizer, tokenizer_path)
        staged_tokenizer = None
        tokenizer_published = True
        os.replace(staged_manifest, manifest_path)
        staged_manifest = None
        return manifest
    except Exception:
        if tokenizer_published and not manifest_path.exists():
            tokenizer_path.unlink(missing_ok=True)
        raise
    finally:
        if staged_tokenizer is not None:
            staged_tokenizer.unlink(missing_ok=True)
        if staged_manifest is not None:
            staged_manifest.unlink(missing_ok=True)
