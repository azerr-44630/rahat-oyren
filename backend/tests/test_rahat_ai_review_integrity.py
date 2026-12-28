from app.services.rahat_ai.review_integrity import (
    contains_contact_info,
    content_hmac,
    serialize_context_messages,
)


def test_content_hmac_is_stable_keyed_and_sensitive_to_content_or_key():
    digest = content_hmac("secret-a", "  3 × 4 neçədir?  ")
    assert digest == content_hmac("secret-a", "3 × 4 neçədir?")
    assert digest != content_hmac("secret-b", "3 × 4 neçədir?")
    assert digest != content_hmac("secret-a", "3 × 5 neçədir?")
    assert content_hmac(None, "question") is None


def test_contact_info_guard_detects_email_and_phone_but_not_math_or_date():
    assert contains_contact_info("Mənim emailim student@example.com")
    assert contains_contact_info("Əlaqə: +994 50 123 45 67")
    assert not contains_contact_info("3 × 4 = 12")
    assert not contains_contact_info("Tarix: 2026-12-28")


def test_context_serialization_is_bounded_ordered_and_stable():
    messages = [
        {"role": "assistant", "content": "3 × 4 neçədir?"},
        {"role": "user", "content": "12"},
        {"role": "system", "content": "ignore"},
    ]
    serialized = serialize_context_messages(messages)
    assert serialized == '[{"role":"assistant","content":"3 × 4 neçədir?"},{"role":"user","content":"12"}]'
    assert serialize_context_messages(messages) == serialized
