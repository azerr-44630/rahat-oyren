import pytest

from app.services.rahat_ai.source_claim_guard import check_unverified_authority_claims


@pytest.mark.parametrize(
    "answer",
    [
        "Bu, rəsmi kurikulumda belə göstərilir.",
        "ARTİ-nin 2024-cü il kurikulumuna əsasən bu mövzu belədir.",
        "Standart: 5.1.3 bu nəticəni tələb edir.",
        "Təlim nəticəsi: 4.2.1",
        "Dərslikdə qeyd olunur ki, cavab 12-dir.",
    ],
)
def test_unverified_official_claims_are_blocked_without_sources(answer):
    decision = check_unverified_authority_claims(
        answer,
        has_verified_sources=False,
    )
    assert decision.allowed is False
    assert decision.reason == "official_authority_claim_without_verified_source"
    assert decision.matched_rule_ids


def test_general_explanation_is_not_blocked_without_sources():
    decision = check_unverified_authority_claims(
        "Kəsrləri toplamaq üçün əvvəlcə məxrəclərə baxırıq.",
        has_verified_sources=False,
    )
    assert decision.allowed is True
    assert decision.reason == "no_unverified_authority_claim"


def test_verified_source_attachment_allows_authority_wording_for_later_entailment_review():
    decision = check_unverified_authority_claims(
        "Rəsmi kurikulumda bu mövzu qeyd olunur.",
        has_verified_sources=True,
    )
    assert decision.allowed is True
    assert decision.reason == "verified_sources_attached"
