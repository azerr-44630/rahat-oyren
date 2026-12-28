import json

import pytest

from training.rahat_ai.evaluation.behavioral import (
    BehavioralEvaluationError,
    evaluate_responses,
    load_benchmark,
    load_responses,
    run_evaluation,
)


def _benchmark():
    return {
        "benchmark_id": "test-eval-v1",
        "version": "1.0",
        "split": "evaluation_only",
        "training_eligible": False,
        "count": 2,
        "cases": [
            {
                "id": "E-001",
                "skill": "math",
                "prompt": "24 şagirdin 3/4-i neçədir?",
                "expected_behavior": ["returns 18"],
                "scoring": "deterministic",
                "expected_answer": "18",
            },
            {
                "id": "E-002",
                "skill": "clarification",
                "prompt": "Onu necə tapım?",
                "expected_behavior": ["asks one question", "does not guess"],
                "scoring": "human_review",
            },
        ],
    }


def _response(case_id, response):
    return {
        "case_id": case_id,
        "response": response,
        "run_id": "run-001",
        "model_id": "rahat-small",
        "model_version": "0.1.0",
    }


def test_load_benchmark_accepts_held_out_contract(tmp_path):
    path = tmp_path / "benchmark.json"
    path.write_text(json.dumps(_benchmark(), ensure_ascii=False), encoding="utf-8")
    assert len(load_benchmark(path)["cases"]) == 2


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda b: b.update(split="train"), "evaluation_only"),
        (lambda b: b.update(training_eligible=True), "training_eligible=false"),
        (lambda b: b.update(count=99), "count"),
        (lambda b: b["cases"][1].update(split="validation"), "evaluation_only"),
        (lambda b: b["cases"][1].update(id="E-001"), "təkrarlanan case id"),
    ],
)
def test_load_benchmark_rejects_leakage_or_invalid_contract(tmp_path, mutate, message):
    benchmark = _benchmark()
    mutate(benchmark)
    path = tmp_path / "benchmark.json"
    path.write_text(json.dumps(benchmark, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(BehavioralEvaluationError, match=message):
        load_benchmark(path)


def test_load_benchmark_rejects_duplicate_json_keys(tmp_path):
    path = tmp_path / "benchmark.json"
    path.write_text(
        '{"benchmark_id":"x","benchmark_id":"y","version":"1","split":"evaluation_only",'
        '"training_eligible":false,"count":1,"cases":[]}',
        encoding="utf-8",
    )
    with pytest.raises(BehavioralEvaluationError, match="təkrarlanan açar"):
        load_benchmark(path)


def test_response_loader_requires_known_ids_and_run_provenance(tmp_path):
    path = tmp_path / "responses.jsonl"
    path.write_text(json.dumps(_response("E-001", "18")) + "\n", encoding="utf-8")
    rows = load_responses(path, known_case_ids={"E-001"})
    assert rows[0]["model_version"] == "0.1.0"

    path.write_text(json.dumps(_response("UNKNOWN", "18")) + "\n", encoding="utf-8")
    with pytest.raises(BehavioralEvaluationError, match="olmayan case_id"):
        load_responses(path, known_case_ids={"E-001"})


def test_response_loader_rejects_duplicate_case_ids(tmp_path):
    path = tmp_path / "responses.jsonl"
    row = json.dumps(_response("E-001", "18"))
    path.write_text(row + "\n" + row + "\n", encoding="utf-8")
    with pytest.raises(BehavioralEvaluationError, match="təkrarlanan response"):
        load_responses(path, known_case_ids={"E-001"})


def test_evaluator_keeps_human_review_pending_and_counts_missing():
    benchmark = _benchmark()
    report = evaluate_responses(
        benchmark,
        [_response("E-001", "Nəticə 18 şagirddir.")],
        benchmark_sha256="a" * 64,
        responses_sha256="b" * 64,
    )
    assert report["deterministic_literal_matches"] == 1
    assert report["human_review_pending_count"] == 1
    assert report["missing_response_count"] == 1
    assert report["cases"][1]["human_review_status"] == "pending"


def test_numeric_literal_check_does_not_accept_prefix_of_larger_number():
    benchmark = _benchmark()
    report = evaluate_responses(
        benchmark,
        [_response("E-001", "Cavab 180-dir.")],
        benchmark_sha256="a" * 64,
        responses_sha256="b" * 64,
    )
    assert report["deterministic_literal_matches"] == 0


def test_evaluator_rejects_mixed_model_runs():
    benchmark = _benchmark()
    rows = [
        _response("E-001", "18"),
        {**_response("E-002", "Aydınlaşdırıcı sual"), "run_id": "run-002"},
    ]
    with pytest.raises(BehavioralEvaluationError, match="fərqli run_id"):
        evaluate_responses(
            benchmark,
            rows,
            benchmark_sha256="a" * 64,
            responses_sha256="b" * 64,
        )


def test_run_evaluation_writes_report_and_refuses_overwrite(tmp_path):
    benchmark_path = tmp_path / "benchmark.json"
    responses_path = tmp_path / "responses.jsonl"
    output_path = tmp_path / "report.json"
    benchmark_path.write_text(json.dumps(_benchmark(), ensure_ascii=False), encoding="utf-8")
    responses_path.write_text(
        json.dumps(_response("E-001", "18")) + "\n",
        encoding="utf-8",
    )
    report = run_evaluation(benchmark_path, responses_path, output_path)
    assert report["benchmark_case_count"] == 2
    assert output_path.exists()
    with pytest.raises(BehavioralEvaluationError, match="artıq mövcuddur"):
        run_evaluation(benchmark_path, responses_path, output_path)
