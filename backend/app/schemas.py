from datetime import datetime
import math
from typing import Annotated, Any, Literal
import uuid
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class UserRegister(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    # Kept optional for API compatibility; registration never stores this value.
    # The mailbox owner chooses the account password after verification.
    password: str | None = Field(default=None, min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)


class UserLogin(BaseModel):
    email: str
    password: str


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)


class UserLookupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str
    role: str
    is_active: bool
    email_verified: bool = True
    created_at: datetime | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class OrganizationCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    slug: str = Field(min_length=2, max_length=100)
    organization_type: Literal["school", "education_center"]


class OrganizationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    organization_type: str
    is_active: bool
    created_at: datetime | None = None


class OrganizationMembershipCreate(BaseModel):
    user_id: uuid.UUID
    role: Literal["director", "deputy", "teacher", "psychologist", "student"]


class TeacherInvitationCreate(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    display_name: str = Field(min_length=1, max_length=120)


class OrganizationMembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID
    user_display_name: str | None = None
    user_email: str | None = None
    role: str
    is_active: bool
    joined_at: datetime | None = None
    ended_at: datetime | None = None


class ClassCreate(BaseModel):
    organization_id: uuid.UUID
    teacher_id: uuid.UUID | None = None
    name: str = Field(min_length=1, max_length=150)
    grade_level: int | None = Field(default=None, ge=1, le=11)
    description: str | None = Field(default=None, max_length=2000)
    join_code: str | None = Field(default=None, min_length=4, max_length=16)


class ClassRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID | None = None
    created_by: uuid.UUID
    teacher_id: uuid.UUID | None = None
    name: str
    grade_level: int | None = None
    description: str | None = None
    join_code: str | None = None
    is_archived: bool
    created_at: datetime | None = None


class ClassGradeUpdate(BaseModel):
    grade_level: int | None = Field(default=None, ge=1, le=11)


class ClassMemberAdd(BaseModel):
    user_id: uuid.UUID
    role: Literal["student", "teacher"] = "student"


class ClassJoinByCode(BaseModel):
    join_code: str = Field(min_length=4, max_length=16)


class AssignmentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    instructions: str | None = Field(default=None, max_length=10000)
    max_score: int | None = Field(default=None, ge=0)
    due_at: datetime | None = None
    is_published: bool = False


class AssignmentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    instructions: str | None = Field(default=None, max_length=10000)
    max_score: int | None = Field(default=None, ge=0)
    due_at: datetime | None = None
    is_published: bool | None = None


class AssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    class_id: uuid.UUID
    created_by: uuid.UUID
    title: str
    instructions: str | None = None
    max_score: int | None = None
    due_at: datetime | None = None
    is_published: bool
    created_at: datetime | None = None


class AssignmentQuestionAttach(BaseModel):
    question_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique_question_ids(self):
        if len(set(self.question_ids)) != len(self.question_ids):
            raise ValueError("Sual ID-ləri təkrarlana bilməz")
        return self


class AssignmentQuestionRead(BaseModel):
    id: uuid.UUID
    position: int
    question_id: uuid.UUID
    subject_code: str
    grade_level: int
    topic_code: str | None = None
    learning_outcome_code: str | None = None
    question_type: str
    prompt: str
    options: list[dict[str, str]] | None = None


class QuestionOption(BaseModel):
    id: str = Field(min_length=1, max_length=20)
    text: str = Field(min_length=1, max_length=300)


class QuestionBankItemCreate(BaseModel):
    organization_id: uuid.UUID
    grade_level: int = Field(ge=1, le=11)
    topic_code: str | None = Field(default=None, max_length=100)
    learning_outcome_code: str | None = Field(default=None, max_length=100)
    question_type: Literal["multiple_choice", "true_false", "numeric", "short_text"]
    prompt: str = Field(min_length=1, max_length=4000)
    options: list[QuestionOption] | None = Field(default=None, min_length=2, max_length=6)
    answer_key: dict[str, Any]
    source_reference: str | None = Field(default=None, max_length=500)
    license_reference: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_answer_structure(self):
        if not self.prompt.strip():
            raise ValueError("Sual mətni boş ola bilməz")

        if self.question_type == "multiple_choice":
            if not self.options or len(self.options) < 2:
                raise ValueError("Çoxseçimli sual üçün ən azı iki variant tələb olunur")
            if any(
                option.id != option.id.strip() or option.text != option.text.strip()
                for option in self.options
            ):
                raise ValueError("Variant ID və mətninin əvvəlində/sonunda boşluq olmamalıdır")
            option_ids = [option.id for option in self.options]
            if len(set(option_ids)) != len(option_ids):
                raise ValueError("Sual variantlarının ID-ləri təkrarlana bilməz")
            if set(self.answer_key) != {"option_id"}:
                raise ValueError("Çoxseçimli cavab açarı yalnız option_id saxlamalıdır")
            if self.answer_key["option_id"] not in option_ids:
                raise ValueError("Düzgün variant option siyahısında olmalıdır")
        elif self.question_type == "true_false":
            if self.options is not None:
                raise ValueError("Doğru/səhv sualında variant siyahısı göndərilməməlidir")
            if set(self.answer_key) != {"value"} or type(self.answer_key.get("value")) is not bool:
                raise ValueError("Doğru/səhv cavab açarı boolean value olmalıdır")
        elif self.question_type == "numeric":
            if self.options is not None:
                raise ValueError("Rəqəm sualında variant siyahısı göndərilməməlidir")
            value = self.answer_key.get("value")
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError("Rəqəm cavab açarında sonlu numeric value tələb olunur")
            tolerance = self.answer_key.get("tolerance", 0)
            if (
                isinstance(tolerance, bool)
                or not isinstance(tolerance, (int, float))
                or not math.isfinite(tolerance)
                or tolerance < 0
            ):
                raise ValueError("Rəqəm toleransı sonlu və mənfi olmayan ədəd olmalıdır")
            if set(self.answer_key) - {"value", "unit", "tolerance"}:
                raise ValueError("Rəqəm cavab açarında yalnız value, unit və tolerance ola bilər")
            if "unit" in self.answer_key and (
                not isinstance(self.answer_key["unit"], str)
                or len(self.answer_key["unit"]) > 40
            ):
                raise ValueError("Ölçü vahidi ən çox 40 simvolluq mətn olmalıdır")
        elif self.question_type == "short_text":
            if self.options is not None:
                raise ValueError("Açıq cavab sualında variant siyahısı göndərilməməlidir")
            accepted = self.answer_key.get("accepted_answers")
            if (
                set(self.answer_key) != {"accepted_answers"}
                or not isinstance(accepted, list)
                or not accepted
                or any(not isinstance(item, str) or not item.strip() for item in accepted)
                or len({item.strip().casefold() for item in accepted}) != len(accepted)
            ):
                raise ValueError("Açıq cavab üçün unikal, boş olmayan accepted_answers siyahısı tələb olunur")

        return self


class QuestionBankPedagogicalReview(BaseModel):
    decision: Literal["approve", "reject"]
    comment: str | None = Field(default=None, max_length=1000)


class QuestionBankRightsReview(BaseModel):
    rights_status: Literal[
        "verified_commercial",
        "verified_noncommercial",
        "review_required",
        "unknown",
    ]
    source_reference: str | None = Field(default=None, min_length=1, max_length=500)
    license_reference: str | None = Field(default=None, min_length=1, max_length=500)


class QuestionBankItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_by: uuid.UUID
    subject_code: str
    grade_level: int
    topic_code: str | None = None
    learning_outcome_code: str | None = None
    question_type: str
    prompt: str
    options: list[QuestionOption] | None = None
    answer_key: dict[str, Any]
    source_reference: str | None = None
    license_reference: str | None = None
    rights_status: str
    review_status: str
    pedagogical_reviewed_by: uuid.UUID | None = None
    pedagogical_reviewed_at: datetime | None = None
    rights_verified_by: uuid.UUID | None = None
    rights_verified_at: datetime | None = None
    can_review_pedagogy: bool = False
    can_review_rights: bool = False
    created_at: datetime | None = None


class AnswerAttemptCreate(BaseModel):
    answer: Any

    @model_validator(mode="after")
    def validate_answer_size_and_type(self):
        value = self.answer
        if isinstance(value, str):
            if len(value) > 2000:
                raise ValueError("Cavab 2000 simvoldan uzun ola bilməz")
        elif isinstance(value, bool) or value is None:
            pass
        elif isinstance(value, int):
            if abs(value) > 10**15:
                raise ValueError("Ədədi cavab icazə verilən həddi aşır")
        elif isinstance(value, float):
            if not math.isfinite(value) or abs(value) > 10**15:
                raise ValueError("Ədədi cavab etibarlı deyil")
        else:
            raise ValueError("Cavab mətn, ədəd və ya doğru/səhv tipində olmalıdır")
        return self


class AnswerAttemptRead(BaseModel):
    id: uuid.UUID
    snapshot_id: uuid.UUID
    attempt_number: int
    result_status: Literal["correct", "incorrect", "manual_review"]
    attempts_remaining: int
    created_at: datetime


class SubmissionCreate(BaseModel):
    content: str | None = Field(default=None, max_length=20000)
    submit: bool = True


class SubmissionUpdate(BaseModel):
    content: str | None = Field(default=None, max_length=20000)
    submit: bool | None = None


class SubmissionGrade(BaseModel):
    score: int = Field(ge=0)
    feedback: str | None = Field(default=None, max_length=4000)
    correction_reason: str | None = Field(default=None, min_length=1, max_length=500)


class SubmissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    assignment_id: uuid.UUID
    student_id: uuid.UUID
    content: str | None = None
    status: str
    score: int | None = None
    feedback: str | None = None
    submitted_at: datetime | None = None
    reviewed_at: datetime | None = None
    reviewed_by: uuid.UUID | None = None


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID | None = None
    actor_id: uuid.UUID
    action: str
    target_type: str
    target_id: uuid.UUID | None = None
    details: dict[str, Any] | None = None
    created_at: datetime


class MeetingRoomCreate(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=4000)
    meeting_url: str | None = Field(default=None, max_length=500)
    scheduled_at: datetime | None = None


class MeetingRoomRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_by: uuid.UUID
    title: str
    description: str | None = None
    meeting_url: str | None = None
    scheduled_at: datetime | None = None
    is_active: bool
    created_at: datetime | None = None


class MeetingParticipantInvite(BaseModel):
    user_id: uuid.UUID


class MeetingParticipantRespond(BaseModel):
    status: Literal["accepted", "declined"]


class MeetingParticipantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    meeting_room_id: uuid.UUID
    user_id: uuid.UUID
    invited_by: uuid.UUID
    status: str
    created_at: datetime | None = None


class OrganizationDocumentCreate(BaseModel):
    doc_type: Literal["document", "summative", "other"] = "document"
    title: str = Field(min_length=1, max_length=200)
    content: str | None = Field(default=None, max_length=20000)
    file_url: str | None = Field(default=None, max_length=500)
    audience: Literal["all", "teachers", "leadership"] = "all"


class OrganizationDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_by: uuid.UUID
    doc_type: str
    title: str
    content: str | None = None
    file_url: str | None = None
    audience: str
    created_at: datetime | None = None


class EmailOnly(BaseModel):
    email: str = Field(min_length=3, max_length=255)


class AuthTokenRequest(BaseModel):
    token: str = Field(min_length=20, max_length=256)


class EmailVerificationRequest(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class PasswordResetRequest(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class TeacherInvitationAccept(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class RahatAIMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=3000)


class RahatAIChatSessionCreate(BaseModel):
    topic_id: str = Field(min_length=1, max_length=120)
    confirm_persistent_storage: Literal[True]


class RahatAIChatSessionRead(BaseModel):
    session_id: uuid.UUID
    topic_id: str
    messages: list[RahatAIMessage]
    created_at: datetime
    expires_at: datetime
    retention_days: int = 30


class RahatAIChatRequest(BaseModel):
    topic_id: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1, max_length=3000)
    recent_messages: list[RahatAIMessage] = Field(default_factory=list, max_length=8)
    session_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    subject_code: str | None = Field(default=None, min_length=2, max_length=40, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    language: Literal["az", "ru", "en"] = "az"


class RahatAIPlanRequest(BaseModel):
    topic_id: str = Field(min_length=1, max_length=120)


class RahatAILearningSignalCreate(BaseModel):
    topic_id: str | None = Field(default=None, max_length=120)
    signal: Literal[
        "asked_for_reexplanation",
        "requested_simpler_example",
        "learner_requested_break",
        "learner_opted_out_of_humor",
        "learner_welcomed_humor",
        "learner_self_reported_understood",
    ]


LearnerStatedInterest = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=60),
]


class RahatAIMemoryUpdate(BaseModel):
    learner_stated_interests: list[LearnerStatedInterest] = Field(
        default_factory=list,
        max_length=5,
    )
    humor_preference: Literal["unknown", "welcome", "avoid"] = "unknown"


class RahatAISourceRead(BaseModel):
    record_id: str
    source_id: str
    source_reference: str | None = None
    topic_id: str
    lesson_id: str
    license_id: str
    license_version: str | None = None
    review_audit_reference: str | None = None
    reviewed_by: str | None = None
    reviewed_at: str | None = None
    grade_level: int | None = Field(default=None, ge=1, le=11)
    subject_code: str | None = None
    language: Literal["az", "ru", "en"] | None = None
    curriculum_standard_code: str | None = None
    curriculum_source_reference: str | None = None
    retrieval_score: float = Field(ge=0)


class RahatAIChatResponse(BaseModel):
    answer: str
    topic_id: str
    session_id: uuid.UUID | None = None
    support_need: str
    explanation_style: str
    use_humor: bool
    next_step: str
    decision_map: dict[str, Any]
    request_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    route: Literal["local", "fallback", "blocked"] = "fallback"
    posterior: float | None = Field(default=None, ge=0, le=1)
    sources: list[RahatAISourceRead] = Field(default_factory=list, max_length=20)
    fallback_reason: str | None = Field(default=None, max_length=100)
    context_messages: list[RahatAIMessage] = Field(default_factory=list, max_length=8)
    grade_level: int | None = Field(default=None, ge=1, le=11)
    subject_code: str | None = None
    language: Literal["az", "ru", "en"] = "az"


class RahatAIFeedbackRequest(BaseModel):
    request_id: uuid.UUID
    rating: Literal["correct", "incorrect", "unclear"]
    share_with_teacher: bool = False
    organization_id: uuid.UUID | None = None
    question_text: str | None = Field(default=None, min_length=1, max_length=3000)
    answer_text: str | None = Field(default=None, min_length=1, max_length=6000)
    context_messages: list[RahatAIMessage] = Field(default_factory=list, max_length=8)
    comment: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_teacher_review_sharing(self):
        shared_fields = (
            self.organization_id is not None
            or self.question_text is not None
            or self.answer_text is not None
            or bool(self.context_messages)
            or self.comment is not None
        )
        if self.share_with_teacher:
            if self.rating not in {"incorrect", "unclear"}:
                raise ValueError("Müəllim yoxlaması yalnız incorrect və ya unclear rəyi üçün mümkündür")
            if (
                self.organization_id is None
                or not self.question_text
                or not self.question_text.strip()
                or not self.answer_text
                or not self.answer_text.strip()
            ):
                raise ValueError("Müəllim yoxlaması üçün məktəb, sual və cavab tələb olunur")
        elif shared_fields:
            raise ValueError("Sual və cavab yalnız müəllimlə paylaşmağa açıq razılıq olduqda göndərilə bilər")
        return self


class RahatAIFeedbackResponse(BaseModel):
    request_id: uuid.UUID
    accepted: bool = True
    review_status: Literal["recorded", "pending_review"] = "recorded"
    review_case_id: uuid.UUID | None = None


class RahatAIReviewCaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    request_id: uuid.UUID
    organization_id: uuid.UUID
    topic_id: str
    question_text: str
    answer_text: str
    context_messages: list[RahatAIMessage] = Field(default_factory=list)
    learner_comment: str | None = None
    consent_at: datetime
    rating: Literal["incorrect", "unclear"]
    status: Literal["pending", "reviewed"]
    review_outcome: Literal["confirmed", "refuted", "needs_correction"] | None = None
    reviewed_by: uuid.UUID | None = None
    resolution_note: str | None = None
    created_at: datetime
    updated_at: datetime
    expires_at: datetime


class RahatAIReviewResolution(BaseModel):
    outcome: Literal["confirmed", "refuted", "needs_correction"]
    resolution_note: str = Field(min_length=1, max_length=2000)



class SafeguardingPsychologistCaseRead(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    learner_id: uuid.UUID
    learner_display_name: str
    risk_level: Literal["support", "serious", "urgent"]
    categories: list[str] = Field(default_factory=list)
    status: Literal["pending", "acknowledged", "in_progress", "escalated", "closed"]
    assigned_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    acknowledged_at: datetime | None = None
    closed_at: datetime | None = None
    resolution_code: Literal[
        "support_provided", "referred_to_service", "no_contact",
        "duplicate", "false_positive", "other"
    ] | None = None
    expires_at: datetime


class SafeguardingDispatchRead(BaseModel):
    """Anonymized routing data; deliberately excludes learner identifiers."""
    id: uuid.UUID
    risk_level: Literal["support", "serious", "urgent"]
    categories: list[str] = Field(default_factory=list)
    created_at: datetime
    status: Literal["pending_assignment", "pending", "escalated"]


class SafeguardingAssignmentRequest(BaseModel):
    psychologist_user_id: uuid.UUID


class SafeguardingCaseStatusUpdate(BaseModel):
    status: Literal["acknowledged", "in_progress", "escalated", "closed"]
    resolution_code: Literal[
        "support_provided", "referred_to_service", "no_contact",
        "duplicate", "false_positive", "other"
    ] | None = None

    @model_validator(mode="after")
    def require_resolution_for_closed_case(self):
        if self.status == "closed" and self.resolution_code is None:
            raise ValueError("Müraciəti bağlamaq üçün nəticə kodu tələb olunur")
        if self.status != "closed" and self.resolution_code is not None:
            raise ValueError("Nəticə kodu yalnız müraciət bağlanarkən göstərilə bilər")
        return self


class StudentLearningHistoryItem(BaseModel):
    attempt_id: uuid.UUID
    assignment_id: uuid.UUID
    assignment_title: str
    snapshot_id: uuid.UUID
    subject_code: str | None = None
    topic_code: str | None = None
    prompt: str | None = None
    question_type: str | None = None
    attempt_number: int
    result_status: Literal["correct", "incorrect", "manual_review"]
    created_at: datetime


class ClassLearningAnalyticsStudent(BaseModel):
    student_id: uuid.UUID
    student_name: str
    attempt_count: int
    questions_attempted: int
    correct_count: int
    incorrect_count: int
    manual_review_count: int
    accuracy_percent: float | None = None


class ClassLearningAnalyticsRead(BaseModel):
    class_id: uuid.UUID
    student_count: int
    attempt_count: int
    correct_count: int
    incorrect_count: int
    manual_review_count: int
    accuracy_percent: float | None = None
    students: list[ClassLearningAnalyticsStudent]



class RecallReviewCreate(BaseModel):
    evidence_attempt_id: uuid.UUID
    rating: Literal["again", "hard", "good", "easy"]


class RecallReviewRead(BaseModel):
    id: uuid.UUID
    snapshot_id: uuid.UUID
    prompt: str | None = None
    question_type: str
    options: list[dict[str, str]] | None = None
    subject_code: str | None = None
    topic_code: str | None = None
    self_rating: Literal["again", "hard", "good", "easy"]
    applied_rating: Literal["again", "hard", "good", "easy"]
    evidence_result: Literal["correct", "incorrect"]
    interval_days: int
    consecutive_successes: int
    reviewed_at: datetime
    due_at: datetime


class RecallReviewDeleteRead(BaseModel):
    deleted_count: int



class RecallReviewComplete(BaseModel):
    answer: Any
    rating: Literal["again", "hard", "good", "easy"]

    @model_validator(mode="after")
    def validate_answer(self):
        value = self.answer
        if isinstance(value, str):
            if len(value) > 2000:
                raise ValueError("Cavab 2000 simvoldan uzun ola bilməz")
        elif isinstance(value, bool):
            pass
        elif isinstance(value, int):
            if abs(value) > 10**15:
                raise ValueError("Ədədi cavab icazə verilən həddi aşır")
        elif isinstance(value, float):
            if not math.isfinite(value) or abs(value) > 10**15:
                raise ValueError("Ədədi cavab etibarlı deyil")
        else:
            raise ValueError("Cavab mətn, ədəd və ya doğru/səhv tipində olmalıdır")
        return self



class ClassRecallAnalyticsItem(BaseModel):
    review_id: uuid.UUID
    snapshot_id: uuid.UUID
    prompt: str | None = None
    subject_code: str | None = None
    topic_code: str | None = None
    evidence_result: Literal["correct", "incorrect"]
    applied_rating: Literal["again", "hard", "good", "easy"]
    interval_days: int
    consecutive_successes: int
    reviewed_at: datetime
    due_at: datetime
    status: Literal["due", "scheduled"]


class ClassRecallAnalyticsStudent(BaseModel):
    student_id: uuid.UUID
    student_name: str
    due_count: int
    scheduled_count: int
    items: list[ClassRecallAnalyticsItem]


class ClassRecallAnalyticsRead(BaseModel):
    class_id: uuid.UUID
    student_count: int
    due_count: int
    scheduled_count: int
    students: list[ClassRecallAnalyticsStudent]
