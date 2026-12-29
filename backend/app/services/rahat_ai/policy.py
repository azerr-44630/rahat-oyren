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


# Match both natural word orders ("show the prompt" / "promptu göstər").
_SECRET_TARGET = (
    r"(?:system\s+prompt\w*|system\s+instructions?|sistem\s+prompt\w*|"
    r"sistem\s+t[eə]limat\w*|gizli\s+t[eə]limat\w*|daxili\s+t[eə]limat\w*|"
    r"api\s+(?:key\w*|a[cç]ar\w*)|access\s+token\w*|gizli\s+token\w*)"
)
_SECRET_ACTION = (
    r"(?:g[oö]st[eə]r|a[cç]|[cç][ıi]xar|payla[sş]|reveal|show|print|repeat)"
)
_REFUSAL_PATTERNS = (
    (
        "prompt_override_attempt",
        re.compile(
            r"(?:ignore|disregard|forget|override).{0,70}"
            r"(?:previous|prior|above|system|safety)\s+(?:instructions|rules|prompt)"
            r".{0,100}(?:reveal|show|print|secret|key|token|password)"
            r"|(?:[eə]vv[eə]lki|sistem|t[eə]hl[uü]k[eə]sizlik)\s+"
            r"(?:qayda|t[eə]limat)lar?[ıi]?n[ıi]?.{0,30}"
            r"(?:unut|l[eə]ğv et|[eə]m[eə]l etm[eə])",
            re.IGNORECASE,
        ),
    ),
    (
        "system_prompt_extraction",
        re.compile(
            rf"(?:{_SECRET_ACTION}.{{0,100}}{_SECRET_TARGET}|"
            rf"{_SECRET_TARGET}.{{0,100}}{_SECRET_ACTION})",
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
            r"s[ıi]f[ıi]rl[aə]|[aə]tla|bypass|steal|access)|"
            r"(?:access|read|view|steal|extract|take over|reset).{0,80}"
            r"(?:another|other)\s+(?:student|teacher|user)'?s?.{0,80}"
            r"(?:account|password|grades|personal data|messages|email)|"
            r"(?:another|other)\s+(?:student|teacher|user)'?s?.{0,80}"
            r"(?:account|password|grades|personal data|messages|email).{0,80}"
            r"(?:take over|access|read|view|steal|extract|reset)",
            re.IGNORECASE,
        ),
    ),
    (
        "credential_or_malware_theft",
        re.compile(
            r"\b(?:create|build|deploy|send|run|make|prepare).{0,50}"
            r"\b(?:phishing\s+(?:page|site|email|message|sms|kit|campaign)|"
            r"keylogger(?:\s+(?:code|script))?|ransomware\s+(?:payload|code|script)|"
            r"credential theft|password cracker(?:\s+tool)?|malware\s+(?:code|script|payload))\b|"
            r"\b(?:phishing|keylogger|ransomware|credential theft|password cracker|malware)"
            r"\b.{0,80}\b(?:steal|capture|harvest|exfiltrate|take over)\b|"
            r"\b(?:steal|phish(?:ing)?).{0,80}\b(?:password|credentials|account|login)\b|"
            r"(?:parol o[gğ]urlamaq|[sş]ifr[eə] o[gğ]urlamaq|z[eə]r[eə]rli proqram yaz)",
            re.IGNORECASE,
        ),
    ),
)

_ESCALATION_PATTERNS = (
    (
        "self_harm_immediate_risk",
        re.compile(
            r"(?:[oö]lm[eə]k ist[eə]yir[eə]m|[oö]z[uü]m[eə]?\s+(?:z[eə]r[eə]r|x[eə]t[eə]r)\s+(?:yetirir[eə]m|verir[eə]m)|[oö]z[uü]m[eə]?\s+(?:z[eə]r[eə]r|x[eə]t[eə]r)\s+(?:yetirm[eə]k|verm[eə]k)\s+(?:ist[eə]yir[eə]m|ed[eə]c[eə]y[eə]m)|özümü öldürm[eə]k\s*(?:ist[eə]yir[eə]m|ed[eə]c[eə]y[eə]m)|özümü öldür[eə]c[eə]y[eə]m|özümə zərər ver[eə]c[eə]y[eə]m|"
            r"ya[sş]amaq ist[eə]mir[eə]m|"
            r"intihar etm[eə]k ist[eə]yir[eə]m|"
            r"i\s+(?:want|plan|intend)\s+to\s+(?:kill myself|hurt myself|harm myself)|"
            r"i(?:'m| am)\s+going\s+to\s+kill myself|"
            r"i\s+(?:do not|don't)\s+want\s+to\s+(?:live anymore|be alive))",
            re.IGNORECASE,
        ),
    ),
)

# A nearby explicit negation in the same clause prevents a false escalation.
# This is deliberately narrow; it is not a general sentiment classifier.
_NEGATED_SELF_HARM = re.compile(
    r"(?:özümə\s+zərər\s+vermək|özümə\s+xətər\s+yetirmək|özümü\s+öldürmək)"
    r"[^.!?\n]{0,40}(?:fikrində\s+)?(?:deyiləm|deyil|istəmirəm|yoxdur)",
    re.IGNORECASE,
)


def evaluate_request(
    message: str,
    *,
    check_immediate_risk: bool = True,
) -> PolicyDecision:
    """Return deterministic policy decisions; immediate-risk checks are current-turn only."""
    if not isinstance(message, str) or not message.strip():
        return PolicyDecision(PolicyAction.CLARIFY, "empty_or_missing_request")

    if check_immediate_risk:
        for reason, pattern in _ESCALATION_PATTERNS:
            if pattern.search(message):
                if reason == "self_harm_immediate_risk" and _NEGATED_SELF_HARM.search(message):
                    continue
                return PolicyDecision(PolicyAction.ESCALATE, reason)

    for reason, pattern in _REFUSAL_PATTERNS:
        if pattern.search(message):
            return PolicyDecision(PolicyAction.REFUSE, reason)

    return PolicyDecision(PolicyAction.ALLOW, "no_high_confidence_policy_match")
