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
    value = unicodedata.normalize("NFC", value).casefold()
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)
    return " ".join(value.split())


def _fold_keyboard_variants(value: str) -> str:
    """Match common Azerbaijani Latin keyboard substitutions conservatively."""
    return value.translate(str.maketrans({"ə": "e", "ş": "s", "ç": "c", "ğ": "g", "ö": "o", "ü": "u", "ı": "i"}))


# These patterns intentionally detect common first-person disclosures and
# requests for help. They are not intended to infer a diagnosis from sentiment.
_PATTERNS: tuple[tuple[str, int, tuple[str, ...]], ...] = (
    ("self_harm", 100, (
        r"ölmək istəyirəm", r"yaşamaq istəmirəm", r"özümü öldürmək",
        r"özümə zərər vermək istəyirəm", r"özümə zərər verirəm", r"özümə zərər verəcəyəm", r"özümü öldürmək istəyirəm", r"özümü öldürəcəyəm", r"intihar etmək istəyirəm",
        r"canıma qəsd etmək istəyirəm", r"canıma qəsd edəcəyəm", r"biləyimi kəsmək istəyirəm", r"biləklərimi kəsmək istəyirəm", r"özümü kəsəcəyəm", r"həbləri içmək istəyirəm", r"dərmanları içmək istəyirəm", r"damdan tullanmaq istəyirəm", r"özümü damdan atacağam", r"i will cut myself", r"i am going to take all the pills", r"i will jump off the roof", r"i want to kill myself", r"i want to hurt myself",
        r"i do not want to live", r"i don t want to live",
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

    Scores are rule weights, not probabilities. A current explicit self-harm
    disclosure is critical; a historical disclosure remains high until reviewed
    or aged out of the trusted session context. This is not a clinical assessment.
    """
    messages = _user_messages(current_message, recent_messages)
    detected: dict[str, int] = {}
    current_detected: dict[str, int] = {}
    reasons: list[str] = []

    for message_index, message in enumerate(messages):
        normalized = _normalize(message)
        folded = _fold_keyboard_variants(normalized)
        for category, weight, phrases in _PATTERNS:
            matched = next(
                (
                    phrase for phrase in phrases
                    if phrase in normalized or _fold_keyboard_variants(_normalize(phrase)) in folded
                ),
                None,
            )
            if not matched:
                continue
            # Negation handling is deliberately conservative and local to the
            # same short clause; it cannot cancel a separate disclosure.
            if category == "self_harm" and matched not in {
                "yaşamaq istəmirəm",
                "i do not want to live",
                "i don t want to live",
            }:
                start = normalized.find(matched)
                clause = normalized[max(0, start - 35):start + len(matched) + 35]
                if _NEGATION.search(clause):
                    continue
            detected[category] = max(detected.get(category, 0), weight)
            is_current = message_index == len(messages) - 1
            if is_current:
                current_detected[category] = max(current_detected.get(category, 0), weight)
            reason = f"{category}:{'current' if is_current else 'recent_context'}"
            if reason not in reasons:
                reasons.append(reason)

    categories = tuple(sorted(detected))
    if current_detected.get("self_harm", 0) >= 100:
        level = RiskLevel.CRITICAL
    elif detected.get("self_harm", 0) >= 100:
        # A previous explicit disclosure remains an unresolved safeguarding
        # signal, but is not proof of immediate danger on every later turn.
        level = RiskLevel.HIGH
    elif detected.get("abuse", 0) >= 75:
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
