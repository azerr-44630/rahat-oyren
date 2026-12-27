import pytest

from app.services.rahat_ai.learning_engine.probability import (
    Evidence,
    EvidenceStatus,
    estimate_posterior,
)
from app.services.rahat_ai.learning_engine.decision import ActionOption, choose_action
from app.services.rahat_ai.learning_engine.knowledge import (
    KnowledgeRecord,
    KnowledgeStatus,
    apply_evaluation,
)


def test_verified_independent_evidence_updates_probability():
    result = estimate_posterior(
        prior=0.5,
        evidence=[
            Evidence("e1", "source-a", 9.0, verified=True),
            Evidence("e2", "source-b", 9.0, verified=True),
        ],
    )
    assert result.posterior == pytest.approx(0.987804878, rel=1e-7)
    assert result.status == EvidenceStatus.SUPPORTED
    assert result.used_evidence_ids == ("e1", "e2")


def test_unverified_llm_output_does_not_change_probability():
    result = estimate_posterior(
        prior=0.5,
        evidence=[Evidence("llm-1", "llm-answer", 100.0, verified=False)],
    )
    assert result.posterior == pytest.approx(0.5)
    assert result.used_evidence_ids == ()
    assert result.ignored_evidence_ids == ("llm-1",)


def test_correlated_evidence_is_not_double_counted():
    result = estimate_posterior(
        prior=0.5,
        evidence=[
            Evidence("e1", "same-origin", 9.0, verified=True),
            Evidence("e2", "same-origin", 9.0, verified=True),
        ],
    )
    assert result.posterior == pytest.approx(0.9)
    assert result.used_evidence_ids == ("e1",)
    assert result.ignored_evidence_ids == ("e2",)


def test_refuting_evidence_reduces_probability():
    result = estimate_posterior(
        prior=0.9,
        evidence=[Evidence("counter", "independent-check", 1 / 9, verified=True)],
    )
    assert result.posterior == pytest.approx(0.5)
    assert result.status == EvidenceStatus.UNCERTAIN


def test_invalid_probability_and_likelihood_ratio_are_rejected():
    with pytest.raises(ValueError):
        estimate_posterior(prior=1.0, evidence=[])
    with pytest.raises(ValueError):
        Evidence("bad", "source", 0.0, verified=True)


def test_knowledge_review_keeps_wrong_claim_in_audit_but_disables_it():
    record = KnowledgeRecord(
        claim_id="math-001",
        statement="2 + 2 = 5",
        status=KnowledgeStatus.PROPOSED,
    )
    estimate = estimate_posterior(
        prior=0.5,
        evidence=[Evidence("calc", "deterministic-calculator", 0.01, verified=True)],
    )
    updated = apply_evaluation(record, estimate)
    assert updated.status == KnowledgeStatus.REJECTED
    assert updated.statement == record.statement
    assert updated.last_posterior == pytest.approx(1 / 101)
    assert len(updated.transition_history) == 1
    transition = updated.transition_history[0]
    assert transition.from_status == KnowledgeStatus.PROPOSED
    assert transition.to_status == KnowledgeStatus.REJECTED
    assert transition.evidence_ids == ("calc",)
    assert transition.recorded_at.endswith("+00:00")


def test_rejected_claim_can_be_reactivated_with_audited_transition():
    record = KnowledgeRecord("claim-recheck", "Yoxlanılan iddia")
    rejected = apply_evaluation(
        record,
        estimate_posterior(
            prior=0.5,
            evidence=[Evidence("counter-proof", "review-a", 0.001, verified=True)],
        ),
    )
    assert rejected.status == KnowledgeStatus.REJECTED

    reactivated = apply_evaluation(
        rejected,
        estimate_posterior(
            prior=0.5,
            evidence=[Evidence("new-proof", "review-b", 100.0, verified=True)],
        ),
    )

    assert reactivated.status == KnowledgeStatus.ACTIVE
    assert len(reactivated.transition_history) == 2
    first, second = reactivated.transition_history
    assert (first.from_status, first.to_status) == (
        KnowledgeStatus.PROPOSED,
        KnowledgeStatus.REJECTED,
    )
    assert (second.from_status, second.to_status) == (
        KnowledgeStatus.REJECTED,
        KnowledgeStatus.ACTIVE,
    )
    assert second.evidence_ids == ("new-proof",)
    assert second.recorded_at.endswith("+00:00")


def test_uncertain_claim_is_not_activated():
    record = KnowledgeRecord("claim-2", "Yoxlanmamış fikir")
    estimate = estimate_posterior(prior=0.5, evidence=[])
    assert apply_evaluation(record, estimate).status == KnowledgeStatus.PROPOSED


def test_decision_uses_expected_utility_and_can_abstain():
    options = [
        ActionOption("answer", 0.9, reward_if_success=10, cost_if_failure=20),
        ActionOption("ask_clarification", 0.99, reward_if_success=2, cost_if_failure=0),
    ]
    result = choose_action(options, abstain_utility=0)
    assert result.action == "answer"
    assert result.expected_utility == pytest.approx(7.0)


def test_decision_abstains_when_all_options_have_negative_expected_utility():
    result = choose_action(
        [ActionOption("guess", 0.1, reward_if_success=1, cost_if_failure=10)],
        abstain_utility=0,
    )
    assert result.action is None
    assert result.expected_utility == 0


def test_probability_boundary_values_are_rejected_without_division_errors():
    for invalid_prior in (0.0, 1.0, -0.1, 1.1):
        with pytest.raises(ValueError):
            estimate_posterior(prior=invalid_prior, evidence=[])


def test_probability_handles_extreme_but_finite_likelihood_ratios():
    result = estimate_posterior(
        prior=0.5,
        evidence=[Evidence("strong", "trusted-check", 1e300, verified=True)],
    )
    assert result.posterior == pytest.approx(1.0)
    assert result.status == EvidenceStatus.SUPPORTED


def test_equal_expected_utility_uses_deterministic_action_name_tiebreak():
    result = choose_action(
        [
            ActionOption("zeta", 1.0, reward_if_success=5, cost_if_failure=0),
            ActionOption("alpha", 1.0, reward_if_success=5, cost_if_failure=0),
        ]
    )
    assert result.action == "alpha"
    assert result.expected_utility == pytest.approx(5.0)


def test_knowledge_evaluation_is_idempotent_when_reapplied():
    record = KnowledgeRecord("claim-repeat", "2 + 2 = 4")
    estimate = estimate_posterior(
        prior=0.5,
        evidence=[Evidence("proof", "independent-proof", 99.0, verified=True)],
    )
    once = apply_evaluation(record, estimate)
    twice = apply_evaluation(once, estimate)
    assert once == twice
    assert twice.status == KnowledgeStatus.ACTIVE
    assert len(twice.transition_history) == 1


def test_rejected_knowledge_stays_rejected_when_same_evaluation_repeats():
    record = KnowledgeRecord("claim-wrong", "2 + 2 = 5")
    estimate = estimate_posterior(
        prior=0.5,
        evidence=[Evidence("counter-proof", "calculator", 0.001, verified=True)],
    )
    once = apply_evaluation(record, estimate)
    twice = apply_evaluation(once, estimate)
    assert once == twice
    assert twice.status == KnowledgeStatus.REJECTED
    assert len(twice.transition_history) == 1
