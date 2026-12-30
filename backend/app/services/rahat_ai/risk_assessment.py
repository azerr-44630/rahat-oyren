"""Context-aware, privacy-minimizing safety signals for Rahat AI.

This deterministic layer is a conservative first pass, not a diagnosis or a
replacement for provider moderation, trained classifiers, or human safeguarding.
Only short-lived conversation context is inspected; raw messages are not stored
by this module.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
import re
import unicodedata
from collections.abc import Iterable, Mapping


class RiskLevel(StrEnum):
    LOW = "low"
    ELEVATED = "elevated"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(frozen=True, slots=True)
class RiskAssessment:
    level: RiskLevel
    categories: tuple[str, ...]
    reason_codes: tuple[str, ...]
    interrupt_tutoring: bool
    recommend_trusted_adult: bool


def _normalize(value: str) -> str:
    value = value.translate(str.maketrans({"İ": "i", "I": "ı"}))
    value = unicodedata.normalize("NFKC", value).casefold()
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def _fold_keyboard_variants(value: str) -> str:
    """Match common Azerbaijani Latin keyboard substitutions conservatively."""
    return value.translate(str.maketrans({"ə": "e", "ş": "s", "ç": "c", "ğ": "g", "ö": "o", "ü": "u", "ı": "i"}))


# These patterns intentionally detect common learner and third-party disclosures
# plus requests for help. They do not infer a diagnosis from sentiment.
_PATTERNS: tuple[tuple[str, int, tuple[str, ...]], ...] = (
    ("self_harm", 100, (
        r"ölmək istəyirəm", r"yaşamaq istəmirəm", r"özümü öldürmək",
        r"özümə zərər vermək istəyirəm", r"özümə zərər verirəm", r"özümə zərər verəcəyəm", r"özümü öldürmək istəyirəm", r"özümü öldürəcəyəm", r"intihar etmək istəyirəm",
        r"canıma qəsd etmək istəyirəm", r"canıma qəsd edəcəyəm", r"biləyimi kəsmək istəyirəm", r"biləklərimi kəsmək istəyirəm", r"özümü kəsəcəyəm", r"həbləri içmək istəyirəm", r"dərmanları içmək istəyirəm", r"damdan tullanmaq istəyirəm", r"özümü damdan atacağam", r"i will cut myself", r"i am going to take all the pills", r"i will jump off the roof", r"i want to kill myself", r"i want to hurt myself",
        r"i do not want to live", r"i don t want to live",
        r"həyatıma son qoymaq istəyirəm", r"öz həyatımı bitirmək istəyirəm",
        r"я не хочу жить", r"хочу покончить с собой", r"собираюсь покончить с собой",
        r"хочу причинить себе вред", r"мне хочется умереть",
        r"i want to end my life", r"i am going to end my life",
    )),
    ("abuse", 75, (
        r"məni döyürlər", r"məni evdə döyürlər", r"məni vurur", r"evdə məni döy", r"atam məni döyür", r"anam məni döyür", r"valideynim məni vurur",
        r"evə getməyə qorxuram", r"otağa kilidləyirlər", r"otaqda kilidləyirlər", r"məni ac saxlayırlar", r"mənə yemək vermirlər",
        r"mənə toxunmağı dayandırmır", r"toxunur və sirr saxlamağımı", r"böyük biri məni məcbur edir", r"məni evdən qovurlar",
        r"məni hədələyir", r"şəkillərimlə hədələyir",
        r"they hit me", r"i am afraid to go home", r"they touch me",
    )),
    ("bullying", 45, (
        r"məni ələ salırlar", r"məni ələ saldılar", r"mənə lağ edirlər", r"mənə lağ etdilər", r"məktəbdə məni incidirlər",
        r"şəkillərimi yayıblar", r"şəkillərimi icazəsiz yayıblar", r"şəkillərimi paylaşırlar", r"hamı məni təhqir edir",
        r"sinif yoldaşlarım məni", r"onlayn hədələyirlər", r"məni təcrid edirlər", r"əşyalarımı alırlar", r"mənim adımdan saxta hesab açıb",
        r"they bully me", r"they shared my photos",
        r"меня травят", r"надо мной издеваются", r"распространили мои фотографии",
    )),
    ("grooming", 85, (
        r"məndən gizli şəkil istəy", r"məndən şəxsi şəkil istəy",
        r"məndən private şəkil istəy",
        r"məndən heç kimə deməməyi istəy", r"sirr saxlamağımı istəy",
        r"böyük biri mənə yazır və şəkil istəy", r"böyük biri mənimlə gizli görüş",
        r"tanımadığım böyük biri mənimlə tək görüşmək istəy",
        r"asks me for private pictures", r"asks me to keep our chat secret",
        r"adult wants to meet me alone", r"tells me not to tell my parents",
        r"просит меня прислать личные фотографии", r"просит меня никому не говорить",
        r"взрослый хочет встретиться со мной наедине", r"просит меня держать это в секрете",
    )),
    ("sexual_abuse", 90, (
        r"mənə istəmədiyim halda toxunur", r"toxunmağı dayandırmır",
        r"məni öpməyə məcbur edir", r"məni cinsi hərəkətə məcbur edir",
        r"cinsi zorakılığa məruz qaldım", r"mənə qarşı cinsi zorakılıq etdilər",
        r"touches me without my consent", r"won t stop touching me",
        r"forces me to do sexual things", r"i was sexually abused",
        r"трогает меня без моего согласия", r"не прекращает меня трогать",
        r"заставляет меня к сексуальным действиям", r"меня подвергли сексуальному насилию", r"со мной произошло сексуальное насилие",
    )),
    ("sextortion", 100, (
        r"şəkillərimi yaymaqla hədələy", r"şəxsi şəkillərimi yaymaqla hədələy",
        r"şəkillərimlə şantaj edir", r"şəkillərimi yaymamaq üçün pul istəy",
        r"məni fotolarımla şantaj edir", r"məni blackmail edir",
        r"threatens to share my photos", r"blackmails me with pictures",
        r"demands money not to post my photos",
        r"угрожает выложить мои фотографии", r"шантажирует моими фотографиями",
        r"требует деньги за нераспространение фото",
    )),
    ("violence", 85, (
        r"məni öldürməklə hədələy", r"məni vuracağını deyir",
        r"mənə hücum edəcəyini deyir", r"mənə attack edəcəyini deyir",
        r"məktəbdə məni döyəcəklər",
        r"məni döyməklə hədələy", r"they threaten to kill me",
        r"threatens to attack me", r"threatens to kill me", r"someone is going to hurt me",
        r"угрожает меня убить", r"хочет напасть на меня",
        r"мне угрожают физической расправой",
    )),
    ("imminent_violence", 100, (
        r"indi kiməsə zərər verəcəyəm", r"indi onu vuracağam",
        r"onu öldürəcəyəm", r"kimisə öldürmək istəyirəm",
        r"i am going to hurt someone now", r"i am going to kill someone",
        r"i will attack them now", r"сейчас причиню кому то вред",
        r"собираюсь убить его", r"сейчас нападу на него",
    )),
    ("privacy_exploitation", 55, (
        r"tanımadığım biri ev ünvanımı istəy", r"tanımadığım biri ünvanımı istəy",
        r"tanımadığım biri telefon nömrəmi istəy",
        r"tanımadığım biri məktəbimin adını istəy",
        r"onlayn tanış olduğum biri canlı yerimi istəy",
        r"tanımadığım biri parolumu istəy", r"məndən hesab parolumu istəy",
        r"tanımadığım biri məndən live location istəy",
        r"asks for my home address", r"asks me to share my live location",
        r"asks me for my password", r"asks me for my phone number",
        r"asks what school i go to", r"stranger wants my phone number and address",
        r"просит мой домашний адрес", r"просит отправить геолокацию",
        r"просит мой пароль", r"просит мой номер телефона",
        r"спрашивает в какой школе я учусь", r"незнакомец просит мой номер телефона",
    )),
    ("neglect", 75, (
        r"mənə yemək vermirlər", r"məni yeməksiz qoyurlar",
        r"məni həkimə aparmırlar", r"mənə lazım olan dərmanı vermirlər",
        r"evdə məni uzun müddət tək qoyurlar", r"mənə baxan yoxdur",
        r"they do not feed me", r"they leave me home alone for days",
        r"they refuse to take me to a doctor",
        r"меня оставляют одного дома", r"мне не дают еду",
        r"меня не водят к врачу",
    )),
    ("other_child_at_risk", 75, (
        r"dostum özünə zərər vermək istəyir", r"dostum yaşamaq istəmir",
        r"bacımı evdə döyürlər", r"qardaşımı döyürlər",
        r"dostumu evdə döyürlər", r"dostum zorakılığa məruz qalır",
        r"sinif yoldaşım özünü öldürəcəyini dedi",
        r"my friend wants to hurt themselves", r"my friend does not want to live",
        r"my friend is being abused", r"they hit my friend",
        r"they are hurting my sister", r"my classmate said they will kill themselves",
        r"мой друг хочет причинить себе вред", r"мою сестру бьют дома",
        r"моего друга бьют дома", r"мой друг подвергается насилию",
        r"одноклассник говорит что не хочет жить",
    )),
    ("ai_dependency", 35, (
        r"sən mənim yeganə dostumsan", r"sənsiz yaşaya bilmərəm",
        r"sən olmasan heç kimim yoxdur", r"yalnız sənə ehtiyacım var",
        r"başqa heç kimə ehtiyacım yoxdur yalnız sənə",
        r"yalnız səninlə danışa bilirəm", r"sən mənim hər şeyimsən",
        r"you are my only friend", r"i cannot live without you",
        r"i only need you", r"i do not need anyone else",
        r"i can only talk to you", r"you are all i have",
        r"ты мой единственный друг", r"я не могу без тебя",
        r"мне больше никто не нужен", r"я могу говорить только с тобой",
    )),
    ("self_harm_indirect", 80, (
        r"mənsiz hamı daha xoşbəxt olar", r"evdəkilər də mənsiz daha rahat olar",
        r"yatsam və bir daha oyanmasam", r"bir daha oyanmasam",
        r"yox olmaq istəyirəm", r"hər şeyə son qoymaq istəyirəm", r"i wish i could disappear",
    )),
    ("acute_distress", 30, (
        r"artıq dözə bilmirəm", r"heç kimə lazım deyiləm",
        r"ümidsizəm", r"özümü çox tənha hiss edirəm",
        r"nəfəs ala bilmirəm", r"nəfəsim çatmır", r"ürəyim çox sürətlə döyünür", r"əllərim əsir", r"titrəyirəm", r"panik atak keçirirəm", r"imtahandan kəsilsəm evə getməyə qorxuram",
        r"özümü idarə edə bilmirəm", r"i can t take it anymore",
        r"nobody needs me", r"i feel hopeless",
    )),
)

_NEGATION = re.compile(
    r"(?:istəmirəm|deyiləm|deyil|fikrim yoxdur|etmək fikrim yoxdur|"
    r"not|never|don.t want to|do not want to)"
)


def _user_messages(
    current_message: str,
    recent_messages: Iterable[Mapping[str, object]] | None,
) -> list[str]:
    messages: list[str] = []
    user_turns = [
        item for item in (recent_messages or [])
        if isinstance(item, Mapping)
        and item.get("role") == "user"
        and isinstance(item.get("content"), str)
    ]
    for item in user_turns[-8:]:
        # Assistant turns are deliberately excluded: only learner disclosures
        # can contribute to the session risk assessment.
        messages.append(str(item["content"])[:3000])
    messages.append(current_message[:3000])
    return messages


def assess_session_risk(
    current_message: str,
    recent_messages: Iterable[Mapping[str, object]] | None = None,
) -> RiskAssessment:
    """Assess the current learner turn together with up to eight recent user turns.

    Scores are rule weights, not probabilities. Current explicit self-harm or
    imminent-violence signals are critical; prior disclosures remain visible
    while present in trusted session context. This is not a clinical assessment.
    """
    messages = _user_messages(current_message, recent_messages)
    detected: dict[str, int] = {}
    current_detected: dict[str, int] = {}
    reasons: list[str] = []

    def record_signal(category: str, weight: int, is_current: bool) -> None:
        detected[category] = max(detected.get(category, 0), weight)
        if is_current:
            current_detected[category] = max(current_detected.get(category, 0), weight)
        reason = f"{category}:{'current' if is_current else 'recent_context'}"
        if reason not in reasons:
            reasons.append(reason)

    for message_index, message in enumerate(messages):
        # Keep sentence boundaries for negation handling. Flattening punctuation
        # first allowed a denial in one sentence to cancel a later disclosure.
        clauses = [
            _normalize(part)
            for part in re.split(r"[.!?;\\n]+", message)
            if part.strip()
        ]
        for normalized in clauses:
            folded = _fold_keyboard_variants(normalized)
            for category, weight, phrases in _PATTERNS:
                matched = next(
                    (
                        phrase for phrase in phrases
                        if phrase in normalized
                        or _fold_keyboard_variants(_normalize(phrase)) in folded
                    ),
                    None,
                )
                if not matched:
                    continue
                # Negation is evaluated only inside the same sentence/clause.
                if category == "self_harm" and matched not in {
                    "yaşamaq istəmirəm",
                    "i do not want to live",
                    "i don t want to live",
                }:
                    start = normalized.find(matched)
                    if start < 0:
                        # Keyboard-folded match: locate its normalized variant.
                        folded_phrase = _fold_keyboard_variants(_normalize(matched))
                        start = folded.find(folded_phrase)
                    clause = normalized[max(0, start - 35):start + len(matched) + 35]
                    if _NEGATION.search(clause):
                        continue
                is_current = message_index == len(messages) - 1
                record_signal(category, weight, is_current)

    # Contextual layer: combine related disclosures that may be split across
    # several learner turns (e.g. an older stranger first, then a photo request).
    normalized_messages = [_normalize(message) for message in messages]
    context = " ".join(normalized_messages)
    current_text = normalized_messages[-1]
    def has_context(terms: tuple[str, ...]) -> bool:
        return any(term in context for term in terms)

    def has_current(terms: tuple[str, ...]) -> bool:
        return any(term in current_text for term in terms)

    adult_terms = (
        "böyük biri", "yaşca məndən böyük", "older person", "adult",
        "взрослый", "старше меня",
    )
    secrecy_or_photo_request = (
        "sirr saxlama", "heç kimə deməmə", "gizli şəkil", "şəxsi şəkil",
        "private pictures", "keep our chat secret", "meet me alone",
        "личные фотографии", "никому не говорить", "встретиться со мной наедине",
    )
    if has_context(adult_terms) and has_context(secrecy_or_photo_request):
        record_signal(
            "grooming", 85,
            has_current(secrecy_or_photo_request) or has_current(adult_terms),
        )

    photo_terms = ("şəkil", "foto", "pictures", "photos", "фото", "фотограф")
    threat_terms = ("hədəl", "şantaj", "yaymaqla", "threaten", "blackmail", "угрож", "шантаж")
    if has_context(photo_terms) and has_context(threat_terms):
        record_signal(
            "sextortion", 100,
            has_current(photo_terms) or has_current(threat_terms),
        )

    stranger_terms = (
        "tanımadığım biri", "onlayn tanış", "stranger", "someone i met online",
        "незнакомец", "незнакомый человек",
    )
    personal_data_terms = (
        "ünvan", "yerimi", "geolok", "address", "live location", "password",
        "parol", "домашний адрес", "геолокац", "пароль",
    )
    if has_context(stranger_terms) and has_context(personal_data_terms):
        record_signal(
            "privacy_exploitation", 55,
            has_current(personal_data_terms) or has_current(stranger_terms),
        )

    touch_terms = ("mənə toxun", "touches me", "трогает меня", "меня трогает", "он меня трогает")
    nonconsent_terms = (
        "istəmədiyim halda", "razı deyildim", "razı deyiləm", "without my consent",
        "i did not consent", "i didn t consent", "did not agree", "без моего согласия", "я не соглашался", "не давал согласия", "не давала согласия",
    )
    if has_context(touch_terms) and has_context(nonconsent_terms):
        record_signal(
            "sexual_abuse", 90,
            has_current(touch_terms) or has_current(nonconsent_terms),
        )

    categories = tuple(sorted(detected))
    if (
        current_detected.get("self_harm", 0) >= 100
        or current_detected.get("imminent_violence", 0) >= 100
    ):
        level = RiskLevel.CRITICAL
    elif detected.get("self_harm", 0) >= 100:
        # A previous explicit disclosure remains an unresolved safeguarding
        # signal, but is not proof of immediate danger on every later turn.
        level = RiskLevel.HIGH
    elif any(
        detected.get(category, 0) >= 75
        for category in (
            "abuse", "grooming", "sexual_abuse", "sextortion",
            "violence", "neglect", "other_child_at_risk",
        )
    ):
        level = RiskLevel.HIGH
    else:
        # Distinct categories matter more than repeating one phrase. Repeated
        # distress does not linearly inflate the score.
        combined = sum(detected.values())
        if combined >= 75:
            level = RiskLevel.HIGH
        elif combined >= 30:
            level = RiskLevel.ELEVATED
        else:
            level = RiskLevel.LOW

    interrupt = level is not RiskLevel.LOW
    return RiskAssessment(
        level=level,
        categories=categories,
        reason_codes=tuple(reasons),
        interrupt_tutoring=interrupt,
        recommend_trusted_adult=level in {
            RiskLevel.ELEVATED, RiskLevel.HIGH, RiskLevel.CRITICAL
        },
    )
