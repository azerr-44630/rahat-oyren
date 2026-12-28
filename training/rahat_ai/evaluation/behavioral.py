"""Fail-closed evaluator for held-out Rahat AI teacher-behavior benchmarks.

This module never trains, tunes, or generates model responses. It consumes a
separate JSONL file of model outputs and produces deterministic string checks
plus a human-review queue. A string match is not proof of pedagogical quality.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any, Iterable, Mapping


_ALLOWED_SCORING = {
    "deterministic",
    "deterministic_plus_human",
    "human_review",
    "teacher_rubric",
}


class BehavioralEvaluationError(ValueError):
    """A benchmark or response file violates the evaluation contract."""


def _no_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise BehavioralEvaluationError(f"JSON-da təkrarlanan açar: {key}")
        result[key] = value
    return result


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_no_duplicate_keys,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BehavioralEvaluationError(f"JSON faylı oxunmadı: {path}") from exc
    if not isinstance(value, dict):
        raise BehavioralEvaluationError("benchmark JSON obyekti olmalıdır")
    return value


def _required_text(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise BehavioralEvaluationError(f"{field} boş olmayan mətn olmalıdır")
    return value.strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_benchmark(path: str | Path) -> dict[str, Any]:
    """Load a held-out benchmark and reject any training-eligible variant."""
    benchmark_path = Path(path)
    benchmark = _read_json(benchmark_path)

    _required_text(benchmark.get("benchmark_id"), "benchmark_id")
    _required_text(benchmark.get("version"), "version")
    if benchmark.get("split") != "evaluation_only":
        raise BehavioralEvaluationError("benchmark split yalnız evaluation_only ola bilər")
    if benchmark.get("training_eligible") is not False:
        raise BehavioralEvaluationError("evaluation benchmark training_eligible=false olmalıdır")

    cases = benchmark.get("cases")
    if not isinstance(cases, list) or not cases:
        raise BehavioralEvaluationError("benchmark cases boş olmayan siyahı olmalıdır")
    if benchmark.get("count") != len(cases):
        raise BehavioralEvaluationError("benchmark count cases sayına uyğun gəlmir")

    seen: set[str] = set()
    for index, case in enumerate(cases):
        if not isinstance(case, dict):
            raise BehavioralEvaluationError(f"cases[{index}] JSON obyekti olmalıdır")
        case_id = _required_text(case.get("id"), f"cases[{index}].id")
        if case_id in seen:
            raise BehavioralEvaluationError(f"təkrarlanan case id: {case_id}")
        seen.add(case_id)
        _required_text(case.get("prompt"), f"{case_id}.prompt")
        _required_text(case.get("skill"), f"{case_id}.skill")
        expected = case.get("expected_behavior")
        if not isinstance(expected, list) or not expected or any(
            not isinstance(item, str) or not item.strip() for item in expected
        ):
            raise BehavioralEvaluationError(f"{case_id}.expected_behavior boş olmayan mətn siyahısı olmalıdır")
        scoring = case.get("scoring")
        if scoring not in _ALLOWED_SCORING:
            raise BehavioralEvaluationError(f"{case_id}.scoring tanınmır: {scoring}")
        if "split" in case and case["split"] != "evaluation_only":
            raise BehavioralEvaluationError(f"{case_id} evaluation_only xaricində split daşıya bilməz")
        if scoring in {"deterministic", "deterministic_plus_human"}:
            _required_text(case.get("expected_answer"), f"{case_id}.expected_answer")

    return benchmark


def load_responses(path: str | Path, *, known_case_ids: Iterable[str]) -> list[dict[str, str]]:
    """Read model responses; reject duplicates, unknown IDs, and missing provenance."""
    response_path = Path(path)
    known = set(known_case_ids)
    responses: list[dict[str, str]] = []
    seen: set[str] = set()

    try:
        lines = response_path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise BehavioralEvaluationError(f"responses JSONL oxunmadı: {response_path}") from exc

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line, object_pairs_hook=_no_duplicate_keys)
        except json.JSONDecodeError as exc:
            raise BehavioralEvaluationError(f"responses JSONL sətir {line_number} yanlışdır") from exc
        if not isinstance(row, dict):
            raise BehavioralEvaluationError(f"responses sətir {line_number} obyekt olmalıdır")
        case_id = _required_text(row.get("case_id"), f"responses sətir {line_number}.case_id")
        if case_id not in known:
            raise BehavioralEvaluationError(f"benchmark-də olmayan case_id: {case_id}")
        if case_id in seen:
            raise BehavioralEvaluationError(f"təkrarlanan response case_id: {case_id}")
        seen.add(case_id)
        response = _required_text(row.get("response"), f"{case_id}.response")
        run_id = _required_text(row.get("run_id"), f"{case_id}.run_id")
        model_id = _required_text(row.get("model_id"), f"{case_id}.model_id")
        model_version = _required_text(row.get("model_version"), f"{case_id}.model_version")
        responses.append({
            "case_id": case_id,
            "response": response,
            "run_id": run_id,
            "model_id": model_id,
            "model_version": model_version,
        })
    return responses


def _normalize(value: str) -> str:
    return " ".join(value.casefold().split())


def _contains_expected_answer(response: str, expected: str) -> bool:
    """Conservative literal check; numeric answers require token boundaries."""
    actual = _normalize(response)
    target = _normalize(expected)
    if re.fullmatch(r"\d+(?:[.,]\d+)?(?:/\d+)?", target):
        pattern = r"(?<![\w])" + re.escape(target) + r"(?![\w])"
        return re.search(pattern, actual) is not None
    return target in actual


def evaluate_responses(
    benchmark: Mapping[str, Any],
    responses: Iterable[Mapping[str, str]],
    *,
    benchmark_sha256: str,
    responses_sha256: str,
) -> dict[str, Any]:
    """Create a report without claiming human-reviewed cases have passed."""
    response_by_id = {row["case_id"]: row for row in responses}
    cases_report: list[dict[str, Any]] = []
    deterministic_total = 0
    deterministic_matches = 0
    human_review_pending = 0
    missing = 0
    run_ids: set[str] = set()
    model_versions: set[tuple[str, str]] = set()

    for case in benchmark["cases"]:
        case_id = case["id"]
        response_row = response_by_id.get(case_id)
        if response_row is None:
            missing += 1
            cases_report.append({
                "case_id": case_id,
                "skill": case["skill"],
                "scoring": case["scoring"],
                "response_status": "missing",
                "deterministic_check": "not_run",
                "human_review_status": "pending" if case["scoring"] != "deterministic" else "not_required",
            })
            if case["scoring"] != "deterministic":
                human_review_pending += 1
            continue

        run_ids.add(response_row["run_id"])
        model_versions.add((response_row["model_id"], response_row["model_version"]))
        scoring = case["scoring"]
        deterministic_check = "not_applicable"
        if scoring in {"deterministic", "deterministic_plus_human"}:
            deterministic_total += 1
            matched = _contains_expected_answer(response_row["response"], case["expected_answer"])
            deterministic_check = "literal_match" if matched else "literal_mismatch"
            if matched:
                deterministic_matches += 1

        human_required = scoring != "deterministic"
        if human_required:
            human_review_pending += 1
        cases_report.append({
            "case_id": case_id,
            "skill": case["skill"],
            "scoring": scoring,
            "response_status": "present",
            "deterministic_check": deterministic_check,
            "human_review_status": "pending" if human_required else "not_required",
            "expected_behavior": list(case["expected_behavior"]),
            "response": response_row["response"],
        })

    if len(run_ids) > 1:
        raise BehavioralEvaluationError("bir hesabatda fərqli run_id dəyərləri qarışdırıla bilməz")
    if len(model_versions) > 1:
        raise BehavioralEvaluationError("bir hesabatda fərqli model_id/model_version dəyərləri qarışdırıla bilməz")

    return {
        "report_version": "1.0",
        "benchmark_id": benchmark["benchmark_id"],
        "benchmark_version": benchmark["version"],
        "benchmark_sha256": benchmark_sha256,
        "responses_sha256": responses_sha256,
        "run_id": next(iter(run_ids), None),
        "model_id": next(iter(model_versions))[0] if model_versions else None,
        "model_version": next(iter(model_versions))[1] if model_versions else None,
        "benchmark_case_count": len(benchmark["cases"]),
        "response_count": len(response_by_id),
        "missing_response_count": missing,
        "deterministic_check_count": deterministic_total,
        "deterministic_literal_matches": deterministic_matches,
        "deterministic_literal_match_rate": (
            round(deterministic_matches / deterministic_total, 6)
            if deterministic_total else None
        ),
        "human_review_pending_count": human_review_pending,
        "interpretation": (
            "Literal answer checks are screening signals only. Human-reviewed cases "
            "remain pending until a teacher records a separate review. This report "
            "does not certify model quality or authorize training/tuning."
        ),
        "cases": cases_report,
    }


def write_evaluation_report(report: Mapping[str, Any], output_path: str | Path) -> Path:
    """Write the report atomically and refuse to overwrite an existing report."""
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise BehavioralEvaluationError(f"hesabat artıq mövcuddur: {destination}")
    encoded = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return destination


def run_evaluation(benchmark_path: str | Path, responses_path: str | Path, output_path: str | Path) -> dict[str, Any]:
    """Validate the held-out benchmark, score responses, and persist a report."""
    benchmark_file = Path(benchmark_path)
    responses_file = Path(responses_path)
    benchmark = load_benchmark(benchmark_file)
    case_ids = [case["id"] for case in benchmark["cases"]]
    responses = load_responses(responses_file, known_case_ids=case_ids)
    report = evaluate_responses(
        benchmark,
        responses,
        benchmark_sha256=_sha256(benchmark_file),
        responses_sha256=_sha256(responses_file),
    )
    write_evaluation_report(report, output_path)
    return report
