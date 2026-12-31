from types import SimpleNamespace

from app.services.rahat_ai.models import DailyTeachingPlan, LearningMemory, SupportNeed
from app.services.rahat_ai.openai_service import generate_tutor_answer


class RejectIfOpenAIModerationCalled:
    def create(self, **kwargs):
        raise AssertionError("OpenAI moderation must not run when another adapter is injected")


class FakeResponses:
    def create(self, **kwargs):
        return SimpleNamespace(output_text="Gəlin bunu addım-addım həll edək.")


class FakeClient:
    def __init__(self):
        self.moderations = RejectIfOpenAIModerationCalled()
        self.responses = FakeResponses()


class ProviderOwnedModeration:
    provider = "example-provider"

    def __init__(self):
        self.flag_calls = []
        self.output_calls = []

    def flags(self, text):
        self.flag_calls.append(text)
        values = [text] if isinstance(text, str) else text
        return [False for value in values]

    def is_flagged(self, text):
        self.output_calls.append(text)
        return False


def test_injected_provider_moderation_is_used_without_openai_moderation():
    plan = DailyTeachingPlan(
        support_need=SupportNeed.GUIDED_PRACTICE,
        explanation_style="step_by_step",
        motivation_style="effort_and_progress",
        use_humor=False,
        career_context=None,
        opening_message="Salam!",
        next_step="Bir nümunə həll et.",
    )
    moderation = ProviderOwnedModeration()
    answer = generate_tutor_answer(
        settings=SimpleNamespace(openai_api_key="test-key", openai_model="gpt-test"),
        memory=LearningMemory(learner_id="learner-1"),
        plan=plan,
        topic_id="riyaziyyat",
        message="2 + 2 neçədir?",
        recent_messages=[],
        client=FakeClient(),
        moderation_adapter=moderation,
    )

    assert answer == "Gəlin bunu addım-addım həll edək."
    assert len(moderation.flag_calls) == 1
    assert moderation.flag_calls[0][-1] == "2 + 2 neçədir?"
    assert moderation.output_calls == ["Gəlin bunu addım-addım həll edək."]
