from datetime import datetime
from typing import Literal
import uuid
from pydantic import BaseModel, ConfigDict, Field


class UserRegister(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)
    role: Literal["student", "teacher"] = "student"


class UserLogin(BaseModel):
    email: str
    password: str


class UserUpdate(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str
    role: str
    is_active: bool
    created_at: datetime | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserRead


class ClassCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=2000)
    join_code: str | None = Field(default=None, min_length=4, max_length=16)


class ClassRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    teacher_id: uuid.UUID
    name: str
    description: str | None = None
    join_code: str
    is_archived: bool
    created_at: datetime | None = None


class ClassMemberAdd(BaseModel):
    user_id: uuid.UUID
    role: Literal["student", "teacher"] = "student"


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


class SubmissionCreate(BaseModel):
    content: str | None = Field(default=None, max_length=20000)
    submit: bool = True


class SubmissionUpdate(BaseModel):
    content: str | None = Field(default=None, max_length=20000)
    submit: bool | None = None


class SubmissionGrade(BaseModel):
    score: int = Field(ge=0)
    feedback: str | None = Field(default=None, max_length=4000)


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
