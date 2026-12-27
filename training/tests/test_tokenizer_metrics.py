from dataclasses import dataclass

import pytest

from app.services.rahat_ai.corpus import CorpusRecord, LicenseRef, SourceType
from training.rahat_ai.tokenizer.metrics import measure_records


@dataclass
class FakeEncoding:
    ids: list[int]


class FakeTokenizer:
    def __init__(self, token_map=None, unk_id=0, vocab_size=32):
        self.token_map = token_map or {}
        self.unk_id = unk_id
        self.vocab_size = vocab_size

    def encode(self, text):
        ids = []
        for token in text.split():
            ids.append(self.token_map.get(token, self.unk_id))
        return FakeEncoding(ids)

    def token_to_id(self, token):
        return self.unk_id if token == "[UNK]" else None

    def get_vocab_size(self, with_added_tokens=True):
        return self.vocab_size


def _record(record_id, split, prompt, target, context=None):
    return CorpusRecord(
        record_id=record_id,
        prompt=prompt,
        target=target,
        source_id="source-1",
        topic_id="math",
        lesson_id="lesson-1",
        group_id=record_id,
        split=split,
        source_type=SourceType.HUMAN,
        license=LicenseRef("CC-BY-4.0", "4.0"),
        context=context,
    )


def test_measurement_reports_unk_rate_and_length_distribution():
    tokenizer = FakeTokenizer({"Sual:": 3, "Cavab:": 4, "sual": 1, "cavab": 2})
    report = measure_records(
        [
            _record("r1", "train", "sual", "cavab"),
            _record("r2", "validation", "sual namelum", "cavab"),
        ],
        tokenizer,
    )
    assert report["record_count"] == 2
    assert report["tokenizer_vocab_size"] == 32
    assert report["unk_count"] == 1
    assert report["total_tokens"] == 9
    assert report["unk_rate"] == 0.11111111
    assert report["length_distribution"]["p50"] == 4
    assert report["by_split"]["validation"]["unk_rate"] == 0.2


def test_measurement_reports_truncation_for_each_candidate_limit():
    report = measure_records(
        [
            _record("r1", "train", "a b c d", "e"),
            _record("r2", "test", "a b", "c"),
        ],
        FakeTokenizer({"a": 1, "b": 2, "c": 3, "d": 4, "e": 5}),
        max_tokens=[2, 4],
    )
    assert report["truncation"]["2"]["truncated_records"] == 2
    assert report["truncation"]["2"]["tokens_removed"] == 8
    assert report["truncation"]["4"]["truncated_records"] == 2
    assert report["truncation"]["4"]["tokens_removed"] == 4
    assert report["by_split"]["train"]["truncation"]["4"]["truncated_records"] == 1


def test_measurement_handles_tokenizer_without_unknown_token():
    class NoUnkTokenizer(FakeTokenizer):
        def token_to_id(self, token):
            return None

    report = measure_records(
        [_record("r1", "train", "sual", "cavab")],
        NoUnkTokenizer(),
    )
    assert report["unk_token_available"] is False
    assert report["unk_rate"] is None
    assert report["unk_count"] == 0


def test_measurement_rejects_empty_records():
    with pytest.raises(ValueError, match="boş ola bilməz"):
        measure_records([], FakeTokenizer())


@pytest.mark.parametrize("limits", [[0], [-1], [True], [2, 2], ["512"]])
def test_measurement_rejects_invalid_max_token_candidates(limits):
    with pytest.raises(ValueError):
        measure_records(
            [_record("r1", "train", "sual", "cavab")],
            FakeTokenizer(),
            max_tokens=limits,
        )
