from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StrictBool,
    StringConstraints,
)

Name = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=100, pattern=r"^[^\x00-\x1f]+$"
    ),
]
Password = Annotated[str, Field(min_length=10, max_length=128)]
Language = Literal["en", "hi", "gu"]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class Login(Input):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class Register(Login):
    password: Password
    full_name: Name
    study_questions: StrictBool = False
    study_eligible: StrictBool = False


class Profile(Input):
    full_name: Name | None = None
    preferred_language: Language | None = None


class PasswordChange(Input):
    current_password: str = Field(max_length=128)
    new_password: Password


class Account(Input):
    role: Literal["admin", "user"] | None = None
    active: bool | None = None


class PublicUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    full_name: str
    email: str
    preferred_language: Language
    role: str
    active: bool
    created_at: datetime


class Title(Input):
    title: Name


class Vote(Input):
    rating: Literal[-1, 1]
    comment: str | None = Field(None, max_length=500)


class Chat(Input):
    conversation_id: UUID | None = None
    question: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=2000, pattern=r"^[^\x00]+$"
        ),
    ]
    provider: (
        Literal[
            "gemini", "openai", "ollama", "extractive", "education", "study", "library"
        ]
        | None
    ) = None
    language: Language | None = None
    document_id: UUID | None = None
    page_number: int | None = Field(None, ge=1)
    regenerate: bool = False
