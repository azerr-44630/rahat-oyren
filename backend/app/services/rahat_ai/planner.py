"""Rule-based first version of Rahat AI's daily teaching-plan selector."""
from app.services.rahat_ai.models import (
    DailyTeachingPlan, LearningMemory, LearningSignal, LearningStatus,
    SupportNeed, TopicProgress, latest_topic,
)
from app.services.rahat_ai.safety import should_use_humor

def build_daily_plan(memory: LearningMemory, topic_id: str,
                     signals: tuple[LearningSignal, ...] | list[LearningSignal] = (),
                     *, lesson_context_allows_humor: bool = True) -> DailyTeachingPlan:
    """Select teaching behavior from learning evidence, never infer mental state."""
    topic = latest_topic(memory, topic_id) or TopicProgress(topic_id=topic_id)
    kinds = [s.kind for s in signals if s.topic_id in {None, topic_id}]
    reasons: list[str] = []

    if "learner_requested_break" in kinds:
        need = SupportNeed.OPTIONAL_BREAK
        reasons.append("learner_requested_break")
    elif "requested_simpler_example" in kinds or topic.recent_errors >= 3:
        need = SupportNeed.SIMPLER_EXPLANATION
        reasons.append("simplification_signal")
    elif "asked_for_reexplanation" in kinds or topic.recent_errors >= 1:
        need = SupportNeed.ALTERNATE_EXAMPLE
        reasons.append("reexplanation_signal")
    elif topic.status == LearningStatus.MASTERED and topic.independent_successes >= 3:
        need = SupportNeed.EXTENSION
        reasons.append("mastery_evidence")
    elif topic.status in {LearningStatus.INTRODUCED, LearningStatus.PRACTICING}:
        need = SupportNeed.GUIDED_PRACTICE
        reasons.append("practice_stage")
    else:
        need = SupportNeed.CONTINUE
        reasons.append("continue_current_path")

    style = memory.helpful_explanation_styles[0] if memory.helpful_explanation_styles else "step_by_step"
    if need == SupportNeed.SIMPLER_EXPLANATION:
        style = "concrete_simple_example"
    elif need == SupportNeed.ALTERNATE_EXAMPLE:
        style = "different_representation"
    elif need == SupportNeed.EXTENSION:
        style = "challenge_problem"

    # Humor preference is durable learner memory. Historical event rows must
    # never override a newer preference saved by the learner.
    use_humor = should_use_humor(memory.humor_preference, lesson_context_allows_humor)

    continue_opening = (
        "Salam! Bu mövzuya sıfırdan başlayaq. Addım-addım birlikdə öyrənəcəyik. 🌱"
        if topic.status == LearningStatus.NOT_STARTED
        else "Salam! Keçdiyimiz yerdən davam edək. Addım-addım irəliləyəcəyik. 😊"
    )
    openings = {
        SupportNeed.OPTIONAL_BREAK: "İstəsən, qısa fasilə verək. Hazır olanda davam edə bilərik. 🌿",
        SupportNeed.SIMPLER_EXPLANATION: "Gəlin bunu daha sadə nümunə ilə, addım-addım açaq. Tələsmirik. 😊",
        SupportNeed.ALTERNATE_EXAMPLE: "Bu dəfə başqa üsulla izah edim; bəlkə yeni nümunə mövzunu aydınlaşdırar. 😊",
        SupportNeed.GUIDED_PRACTICE: "Gəlin birlikdə bir nümunə həll edək, sonra növbətisini sən sınayarsan. 🌱",
        SupportNeed.EXTENSION: "Əvvəlki mövzuda yaxşı irəliləmisən. İndi bir az daha maraqlı tapşırığa keçək! 🚀",
        SupportNeed.REVIEW_PREREQUISITE: "Yeni mövzuya keçməzdən əvvəl lazım olan əvvəlki biliyi qısa xatırlayaq.",
        SupportNeed.CONTINUE: continue_opening,
    }
    next_steps = {
        SupportNeed.OPTIONAL_BREAK: "Şagird hazır olduqda dərsə qayıtmağı təklif et; fasiləyə görə xal və ya cəza tətbiq etmə.",
        SupportNeed.SIMPLER_EXPLANATION: "Bir konkret nümunə göstər, sonra kiçik yoxlama sualı ver.",
        SupportNeed.ALTERNATE_EXAMPLE: "Eyni anlayışı fərqli təsvir və ya gündəlik həyat nümunəsi ilə izah et.",
        SupportNeed.GUIDED_PRACTICE: "Birgə nümunədən sonra şagirdə müstəqil cəhd imkanı ver.",
        SupportNeed.EXTENSION: "Mənimsənilmiş bilik üzərində yeni, bir qədər çətin tapşırıq qur.",
        SupportNeed.REVIEW_PREREQUISITE: "Lazım olan ilkin anlayışı qısa təkrar et.",
        SupportNeed.CONTINUE: "Mövzunun növbəti kiçik addımına keç.",
    }
    return DailyTeachingPlan(
        support_need=need,
        explanation_style=style,
        motivation_style="autonomy_and_choice" if need == SupportNeed.OPTIONAL_BREAK else "effort_and_progress",
        use_humor=use_humor,
        career_context=memory.learner_stated_interests[0] if memory.learner_stated_interests else None,
        opening_message=openings[need],
        next_step=next_steps[need],
        rationale_codes=tuple(reasons),
    )
