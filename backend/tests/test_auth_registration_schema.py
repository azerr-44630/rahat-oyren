from app.schemas import UserRegister


def test_public_registration_does_not_accept_role_escalation():
    payload = UserRegister(
        email="test@rahat.az",
        password="Password123!",
        display_name="Test Şagird",
        role="teacher",
    )

    assert not hasattr(payload, "role")
    assert payload.email == "test@rahat.az"
    assert payload.password == "Password123!"


def test_registration_password_is_optional_for_mailbox_owner_verification():
    payload = UserRegister(
        email="test@rahat.az",
        display_name="Test Şagird",
    )
    assert payload.password is None
