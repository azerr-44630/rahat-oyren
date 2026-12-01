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
