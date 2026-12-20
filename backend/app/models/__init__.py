from datetime import date, datetime
from uuid import UUID, uuid4

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped as M
from sqlalchemy.orm import mapped_column as col

from app.core.config import settings


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}
    id: M[UUID] = col(primary_key=True, default=uuid4)


class Created:
    created_at: M[datetime] = col(server_default=func.now(), index=True)


class Updated(Created):
    updated_at: M[datetime] = col(
        server_default=func.now(), onupdate=func.now(), index=True
    )


class StudyBudget(Base):
    __tablename__ = "study_budgets"
    day: M[date] = col(unique=True)
    used: M[int]


class User(Updated, Base):
    __tablename__ = "users"
    full_name: M[str]
    email: M[str] = col(unique=True)
    password_hash: M[str]
    role: M[str] = col(default="user")
    preferred_language: M[str] = col(default="en")
    active: M[bool] = col(default=True)
    study_accepted: M[datetime | None]
    study_questions: M[bool] = col(default=False, server_default="false")
    study_day: M[date | None]
    study_used: M[int] = col(default=0, server_default="0")
    __table_args__ = (CheckConstraint("role IN ('user','admin')"),)


class Conversation(Updated, Base):
    __tablename__ = "conversations"
    user_id: M[UUID] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: M[str] = col(default="New chat")
    __table_args__ = (Index("ix_history", "user_id", "updated_at"),)


class Message(Created, Base):
    __tablename__ = "messages"
    conversation_id: M[UUID] = col(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    role: M[str]
    content: M[str]
    model_name: M[str | None]
    provider: M[str | None]
    response_time: M[float | None]
    retrieval_ms: M[float | None]
    best_score: M[float | None]
    outcome: M[str | None]
    study_query: M[str | None] = col(String(500))
    study_sources: M[list[dict] | None] = col(JSONB)
    __table_args__ = (
        Index("ix_thread", "conversation_id", "created_at"),
        CheckConstraint("role IN ('user','assistant')"),
    )


class TopicVector(Base):
    __tablename__ = "topic_vectors"
    url: M[str] = col(unique=True)
    edition: M[str]
    embedding: M[list] = col(Vector(384))


class Document(Created, Base):
    __tablename__ = "documents"
    title: M[str]
    filename: M[str]
    file_hash: M[str] = col(unique=True)
    source_url: M[str | None]
    source_license: M[str]
    file_size: M[int]
    total_pages: M[int]
    processing_status: M[str] = col(default="queued", index=True)
    progress: M[int] = col(default=0)
    error: M[str | None]
    uploaded_by: M[UUID | None] = col(ForeignKey("users.id", ondelete="SET NULL"))


class DocumentFile(Base):
    """Keep PDF bytes separate from all dashboard and search queries."""

    __tablename__ = "document_files"
    document_id: M[UUID] = col(
        ForeignKey("documents.id", ondelete="CASCADE"), unique=True
    )
    content: M[bytes]


class Chunk(Created, Base):
    __tablename__ = "document_chunks"
    document_id: M[UUID] = col(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    chunk_index: M[int]
    page_number: M[int]
    content: M[str]
    token_count: M[int]
    embedding: M[list[float]] = col(Vector(settings.embedding_dimension))
    embedding_model: M[str]
    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index"),
        Index(
            "ix_vector",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )


class Citation(Base):
    __tablename__ = "message_citations"
    message_id: M[UUID] = col(ForeignKey("messages.id", ondelete="CASCADE"), index=True)
    document_chunk_id: M[UUID] = col(
        ForeignKey("document_chunks.id", ondelete="CASCADE"), index=True
    )
    citation_index: M[int]
    similarity_score: M[float]
    __table_args__ = (UniqueConstraint("message_id", "citation_index"),)


class Feedback(Created, Base):
    __tablename__ = "feedback"
    user_id: M[UUID] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    message_id: M[UUID] = col(ForeignKey("messages.id", ondelete="CASCADE"), index=True)
    rating: M[int]
    comment: M[str | None]
    __table_args__ = (
        UniqueConstraint("user_id", "message_id"),
        CheckConstraint("rating IN (-1,1)"),
    )


class RefreshSession(Base):
    __tablename__ = "refresh_sessions"
    user_id: M[UUID] = col(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: M[str] = col(unique=True)
    expires_at: M[datetime] = col(index=True)
    revoked_at: M[datetime | None]
