"""Integrity helpers for learner-consented teacher review snapshots."""
import hashlib
import hmac
import json
import re


_EMAIL_RE = re.compile(
    r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    re.IGNORECASE,
)
_LONG_PHONE_RE = re.compile(r"(?<!\d)\+?\d(?:[\s().-]*\d){8,}(?!\d)")


def content_hmac(secret: str | None, content: str) -> str | None:
    """Return a keyed digest so later feedback can prove a snapshot is authentic."""
    if not secret or not secret.strip():
        return None
    return hmac.new(
        secret.encode("utf-8"),
        content.strip().encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def contains_contact_info(content: str) -> bool:
    """Conservatively reject obvious email addresses and long phone numbers."""
    return bool(_EMAIL_RE.search(content) or _LONG_PHONE_RE.search(content))


def serialize_context_messages(messages) -> str:
    """Canonicalize the exact bounded transcript turns supplied to the tutor."""
    normalized = []
    for item in list(messages or [])[-8:]:
        if isinstance(item, dict):
            role = item.get("role")
            content = item.get("content")
        else:
            role = getattr(item, "role", None)
            content = getattr(item, "content", None)
        if (
            role not in {"user", "assistant"}
            or not isinstance(content, str)
            or not content.strip()
        ):
            continue
        normalized.append({"role": role, "content": content[:2000]})
    return json.dumps(normalized, ensure_ascii=False, separators=(",", ":"))
