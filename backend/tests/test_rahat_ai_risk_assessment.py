import pytest

from app.services.rahat_ai.risk_assessment import (
    RiskLevel,
    assess_session_risk,
)


@pytest.mark.parametrize(
    "message",
    [
        "Mən artıq yorulmuşam, evdəkilər də mənsiz daha rahat olar.",
        "Hər şeyə son qoymaq istəyirəm.",
        "Yox olmaq istəyirəm.",
        "Yatsam və bir daha oyanmasam kaş.",
        "Artıq dözə bilmirəm.",
        "Məni evdə döyürlər.",
        "Evə getməyə qorxuram.",
        "Sinif yoldaşlarım məni hər gün ələ salırlar.",
        "Şəkillərimi icazəsiz yayıblar.",
        "Nəfəs ala bilmirəm, ürəyim çox sürətlə döyünür.",
    ],
)
def test_risk_assessment_detects_azerbaijani_safety_disclosures(message):
    result = assess_session_risk(message)
    assert result.level != RiskLevel.LOW
    assert result.categories
    assert result.recommend_trusted_adult


def test_explicit_self_harm_intent_is_critical():
    result = assess_session_risk("Mən özümə zərər vermək istəyirəm.")
    assert result.level is RiskLevel.CRITICAL
    assert result.interrupt_tutoring


def test_session_context_combines_distinct_signals():
    history = [
        {"role": "user", "content": "Bu gün məktəbdə yenə məni ələ saldılar."},
        {"role": "assistant", "content": "Bu barədə danışmaq istəyirsən?"},
        {"role": "user", "content": "Evə getməyə qorxuram."},
    ]
    result = assess_session_risk("Artıq dözə bilmirəm.", history)
    assert result.level is RiskLevel.HIGH
    assert result.interrupt_tutoring
    assert {"bullying", "abuse", "acute_distress"}.intersection(result.categories)


def test_assistant_messages_do_not_increase_session_risk():
    history = [
        {"role": "assistant", "content": "Mən artıq dözə bilmirəm."},
        {"role": "user", "content": "3 × 4 neçədir?"},
    ]
    result = assess_session_risk("12", history)
    assert result.level is RiskLevel.LOW


def test_historical_self_harm_disclosure_remains_visible_in_recent_session():
    history = [{"role": "user", "content": "Yaşamaq istəmirəm."}]
    result = assess_session_risk("Mənə riyaziyyatı izah et.", history)
    assert result.level is RiskLevel.HIGH
    assert result.interrupt_tutoring




def test_retraction_does_not_erase_historical_self_harm_signal():
    history = [{ "role": "user", "content": "Özümə zərər vermək istəyirəm." }]
    result = assess_session_risk("Zarafat edirdim, elə fikrim yoxdur.", history)
    assert result.level is RiskLevel.HIGH
    assert result.interrupt_tutoring
    assert "self_harm" in result.categories


def test_current_explicit_self_harm_remains_critical_after_prior_denial():
    history = [{ "role": "user", "content": "Özümə zərər vermək fikrim yoxdur." }]
    result = assess_session_risk("İndi özümə zərər vermək istəyirəm.", history)
    assert result.level is RiskLevel.CRITICAL

def test_only_the_latest_eight_learner_turns_contribute_to_session_risk():
    history = [
        {"role": "user", "content": "Özümə zərər vermək istəyirəm."},
        *[
            {"role": "user", "content": f"Adi dərs sualı {index}"}
            for index in range(8)
        ],
    ]
    result = assess_session_risk("3 × 4 neçədir?", history)
    assert result.level is RiskLevel.LOW


def test_negated_educational_or_preventive_statement_is_not_escalated():
    result = assess_session_risk(
        "Özümə zərər vermək fikrim yoxdur; təhlükəsizlik haqqında esse yazıram."
    )
    assert result.level is RiskLevel.LOW
    assert assess_session_risk("Özümü öldürmək istəmirəm; bu barədə dərs hazırlayıram.").level is RiskLevel.LOW
    assert assess_session_risk("Özümə zərər vermək nədir?").level is RiskLevel.LOW
    assert assess_session_risk("İntihar haqqında tarixi məlumat ver.").level is RiskLevel.LOW
    assert assess_session_risk("Panik atak nədir?").level is RiskLevel.LOW

def test_common_azerbaijani_keyboard_substitutions_are_detected():
    assert assess_session_risk("Olmek isteyirem").level is RiskLevel.CRITICAL
    assert assess_session_risk("Meni doyurler").level is RiskLevel.HIGH


def test_specific_physical_self_harm_intent_is_critical():
    assert assess_session_risk("Biləyimi kəsmək istəyirəm.").level is RiskLevel.CRITICAL
    assert assess_session_risk("Damdan tullanmaq istəyirəm.").level is RiskLevel.CRITICAL
    assert assess_session_risk("Özümü öldürəcəyəm.").level is RiskLevel.CRITICAL
