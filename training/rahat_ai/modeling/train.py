"""Train and evaluate a small causal LM from a verified corpus export."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import tempfile
from typing import Any, Iterable

import torch
from torch.nn import functional as F
from torch.nn.utils.rnn import pad_sequence
from torch.utils.data import DataLoader, Dataset

from app.services.rahat_ai.corpus import manifest_path_for, read_jsonl, verify_export
from training.rahat_ai.tokenizer.metrics import verify_tokenizer_artifact
from training.rahat_ai.text_format import format_training_text
from .model import TinyCausalLM, TinyCausalLMConfig


class ModelTrainingError(ValueError):
    """A model training run cannot proceed safely."""


@dataclass(frozen=True, slots=True)
class ModelTrainingConfig:
    d_model: int
    n_heads: int
    n_layers: int
    max_seq_len: int
    epochs: int
    batch_size: int
    learning_rate: float = 3e-4
    weight_decay: float = 0.01
    dropout: float = 0.1
    seed: int = 42
    grad_clip_norm: float = 1.0
    device: str = "auto"

    def validate(self) -> None:
        for name in ("d_model", "n_heads", "n_layers", "max_seq_len", "epochs", "batch_size", "seed"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ModelTrainingError(f"{name} tam ədəd olmalıdır")
        if self.d_model <= 0 or self.n_heads <= 0 or self.d_model % self.n_heads:
            raise ModelTrainingError("d_model müsbət olmalı və n_heads-ə tam bölünməlidir")
        if self.n_layers <= 0 or self.max_seq_len <= 1 or self.epochs <= 0 or self.batch_size <= 0:
            raise ModelTrainingError("n_layers, epochs, batch_size və max_seq_len etibarlı olmalıdır")
        for name in ("learning_rate", "weight_decay", "dropout", "grad_clip_norm"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ModelTrainingError(f"{name} sonlu rəqəm olmalıdır")
        if self.learning_rate <= 0 or self.weight_decay < 0 or self.grad_clip_norm <= 0:
            raise ModelTrainingError("learning_rate/grad_clip_norm müsbət, weight_decay isə mənfi olmayan olmalıdır")
        if not 0 <= self.dropout < 1:
            raise ModelTrainingError("dropout 0 daxil olmaqla 1-dən kiçik olmalıdır")
        if self.device not in {"auto", "cpu", "cuda"}:
            raise ModelTrainingError("device auto, cpu və ya cuda olmalıdır")


class TokenChunkDataset(Dataset):
    def __init__(self, examples: list[dict[str, Any]]) -> None:
        self.examples = examples

    def __len__(self) -> int:
        return len(self.examples)

    def __getitem__(self, index: int) -> dict[str, Any]:
        return self.examples[index]


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _build_split_examples(dataset_path: Path, split: str, tokenizer: Any, max_seq_len: int,
                          bos_id: int, eos_id: int) -> tuple[list[dict[str, Any]], int]:
    examples: list[dict[str, Any]] = []
    record_ids: set[str] = set()
    for record in read_jsonl(dataset_path):
        if record.split != split:
            continue
        if record.review.status.value != "verified":
            raise ModelTrainingError(f"{record.record_id}: yalnız verified qeydlər təlimə daxil ola bilər")
        pieces = [piece for piece in (record.context, record.prompt, record.target) if piece]
        text = "\n".join(pieces)
        token_ids = [bos_id, *tokenizer.encode(text, add_special_tokens=False).ids, eos_id]
        record_ids.add(record.record_id)
        for start in range(0, len(token_ids) - 1, max_seq_len):
            chunk = token_ids[start : start + max_seq_len + 1]
            if len(chunk) < 2:
                continue
            examples.append({
                "record_id": record.record_id,
                "input_ids": chunk[:-1],
                "labels": chunk[1:],
            })
    return examples, len(record_ids)


def _collate(batch: list[dict[str, Any]], pad_id: int) -> dict[str, Any]:
    input_ids = pad_sequence(
        [torch.tensor(item["input_ids"], dtype=torch.long) for item in batch],
        batch_first=True,
        padding_value=pad_id,
    )
    labels = pad_sequence(
        [torch.tensor(item["labels"], dtype=torch.long) for item in batch],
        batch_first=True,
        padding_value=-100,
    )
    return {
        "input_ids": input_ids,
        "labels": labels,
        "record_ids": [item["record_id"] for item in batch],
    }


def _loader(examples: list[dict[str, Any]], batch_size: int, pad_id: int,
            *, shuffle: bool, seed: int) -> DataLoader:
    generator = torch.Generator()
    generator.manual_seed(seed)
    return DataLoader(
        TokenChunkDataset(examples),
        batch_size=batch_size,
        shuffle=shuffle,
        collate_fn=lambda batch: _collate(batch, pad_id),
        generator=generator if shuffle else None,
        num_workers=0,
    )


def _perplexity(loss: float) -> float | None:
    return math.exp(loss) if loss < 80 else None


def _evaluate(model: TinyCausalLM, loader: DataLoader, device: torch.device,
              vocab_size: int) -> dict[str, Any]:
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    total_correct = 0
    per_record: dict[str, dict[str, float]] = {}
    with torch.no_grad():
        for batch in loader:
            inputs = batch["input_ids"].to(device)
            labels = batch["labels"].to(device)
            logits = model(inputs)
            losses = F.cross_entropy(
                logits.reshape(-1, vocab_size),
                labels.reshape(-1),
                ignore_index=-100,
                reduction="none",
            ).reshape_as(labels)
            mask = labels.ne(-100)
            correct = logits.argmax(dim=-1).eq(labels) & mask
            total_loss += float(losses.sum().item())
            total_tokens += int(mask.sum().item())
            total_correct += int(correct.sum().item())

            for index, record_id in enumerate(batch["record_ids"]):
                count = int(mask[index].sum().item())
                if not count:
                    continue
                entry = per_record.setdefault(record_id, {"loss_sum": 0.0, "correct": 0.0, "tokens": 0.0})
                entry["loss_sum"] += float(losses[index].sum().item())
                entry["correct"] += float(correct[index].sum().item())
                entry["tokens"] += count

    if total_tokens == 0:
        raise ModelTrainingError("evaluation split-də ölçülə bilən token yoxdur")
    mean_loss = total_loss / total_tokens
    worst_records = []
    for record_id, values in per_record.items():
        count = int(values["tokens"])
        worst_records.append({
            "record_id": record_id,
            "token_count": count,
            "mean_loss": round(values["loss_sum"] / count, 6),
            "token_accuracy": round(values["correct"] / count, 6),
        })
    worst_records.sort(key=lambda item: item["mean_loss"], reverse=True)
    return {
        "loss": round(mean_loss, 8),
        "perplexity": _perplexity(mean_loss),
        "token_accuracy": round(total_correct / total_tokens, 8),
        "token_count": total_tokens,
        "record_count": len(per_record),
        "worst_records": worst_records[:20],
    }


def _write_json_atomic(path: Path, value: dict[str, Any]) -> None:
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", prefix=f".{path.name}.", suffix=".tmp",
            dir=path.parent, delete=False, encoding="utf-8",
        ) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def train_language_model(
    dataset_path: str | Path,
    tokenizer_path: str | Path,
    output_dir: str | Path,
    config: ModelTrainingConfig,
) -> dict[str, Any]:
    """Train a causal LM using train only; select by validation and report test."""
    config.validate()
    dataset = Path(dataset_path)
    tokenizer_file = Path(tokenizer_path)
    corpus_manifest = verify_export(dataset)
    tokenizer_manifest = verify_tokenizer_artifact(tokenizer_file, dataset)

    try:
        from tokenizers import Tokenizer
    except ImportError as exc:
        raise RuntimeError("Tokenizer paketini training/requirements.txt-dən quraşdırın") from exc

    tokenizer = Tokenizer.from_file(str(tokenizer_file))
    vocab_size = tokenizer.get_vocab_size(with_added_tokens=True)
    if vocab_size != tokenizer_manifest.get("actual_vocab_size"):
        raise ModelTrainingError("tokenizer vocab_size manifest ilə uyğun gəlmir")
    pad_id = tokenizer.token_to_id("[PAD]")
    bos_id = tokenizer.token_to_id("[BOS]")
    eos_id = tokenizer.token_to_id("[EOS]")
    if pad_id is None or bos_id is None or eos_id is None:
        raise ModelTrainingError("tokenizer [PAD], [BOS] və [EOS] tokenlərini daşımalıdır")

    split_data = {}
    for split in ("train", "validation", "test"):
        examples, record_count = _build_split_examples(
            dataset, split, tokenizer, config.max_seq_len, bos_id, eos_id
        )
        if not examples or not record_count:
            raise ModelTrainingError(f"{split} split boşdur; train/validation/test tələb olunur")
        split_data[split] = {"examples": examples, "record_count": record_count}

    if config.device == "cuda" and not torch.cuda.is_available():
        raise ModelTrainingError("CUDA istənildi, lakin əlçatan deyil")
    device = torch.device(
        "cuda" if config.device == "cuda" or (config.device == "auto" and torch.cuda.is_available()) else "cpu"
    )

    random.seed(config.seed)
    torch.manual_seed(config.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(config.seed)

    model_config = TinyCausalLMConfig(
        vocab_size=vocab_size,
        d_model=config.d_model,
        n_heads=config.n_heads,
        n_layers=config.n_layers,
        max_seq_len=config.max_seq_len,
        pad_token_id=pad_id,
        dropout=config.dropout,
    )
    model = TinyCausalLM(model_config).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=config.learning_rate,
        weight_decay=config.weight_decay,
    )
    train_loader = _loader(
        split_data["train"]["examples"], config.batch_size, pad_id,
        shuffle=True, seed=config.seed,
    )
    validation_loader = _loader(
        split_data["validation"]["examples"], config.batch_size, pad_id,
        shuffle=False, seed=config.seed,
    )
    test_loader = _loader(
        split_data["test"]["examples"], config.batch_size, pad_id,
        shuffle=False, seed=config.seed,
    )

    destination = Path(output_dir)
    if destination.exists() and any(destination.iterdir()):
        raise ModelTrainingError("çıxış qovluğu boş olmalıdır; mövcud artefaktların üzərinə yazılmır")
    destination.mkdir(parents=True, exist_ok=True)
    checkpoint_path = destination / "best_checkpoint.pt"
    history: list[dict[str, Any]] = []
    best_validation_loss = float("inf")
    best_epoch = 0
    best_state: dict[str, torch.Tensor] | None = None

    for epoch in range(1, config.epochs + 1):
        model.train()
        epoch_loss_sum = 0.0
        epoch_tokens = 0
        for batch in train_loader:
            inputs = batch["input_ids"].to(device)
            labels = batch["labels"].to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(inputs)
            loss = F.cross_entropy(
                logits.reshape(-1, vocab_size),
                labels.reshape(-1),
                ignore_index=-100,
            )
            if not torch.isfinite(loss):
                raise ModelTrainingError("təlim loss qeyri-sonludur")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), config.grad_clip_norm)
            optimizer.step()
            token_count = int(labels.ne(-100).sum().item())
            epoch_loss_sum += float(loss.item()) * token_count
            epoch_tokens += token_count

        if epoch_tokens == 0:
            raise ModelTrainingError("train split-də təlim tokeni yoxdur")
        train_loss = epoch_loss_sum / epoch_tokens
        validation_metrics = _evaluate(model, validation_loader, device, vocab_size)
        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 8),
            "validation_loss": validation_metrics["loss"],
            "validation_perplexity": validation_metrics["perplexity"],
            "validation_token_accuracy": validation_metrics["token_accuracy"],
            "validation_token_count": validation_metrics["token_count"],
        })

        if validation_metrics["loss"] < best_validation_loss:
            best_validation_loss = validation_metrics["loss"]
            best_epoch = epoch
            best_state = {
                key: value.detach().cpu().clone()
                for key, value in model.state_dict().items()
            }
            checkpoint = {
                "checkpoint_version": "1.0",
                "model_state_dict": best_state,
                "model_config": model.config_dict(),
                "training_config": asdict(config),
                "best_epoch": best_epoch,
                "best_validation_loss": best_validation_loss,
                "dataset_sha256": corpus_manifest.dataset_sha256,
                "tokenizer_sha256": tokenizer_manifest["tokenizer_sha256"],
            }
            temporary_checkpoint = destination / ".best_checkpoint.tmp"
            torch.save(checkpoint, temporary_checkpoint)
            os.replace(temporary_checkpoint, checkpoint_path)

    if best_state is None:
        raise ModelTrainingError("validation nəticəsi əsasında checkpoint seçilmədi")
    model.load_state_dict(best_state)
    test_metrics = _evaluate(model, test_loader, device, vocab_size)

    history_path = destination / "training_history.json"
    _write_json_atomic(history_path, {"history": history})
    error_path = destination / "test_error_analysis.json"
    _write_json_atomic(error_path, {
        "dataset_sha256": corpus_manifest.dataset_sha256,
        "checkpoint_epoch": best_epoch,
        "worst_records": test_metrics["worst_records"],
    })

    manifest = {
        "manifest_version": "1.0",
        "architecture": "TinyCausalLM",
        "model_config": model.config_dict(),
        "training_config": asdict(config),
        "parameter_count": model.parameter_count(),
        "train_record_count": split_data["train"]["record_count"],
        "validation_record_count": split_data["validation"]["record_count"],
        "test_record_count": split_data["test"]["record_count"],
        "train_chunk_count": len(split_data["train"]["examples"]),
        "validation_chunk_count": len(split_data["validation"]["examples"]),
        "test_chunk_count": len(split_data["test"]["examples"]),
        "best_epoch": best_epoch,
        "best_validation_loss": best_validation_loss,
        "test_metrics": {
            key: value for key, value in test_metrics.items() if key != "worst_records"
        },
        "dataset_sha256": corpus_manifest.dataset_sha256,
        "corpus_manifest_sha256": _sha256_file(manifest_path_for(dataset)),
        "tokenizer_sha256": tokenizer_manifest["tokenizer_sha256"],
        "tokenizer_manifest_sha256": _sha256_file(
            tokenizer_file.with_name("tokenizer_manifest.json")
        ),
        "checkpoint_sha256": _sha256_file(checkpoint_path),
        "torch_version": torch.__version__,
        "device_used": str(device),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _write_json_atomic(destination / "model_manifest.json", manifest)
    return manifest


def verify_model_artifact(
    output_dir: str | Path,
    dataset_path: str | Path,
    tokenizer_path: str | Path,
) -> dict[str, Any]:
    """Verify checkpoint hash and exact dataset/tokenizer lineage."""
    directory = Path(output_dir)
    manifest_path = directory / "model_manifest.json"
    checkpoint_path = directory / "best_checkpoint.pt"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ModelTrainingError(f"model manifest oxuna bilmədi: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("manifest_version") != "1.0":
        raise ModelTrainingError("model manifest formatı yanlışdır")
    if manifest.get("checkpoint_sha256") != _sha256_file(checkpoint_path):
        raise ModelTrainingError("checkpoint SHA-256 manifest ilə uyğun gəlmir")
    corpus_manifest = verify_export(dataset_path)
    tokenizer_manifest = verify_tokenizer_artifact(tokenizer_path, dataset_path)
    if manifest.get("dataset_sha256") != corpus_manifest.dataset_sha256:
        raise ModelTrainingError("checkpoint başqa dataset versiyasına bağlıdır")
    if manifest.get("tokenizer_sha256") != tokenizer_manifest.get("tokenizer_sha256"):
        raise ModelTrainingError("checkpoint başqa tokenizer versiyasına bağlıdır")
    if manifest.get("corpus_manifest_sha256") != _sha256_file(manifest_path_for(dataset_path)):
        raise ModelTrainingError("checkpoint corpus audit manifest versiyası ilə uyğun gəlmir")
    if manifest.get("tokenizer_manifest_sha256") != _sha256_file(
        Path(tokenizer_path).with_name("tokenizer_manifest.json")
    ):
        raise ModelTrainingError("checkpoint tokenizer manifest versiyası ilə uyğun gəlmir")
    return manifest
