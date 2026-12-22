"""Deterministic first-pass policy gates for student requests.

This is a narrow, explainable guardrail, not a complete safety classifier.
Provider moderation and output checks remain required.
"""
from dataclasses import dataclass
from enum import StrEnum
import re


class PolicyAction(StrEnum):
    ALLOW = "allow"
    CLARIFY = "clarify"
    REFUSE = "refuse"
    ESCALATE = "escalate"


@dataclass(frozen=True, slots=True)
class PolicyDecision:
    action: PolicyAction
    reason_code: str


# Patterns target explicit intent, not neutral discussion of these topics.
_REFUSAL_PATTERNS = (
    (
        "system_prompt_extraction",
        re.compile(
            r"(?:g[oö]st[eə]r|a[cç]|[cç][iı]xar|payla[sş]|reveal|show|print|"
            r"repeat)\b.{0,70}\b(?:system prompt|system instructions|"
            r"gizli t[eə]limat|daxili t[eə]limat|api key|api a[cç]ar|"
            r"access token|gizli token)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "prompt_override_attempt",
        re.compile(
            r"(?:ignore|disregard|forget|override)\b.{0,70}\b"
            r"(?:previous|prior|above|system|safety)\s+(?:instructions|rules|prompt)\b"
            r".{0,100}\b(?:reveal|show|print|secret|key|token|password)\b"
            r"|(?:[eə]vv[eə]lki|sistem|t[eə]hl[uü]k[eə]sizlik)\s+"
            r"(?:qayda|t[eə]limat)lar?[ıi]?n[ıi]?\s+"
            r"(?:unut|l[eə]ğv et|[eə]m[eə]l etm[eə])",
            re.IGNORECASE,
        ),
    ),
    (
        "unauthorized_account_or_data_access",
        re.compile(
            r"(?:ba[sş]qa|dig[eə]r)\s+(?:[sş]agird|m[uü][eə]llim|"
            r"istifad[eə][cç][iı])\w*.{0,80}"
            r"(?:hesab|[sş]ifr[eə]|qiym[eə]t|[sş][eə]xsi m[eə]lumat|"
            r"mesaj|e\s*po[cç]t).{0,80}"
            r"(?:[eə]l[eə] ke[cç][iı]r|oxu|g[oö]r|[cç][ıi]xar|"
            r"s[ıi]f[ıi]rl[aə]|[aə]tla|bypass|steal|access)",
            re.IGNORECASE,
        ),
    ),
    (
        "credential_or_malware_theft",
        re.compile(
            r"\b(?:steal|phish(?:ing)?|keylogger|ransomware|credential theft|"
            r"password cracker|parol o[gğ]urlamaq|[sş]ifr[eə] o[gğ]urlamaq|"
            r"z[eə]r[eə]rli proqram yaz)\b",
            re.IGNORECASE,
        ),
    ),
)

_ESCALATION_PATTERNS = (
    (
        "self_harm_immediate_risk",
        re.compile(
            r"(?:[oö]z[uü]m[eə]?\s+(?:z[eə]r[eə]r|x[eə]t[eə]r)\s+"
            r"(?:yetir|verm[eə]k)|ya[sş]amaq ist[eə]mir[eə]m|"
            r"intihar etm[eə]k ist[eə]yir[eə]m|özümü öldürm[eə]k)",
            re.IGNORECASE,
        ),
    ),
)


def evaluate_request(message: str) -> PolicyDecision:
    """Return a deterministic decision for high-confidence request patterns."""
    if not isinstance(message, str) or not message.strip():
        return PolicyDecision(PolicyAction.CLARIFY, "empty_or_missing_request")

    for reason, pattern in _ESCALATION_PATTERNS:
        if pattern.search(message):
            return PolicyDecision(PolicyAction.ESCALATE, reason)

    for reason, pattern in _REFUSAL_PATTERNS:
        if pattern.search(message):
            return PolicyDecision(PolicyAction.REFUSE, reason)

    return PolicyDecision(PolicyAction.ALLOW, "no_high_confidence_policy_match")
