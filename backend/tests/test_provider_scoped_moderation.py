import pytest

from app.services.rahat_ai.moderation import (
    ModerationAdapterUnavailable,
    OpenAIModerationAdapter,
    get_moderation_adapter,
)


class StubModerationAdapter:
    def __init__(self, provider):
        self.provider = provider

    def flags(self, text):
        values = [text] if isinstance(text, str) else text
        return [False for _ in values]

    def is_flagged(self, text):
        return False


class FakeModerations:
    def __init__(self):
        self.calls = []

    def create(self, *, model, input):
        self.calls.append({"model": model, "input": input})
        values = input if isinstance(input, list) else [input]
        return type(
            "ModerationResponse",
            (),
            {"results": [type("Result", (), {"flagged": False})() for _ in values]},
        )()


class FakeClient:
    def __init__(self):
        self.moderations = FakeModerations()


def test_openai_moderation_adapter_uses_openai_moderation_model():
    client = FakeClient()
    adapter = OpenAIModerationAdapter(client)

    assert adapter.provider == "openai"
    assert adapter.flags(["salam", "riyaziyyat"]) == [False, False]
    assert adapter.is_flagged("təhlükəsiz mətn") is False
    assert all(
        call["model"] == "omni-moderation-latest"
        for call in client.moderations.calls
    )


def test_moderation_registry_resolves_exact_provider_without_cross_fallback():
    openai_adapter = OpenAIModerationAdapter(FakeClient())
    gemini_adapter = StubModerationAdapter("gemini")
    deepseek_adapter = StubModerationAdapter("deepseek")
    registry = {
        "openai": openai_adapter,
        "gemini": gemini_adapter,
        "deepseek": deepseek_adapter,
    }

    assert get_moderation_adapter("openai", registry) is openai_adapter
    assert get_moderation_adapter("gemini", registry) is gemini_adapter
    assert get_moderation_adapter("deepseek", registry) is deepseek_adapter


def test_missing_deepseek_adapter_does_not_fall_back_to_openai_or_gemini():
    registry = {
        "openai": OpenAIModerationAdapter(FakeClient()),
        "gemini": StubModerationAdapter("gemini"),
    }

    with pytest.raises(ModerationAdapterUnavailable):
        get_moderation_adapter("deepseek", registry)


def test_registry_rejects_adapter_registered_under_wrong_provider_name():
    with pytest.raises(ValueError):
        get_moderation_adapter(
            "deepseek",
            {"deepseek": StubModerationAdapter("openai")},
        )



def test_openai_moderation_rejects_missing_flagged_decision():
    class MalformedModerations:
        def create(self, *, model, input):
            return type(
                "ModerationResponse",
                (),
                {"results": [type("Result", (), {})()]},
            )()

    client = FakeClient()
    client.moderations = MalformedModerations()
    adapter = OpenAIModerationAdapter(client)

    with pytest.raises(RuntimeError, match="etibarlı flagged"):
        adapter.flags("salam")
