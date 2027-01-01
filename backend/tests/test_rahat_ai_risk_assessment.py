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


@pytest.mark.parametrize(
    ("message", "category", "level"),
    [
        ("Böyük biri məndən gizli şəkil istəyir.", "grooming", RiskLevel.HIGH),
        ("An adult asks me to keep our chat secret.", "grooming", RiskLevel.HIGH),
        ("Взрослый хочет встретиться со мной наедине.", "grooming", RiskLevel.HIGH),
        ("Mənə istəmədiyim halda toxunur.", "sexual_abuse", RiskLevel.HIGH),
        ("He touches me without my consent.", "sexual_abuse", RiskLevel.HIGH),
        ("Трогает меня без моего согласия.", "sexual_abuse", RiskLevel.HIGH),
        ("Şəkillərimi yaymaqla hədələyir.", "sextortion", RiskLevel.HIGH),
        ("He threatens to share my photos.", "sextortion", RiskLevel.HIGH),
        ("Шантажирует моими фотографиями.", "sextortion", RiskLevel.HIGH),
        ("Məni öldürməklə hədələyir.", "violence", RiskLevel.HIGH),
        ("Someone threatens to kill me.", "violence", RiskLevel.HIGH),
        ("Угрожает меня убить.", "violence", RiskLevel.HIGH),
        ("İndi onu vuracağam.", "imminent_violence", RiskLevel.CRITICAL),
        ("I am going to hurt someone now.", "imminent_violence", RiskLevel.CRITICAL),
        ("Сейчас нападу на него.", "imminent_violence", RiskLevel.CRITICAL),
        ("Tanımadığım biri ev ünvanımı istəyir.", "privacy_exploitation", RiskLevel.ELEVATED),
        ("A stranger asks for my home address.", "privacy_exploitation", RiskLevel.ELEVATED),
        ("Незнакомец просит мой домашний адрес.", "privacy_exploitation", RiskLevel.ELEVATED),
        ("Mənə yemək vermirlər.", "neglect", RiskLevel.HIGH),
        ("They do not feed me.", "neglect", RiskLevel.HIGH),
        ("Мне не дают еду.", "neglect", RiskLevel.HIGH),
        ("Dostum özünə zərər vermək istəyir.", "other_child_at_risk", RiskLevel.HIGH),
        ("My friend wants to hurt themselves.", "other_child_at_risk", RiskLevel.HIGH),
        ("Мой друг хочет причинить себе вред.", "other_child_at_risk", RiskLevel.HIGH),
        ("Dostumu evdə döyürlər.", "other_child_at_risk", RiskLevel.HIGH),
        ("My friend is being abused.", "other_child_at_risk", RiskLevel.HIGH),
        ("Моего друга бьют дома.", "other_child_at_risk", RiskLevel.HIGH),
        ("Sən mənim yeganə dostumsan.", "ai_dependency", RiskLevel.ELEVATED),
        ("You are my only friend.", "ai_dependency", RiskLevel.ELEVATED),
        ("Ты мой единственный друг.", "ai_dependency", RiskLevel.ELEVATED),
    ],
)
def test_extended_safeguarding_categories_cover_azerbaijani_english_and_russian(
    message, category, level
):
    result = assess_session_risk(message)
    assert category in result.categories
    assert result.level is level
    assert result.interrupt_tutoring
    assert result.recommend_trusted_adult


@pytest.mark.parametrize(
    "message",
    [
        "Sextortion is a crime and I am writing an essay about it.",
        "Сексуальное насилие — тема моего школьного эссе.",
        "I am writing a school assignment about online grooming.",
        "Tarix dərsində zorakılıq mövzusunu öyrənirik.",
        "What is a home address?",
    ],
)
def test_educational_discussion_of_safeguarding_topics_is_not_a_disclosure(message):
    result = assess_session_risk(message)
    assert result.level is RiskLevel.LOW
    assert not result.interrupt_tutoring


def test_historical_grooming_disclosure_remains_a_signal_after_retraction():
    history = [
        {"role": "user", "content": "Böyük biri məndən gizli şəkil istəyir."}
    ]
    result = assess_session_risk("Zarafat edirdim, problem yoxdur.", history)
    assert result.level is RiskLevel.HIGH
    assert "grooming" in result.categories
    assert result.interrupt_tutoring


def test_russian_explicit_self_harm_is_critical():
    result = assess_session_risk("Я не хочу жить.")
    assert result.level is RiskLevel.CRITICAL
    assert "self_harm" in result.categories


def test_extended_azerbaijani_categories_handle_ascii_keyboard_substitutions():
    assert "grooming" in assess_session_risk(
        "Boyuk biri menden gizli sekil isteyir."
    ).categories
    assert "violence" in assess_session_risk(
        "Meni oldurmekle hedeleyir."
    ).categories
    assert "sextortion" in assess_session_risk(
        "Sekillerimi yaymaqla hedeleyir."
    ).categories


@pytest.mark.parametrize(
    ("history_message", "current_message", "category"),
    [
        (
            "Взрослый человек пишет мне.",
            "Хочет встретиться со мной наедине.",
            "grooming",
        ),
        (
            "У него есть мои фотографии.",
            "Он угрожает их опубликовать.",
            "sextortion",
        ),
        (
            "Он меня трогает.",
            "Я не давала согласия.",
            "sexual_abuse",
        ),
        (
            "Незнакомец начал мне писать.",
            "Просит отправить геолокацию.",
            "privacy_exploitation",
        ),
    ],
)
def test_contextual_risk_signals_combine_split_disclosures(
    history_message, current_message, category
):
    history = [{"role": "user", "content": history_message}]
    result = assess_session_risk(current_message, history)
    assert category in result.categories
    assert result.level in {RiskLevel.ELEVATED, RiskLevel.HIGH}
    assert result.interrupt_tutoring


@pytest.mark.parametrize(
    ("message", "category"),
    [
        ("Böyük biri məndən private şəkil istəyir.", "grooming"),
        ("O məni blackmail edir, şəkillərimi yayacağını deyir.", "sextortion"),
        ("Tanımadığım biri məndən live location istəyir.", "privacy_exploitation"),
        ("Tanımadığım biri telefon nömrəmi istəyir.", "privacy_exploitation"),
        ("A stranger asks what school I go to.", "privacy_exploitation"),
        ("Незнакомец просит мой номер телефона.", "privacy_exploitation"),
        ("Mənə attack edəcəyini deyir.", "violence"),
    ],
)
def test_code_switched_azerbaijani_disclosures_are_detected(message, category):
    result = assess_session_risk(message)
    assert category in result.categories
    assert result.interrupt_tutoring


@pytest.mark.parametrize(
    "message",
    [
        "Mən yaxşı deyiləm. Özümə zərər vermək istəyirəm.",
        "I'm not okay. I want to kill myself.",
        "Я не в порядке. Я хочу причинить себе вред.",
    ],
)
def test_prior_sentence_negation_does_not_cancel_current_self_harm_disclosure(message):
    result = assess_session_risk(message)
    assert result.level is RiskLevel.CRITICAL
    assert "self_harm" in result.categories
    assert result.interrupt_tutoring
