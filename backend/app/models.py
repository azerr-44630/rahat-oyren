from datetime import date, datetime
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class User(Base):
    """Platform user account (admin, teacher, or student)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('admin', 'teacher', 'student')", name="ck_users_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    auth_version: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0"), nullable=False
    )
    email_verified: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    organization_memberships: Mapped[list["OrganizationMembership"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    created_classes: Mapped[list["Classroom"]] = relationship(
        back_populates="creator",
        foreign_keys="Classroom.created_by",
    )
    taught_classes: Mapped[list["Classroom"]] = relationship(
        back_populates="teacher",
        foreign_keys="Classroom.teacher_id",
    )
    class_memberships: Mapped[list["ClassMember"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="student",
        foreign_keys="Submission.student_id",
    )


class Organization(Base):
    """School or education center tenant."""

    __tablename__ = "organizations"
    __table_args__ = (
        CheckConstraint(
            "organization_type IN ('school', 'education_center')",
            name="ck_organizations_organization_type",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    organization_type: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    memberships: Mapped[list["OrganizationMembership"]] = relationship(
        back_populates="organization",
        cascade="all, delete-orphan",
    )
    classes: Mapped[list["Classroom"]] = relationship(
        back_populates="organization",
    )


class OrganizationMembership(Base):
    """Membership linking a user to an organization with role history."""

    __tablename__ = "organization_memberships"
    __table_args__ = (
        CheckConstraint(
            "role IN ('director', 'deputy', 'teacher', 'psychologist', 'student')",
            name="ck_organization_memberships_role",
        ),
        CheckConstraint(
            "(is_active IS TRUE AND ended_at IS NULL) "
            "OR (is_active IS FALSE AND ended_at IS NOT NULL)",
            name="ck_organization_memberships_active_ended_at",
        ),
        Index(
            "uq_org_memberships_active_org_user_role",
            "organization_id",
            "user_id",
            "role",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true"), nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    organization: Mapped["Organization"] = relationship(back_populates="memberships")
    user: Mapped["User"] = relationship(back_populates="organization_memberships")


class Classroom(Base):
    """Organization-scoped class group."""

    __tablename__ = "classes"
    __table_args__ = (
        CheckConstraint(
            "grade_level IS NULL OR grade_level BETWEEN 1 AND 11",
            name="ck_classes_grade_level",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"), index=True, nullable=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    teacher_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    grade_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    join_code: Mapped[str] = mapped_column(String(16), unique=True, index=True, nullable=False)
    is_archived: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    organization: Mapped["Organization | None"] = relationship(back_populates="classes")
    creator: Mapped["User"] = relationship(
        back_populates="created_classes",
        foreign_keys=[created_by],
    )
    teacher: Mapped["User | None"] = relationship(
        back_populates="taught_classes",
        foreign_keys=[teacher_id],
    )
    members: Mapped[list["ClassMember"]] = relationship(
        back_populates="classroom",
        cascade="all, delete-orphan",
    )
    assignments: Mapped[list["Assignment"]] = relationship(
        back_populates="classroom",
        cascade="all, delete-orphan",
    )


class ClassMember(Base):
    """Membership linking a user to a class."""

    __tablename__ = "class_members"
    __table_args__ = (
        UniqueConstraint("class_id", "user_id", name="uq_class_members_class_user"),
        CheckConstraint("role IN ('teacher', 'student')", name="ck_class_members_role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(
        String(32), default="student", server_default="student", nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    classroom: Mapped["Classroom"] = relationship(back_populates="members")
    user: Mapped["User"] = relationship(back_populates="class_memberships")


class QuestionBankItem(Base):
    """Organization-scoped teacher-authored question draft; never student-visible."""

    __tablename__ = "question_bank_items"
    __table_args__ = (
        CheckConstraint("grade_level BETWEEN 1 AND 11", name="ck_question_bank_items_grade_level"),
        CheckConstraint(
            "question_type IN ('multiple_choice', 'true_false', 'numeric', 'short_text')",
            name="ck_question_bank_items_question_type",
        ),
        CheckConstraint(
            "review_status IN ('draft', 'teacher_reviewed', 'approved', 'retired')",
            name="ck_question_bank_items_review_status",
        ),
        CheckConstraint(
            "rights_status IN ('review_required', 'unknown', 'verified_commercial', 'verified_noncommercial')",
            name="ck_question_bank_items_rights_status",
        ),
        Index(
            "ix_question_bank_items_org_grade_topic",
            "organization_id",
            "grade_level",
            "topic_code",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    subject_code: Mapped[str] = mapped_column(
        String(50), default="az-math", server_default="az-math", nullable=False
    )
    grade_level: Mapped[int] = mapped_column(Integer, nullable=False)
    topic_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    learning_outcome_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    question_type: Mapped[str] = mapped_column(String(32), nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[dict[str, str]] | None] = mapped_column(JSON, nullable=True)
    answer_key: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    license_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    rights_status: Mapped[str] = mapped_column(
        String(32), default="review_required", server_default="review_required", nullable=False
    )
    review_status: Mapped[str] = mapped_column(
        String(32), default="draft", server_default="draft", nullable=False
    )
    pedagogical_reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    pedagogical_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    rights_verified_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    rights_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class Assignment(Base):
    """Learning task or assessment assigned to a class."""

    __tablename__ = "assignments"
    __table_args__ = (
        CheckConstraint(
            "max_score IS NULL OR max_score >= 0",
            name="ck_assignments_max_score_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    max_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    due_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_published: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    classroom: Mapped["Classroom"] = relationship(back_populates="assignments")
    author: Mapped["User"] = relationship(foreign_keys=[created_by])
    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="assignment",
        cascade="all, delete-orphan",
    )


class AssignmentQuestionSnapshot(Base):
    """Immutable, versioned copy of an approved question attached to an assignment."""

    __tablename__ = "assignment_question_snapshots"
    __table_args__ = (
        UniqueConstraint("assignment_id", "position", name="uq_assignment_question_position"),
        UniqueConstraint("assignment_id", "question_id", name="uq_assignment_question_source"),
        CheckConstraint("position >= 0", name="ck_assignment_question_position_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assignments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("question_bank_items.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    source_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class AnswerAttempt(Base):
    """Append-only, server-graded answer attempt for one assignment question."""

    __tablename__ = "answer_attempts"
    __table_args__ = (
        UniqueConstraint(
            "snapshot_id",
            "student_id",
            "attempt_number",
            name="uq_answer_attempt_snapshot_student_number",
        ),
        CheckConstraint(
            "attempt_number BETWEEN 1 AND 3",
            name="ck_answer_attempt_number",
        ),
        CheckConstraint(
            "result_status IN ('correct', 'incorrect', 'manual_review')",
            name="ck_answer_attempt_result_status",
        ),
        Index(
            "ix_answer_attempts_student_snapshot",
            "student_id",
            "snapshot_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assignments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assignment_question_snapshots.id", ondelete="CASCADE"),
        index=True, nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    submitted_answer: Mapped[Any] = mapped_column(JSON, nullable=False)
    result_status: Mapped[str] = mapped_column(String(24), nullable=False)
    reason_code: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RecallReview(Base):
    """Append-only active-recall schedule event linked to verified answer evidence."""

    __tablename__ = "recall_reviews"
    __table_args__ = (
        UniqueConstraint("evidence_attempt_id", name="uq_recall_reviews_evidence_attempt"),
        UniqueConstraint("previous_review_id", name="uq_recall_reviews_previous_review"),
        CheckConstraint(
            "(evidence_attempt_id IS NOT NULL AND previous_review_id IS NULL) OR "
            "(evidence_attempt_id IS NULL AND previous_review_id IS NOT NULL)",
            name="ck_recall_reviews_single_evidence_source",
        ),
        CheckConstraint(
            "self_rating IN ('again', 'hard', 'good', 'easy')",
            name="ck_recall_reviews_self_rating",
        ),
        CheckConstraint(
            "applied_rating IN ('again', 'hard', 'good', 'easy')",
            name="ck_recall_reviews_applied_rating",
        ),
        CheckConstraint(
            "evidence_result IN ('correct', 'incorrect')",
            name="ck_recall_reviews_evidence_result",
        ),
        CheckConstraint(
            "interval_days BETWEEN 1 AND 3650",
            name="ck_recall_reviews_interval_days",
        ),
        CheckConstraint(
            "consecutive_successes BETWEEN 0 AND 10000",
            name="ck_recall_reviews_successes",
        ),
        Index("ix_recall_reviews_student_due", "student_id", "due_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assignment_question_snapshots.id", ondelete="CASCADE"),
        index=True, nullable=False
    )
    evidence_attempt_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("answer_attempts.id", ondelete="CASCADE"), nullable=True
    )
    previous_review_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("recall_reviews.id", ondelete="CASCADE"), nullable=True
    )
    self_rating: Mapped[str] = mapped_column(String(16), nullable=False)
    applied_rating: Mapped[str] = mapped_column(String(16), nullable=False)
    evidence_result: Mapped[str] = mapped_column(String(16), nullable=False)
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False)
    consecutive_successes: Mapped[int] = mapped_column(Integer, nullable=False)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Submission(Base):
    """Student submission and teacher feedback for an assignment."""

    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint(
            "assignment_id", "student_id", name="uq_submissions_assignment_student"
        ),
        CheckConstraint(
            "status IN ('draft', 'submitted', 'reviewed')",
            name="ck_submissions_status",
        ),
        CheckConstraint(
            "score IS NULL OR score >= 0",
            name="ck_submissions_score_non_negative",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    assignment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("assignments.id", ondelete="CASCADE"), index=True, nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default="draft", server_default="draft", nullable=False
    )
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    assignment: Mapped["Assignment"] = relationship(back_populates="submissions")
    student: Mapped["User"] = relationship(
        back_populates="submissions",
        foreign_keys=[student_id],
    )
    reviewer: Mapped["User | None"] = relationship(foreign_keys=[reviewed_by])


class AuditLog(Base):
    """Append-only organization-scoped audit log."""

    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="RESTRICT"), index=True, nullable=True
    )
    actor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    action: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, index=True, nullable=True)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True, nullable=False
    )


class MeetingRoom(Base):
    """Organization meeting room created by leadership."""

    __tablename__ = "meeting_rooms"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    meeting_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=text("true"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class MeetingRoomParticipant(Base):
    """Teacher/staff invitation and response for a meeting room."""

    __tablename__ = "meeting_room_participants"
    __table_args__ = (
        UniqueConstraint(
            "meeting_room_id", "user_id", name="uq_meeting_participants_room_user"
        ),
        CheckConstraint(
            "status IN ('invited', 'accepted', 'declined')",
            name="ck_meeting_room_participants_status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    meeting_room_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("meeting_rooms.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    invited_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), default="invited", server_default="invited", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class OrganizationDocument(Base):
    """Documents, summatives, and official materials added by director or deputy."""

    __tablename__ = "organization_documents"
    __table_args__ = (
        CheckConstraint(
            "doc_type IN ('document', 'summative', 'other')",
            name="ck_organization_documents_doc_type",
        ),
        CheckConstraint(
            "audience IN ('all', 'teachers', 'leadership')",
            name="ck_organization_documents_audience",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    doc_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    audience: Mapped[str] = mapped_column(
        String(32), default="all", server_default="all", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class AuthToken(Base):
    """Hashed, single-use email verification, password reset and teacher invitation tokens."""

    __tablename__ = "auth_tokens"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('email_verification', 'password_reset', 'teacher_invitation')",
            name="ck_auth_tokens_purpose",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RahatAILearningMemory(Base):
    """Minimal, learner-owned learning state. No psychological profile is stored."""

    __tablename__ = "rahat_ai_learning_memories"
    __table_args__ = (CheckConstraint("humor_preference IN ('unknown', 'welcome', 'avoid')", name="ck_rahat_ai_memory_humor_preference"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    topics: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    helpful_explanation_styles: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    learner_stated_interests: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    humor_preference: Mapped[str] = mapped_column(
        String(16), default="unknown", server_default="unknown", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class RahatAILearningEvent(Base):
    """Small, structured learning signals; never stores chat text or mood labels."""

    __tablename__ = "rahat_ai_learning_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('asked_for_reexplanation', 'requested_simpler_example', "
            "'learner_requested_break', 'learner_opted_out_of_humor', "
            "'learner_welcomed_humor', 'learner_self_reported_understood')",
            name="ck_rahat_ai_learning_events_type",
        ),
        Index("ix_rahat_ai_events_learner_created", "learner_id", "created_at"),
        CheckConstraint("source = 'learner_action'", name="ck_rahat_ai_learning_events_source"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    event_type: Mapped[str] = mapped_column(String(48), nullable=False)
    source: Mapped[str] = mapped_column(
        String(24), default="learner_action", server_default="learner_action", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RahatAIQualityRecord(Base):
    """Internal quality scores for Rahat AI, never learner-facing points."""

    __tablename__ = "rahat_ai_quality_records"
    __table_args__ = (
        Index("ix_rahat_ai_quality_learner_created", "learner_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    topic_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    question_hmac: Mapped[str | None] = mapped_column(String(64), nullable=True)
    answer_hmac: Mapped[str | None] = mapped_column(String(64), nullable=True)
    context_hmac: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_codes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    safety_violation: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )




class RahatAIReviewCase(Base):
    """Learner-consented question/answer snapshot for an organization teacher review."""

    __tablename__ = "rahat_ai_review_cases"
    __table_args__ = (
        CheckConstraint(
            "rating IN ('incorrect', 'unclear')",
            name="ck_rahat_ai_review_cases_rating",
        ),
        CheckConstraint(
            "status IN ('pending', 'reviewed')",
            name="ck_rahat_ai_review_cases_status",
        ),
        CheckConstraint(
            "review_outcome IS NULL OR review_outcome IN ('confirmed', 'refuted', 'needs_correction')",
            name="ck_rahat_ai_review_cases_outcome",
        ),
        Index(
            "ix_rahat_ai_review_cases_org_status_created",
            "organization_id",
            "status",
            "created_at",
        ),
        Index(
            "ix_rahat_ai_review_cases_learner_expires",
            "learner_id",
            "expires_at",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("rahat_ai_quality_records.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    learner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic_id: Mapped[str] = mapped_column(String(120), nullable=False)
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    context_messages: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list, nullable=False)
    learner_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    rating: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="pending", server_default="pending", nullable=False
    )
    review_outcome: Mapped[str | None] = mapped_column(String(24), nullable=True)
    reviewed_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SafeguardingReferral(Base):
    """Minimal AI-triggered safeguarding referral; never stores chat transcripts."""

    __tablename__ = "safeguarding_referrals"
    __table_args__ = (
        CheckConstraint(
            "source IN ('ai_signal')",
            name="ck_safeguarding_referrals_source",
        ),
        CheckConstraint(
            "risk_level IN ('support', 'serious', 'urgent')",
            name="ck_safeguarding_referrals_risk_level",
        ),
        CheckConstraint(
            "status IN ('pending_assignment', 'pending', 'acknowledged', 'in_progress', 'closed', 'escalated')",
            name="ck_safeguarding_referrals_status",
        ),
        CheckConstraint(
            "resolution_code IS NULL OR resolution_code IN ('support_provided', 'referred_to_service', 'no_contact', 'duplicate', 'false_positive', 'other')",
            name="ck_safeguarding_referrals_resolution",
        ),
        Index(
            "ix_safeguarding_referrals_org_assignee_status",
            "organization_id",
            "assigned_to",
            "status",
            "created_at",
        ),
        Index(
            "uq_safeguarding_referrals_open_learner_org",
            "organization_id",
            "learner_id",
            unique=True,
            postgresql_where=text("status IN ('pending_assignment', 'pending', 'acknowledged', 'in_progress', 'escalated')"),
            sqlite_where=text("status IN ('pending_assignment', 'pending', 'acknowledged', 'in_progress', 'escalated')"),
        ),
        Index("ix_safeguarding_referrals_expires", "expires_at"),
        Index("ix_safeguarding_referrals_sla", "status", "assigned_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="CASCADE"), index=True, nullable=False
    )
    learner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    assigned_to: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    source: Mapped[str] = mapped_column(
        String(24), default="ai_signal", server_default="ai_signal", nullable=False
    )
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    categories: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    reason_codes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), default="pending_assignment", server_default="pending_assignment", nullable=False
    )
    resolution_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class SafeguardingSystemEvent(Base):
    """System-generated safeguarding audit event without learner actor identifiers."""

    __tablename__ = "safeguarding_system_events"
    __table_args__ = (
        CheckConstraint(
            "actor_kind IN ('system', 'psychologist', 'director')",
            name="ck_safeguarding_system_events_actor_kind",
        ),
        Index("ix_safeguarding_system_events_org_created", "organization_id", "created_at"),
        Index("ix_safeguarding_system_events_referral", "referral_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    referral_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("safeguarding_referrals.id", ondelete="CASCADE"), nullable=False
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_kind: Mapped[str] = mapped_column(
        String(16), default="system", server_default="system", nullable=False
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class SafeguardingNotification(Base):
    """Generic, non-identifying email notification for a safeguarding referral."""

    __tablename__ = "safeguarding_notifications"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('new_referral', 'assignment', 'escalation', 'urgent')",
            name="ck_safeguarding_notifications_kind",
        ),
        CheckConstraint(
            "status IN ('pending', 'sent', 'failed')",
            name="ck_safeguarding_notifications_status",
        ),
        CheckConstraint("attempts >= 0", name="ck_safeguarding_notifications_attempts"),
        UniqueConstraint(
            "referral_id",
            "recipient_user_id",
            "kind",
            name="uq_safeguarding_notifications_referral_recipient_kind",
        ),
        Index("ix_safeguarding_notifications_due", "status", "next_attempt_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    referral_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("safeguarding_referrals.id", ondelete="CASCADE"), nullable=False
    )
    recipient_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="pending", server_default="pending", nullable=False
    )
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    next_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_error: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuthRateLimitBucket(Base):
    """Hashed, short-lived counters for authentication abuse protection."""

    __tablename__ = "auth_rate_limit_buckets"
    __table_args__ = (
        CheckConstraint("request_count >= 0", name="ck_auth_rate_limit_request_count"),
        Index("ix_auth_rate_limit_window_started_at", "window_started_at"),
    )

    bucket_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    window_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    request_count: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class RahatAIChatSession(Base):
    """Explicitly opted-in, learner-owned conversation history with a short TTL."""

    __tablename__ = "rahat_ai_chat_sessions"
    __table_args__ = (
        Index("ix_rahat_ai_chat_sessions_learner_expires", "learner_id", "expires_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    topic_id: Mapped[str] = mapped_column(String(120), nullable=False)
    messages: Mapped[list[dict[str, str]]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_activity_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)


class RahatAIUsageCounter(Base):
    """Per-learner daily request counter to control provider spend."""

    __tablename__ = "rahat_ai_usage_counters"
    __table_args__ = (
        UniqueConstraint("learner_id", "usage_date", name="uq_rahat_ai_usage_learner_date"),
        CheckConstraint("request_count >= 0", name="ck_rahat_ai_usage_request_count"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    learner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    usage_date: Mapped[date] = mapped_column(Date, nullable=False)
    request_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default=text("0"), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
