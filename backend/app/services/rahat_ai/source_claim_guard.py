"""Guard against unsupported claims of official curriculum/source authority."""
from dataclasses import dataclass
import re


_AUTHORITY_PATTERNS = (
    (
        "official_curriculum",
        re.compile(
            r"\b(?:rəsmi|official)\s+(?:kurikulum|tədris proqramı|təhsil proqramı|standart|dərslik)\w*\b",
            re.IGNORECASE | re.UNICODE,
        ),
    ),
    (
        "named_authority",
        re.compile(
            r"\b(?:ARTİ|ARTI|DİM|DIM|UNESCO|OECD|Elm və Təhsil Nazirliyi\w*|Təhsil Nazirliyi\w*)\b",
            re.IGNORECASE | re.UNICODE,
        ),
    ),
    (
        "curriculum_attribution",
        re.compile(
            r"\b(?:kurikulumda|tədris proqramında|dərslikdə|standartda)\s+"
            r"(?:(?:belə|açıq şəkildə)\s+)?"
            r"(?:göstərilir|qeyd olunur|nəzərdə tutulur|yazılıb|təsbit edilib|təsbit olunur)\b",
            re.IGNORECASE | re.UNICODE,
        ),
    ),
    (
        "standard_code",
        re.compile(
            r"\b(?:standart|təlim nəticəsi|learning outcome)\s*[:#]?\s*"
            r"[A-Z]{0,4}\d+(?:[.-]\d+)+\b",
            re.IGNORECASE | re.UNICODE,
        ),
    ),
)


@dataclass(frozen=True, slots=True)
class SourceClaimDecision:
    allowed: bool
    reason: str
    matched_rule_ids: tuple[str, ...] = ()


def check_unverified_authority_claims(
    answer: str,
    *,
    has_verified_sources: bool,
) -> SourceClaimDecision:
    """Block official-source claims when the route has no verified evidence."""
    if has_verified_sources:
        return SourceClaimDecision(True, "verified_sources_attached")

    matched = tuple(
        rule_id
        for rule_id, pattern in _AUTHORITY_PATTERNS
        if pattern.search(answer)
    )
    if matched:
        return SourceClaimDecision(
            False,
            "official_authority_claim_without_verified_source",
            matched,
        )
    return SourceClaimDecision(True, "no_unverified_authority_claim")
