"""SQLAlchemy ORM models for SMIbot."""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


# ── Base ──


class Base(DeclarativeBase):
    """Declarative base for all models."""
    pass


# ── Enums ──


class SourceType(str, enum.Enum):
    TELEGRAM = "telegram"
    TWITTER = "twitter"


# ── Models ──


class Source(Base):
    """A tracked news source (Telegram channel or Twitter/X account)."""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[SourceType] = mapped_column(Enum(SourceType), nullable=False)
    handle: Mapped[str] = mapped_column(String(255), nullable=False, comment="Channel username or Twitter handle")
    title: Mapped[str | None] = mapped_column(String(255), nullable=True, comment="Human-readable name")
    added_by: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="Telegram user ID who added this source")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # relationships
    posts: Mapped[list[Post]] = relationship(back_populates="source", cascade="all, delete-orphan")
    analysis_results: Mapped[list[AnalysisResult]] = relationship(back_populates="source", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Source {self.type.value}:{self.handle}>"


class Post(Base):
    """A single message / tweet fetched from a source."""

    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    raw_json: Mapped[dict | None] = mapped_column(JSONB, nullable=True, comment="Original API response")
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # relationships
    source: Mapped[Source] = relationship(back_populates="posts")

    def __repr__(self) -> str:
        return f"<Post src={self.source_id} len={len(self.text)}>"


class AnalysisRequest(Base):
    """A user-initiated comparison request."""

    __tablename__ = "analysis_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, nullable=False, comment="Telegram user ID")
    keywords: Mapped[str] = mapped_column(Text, nullable=False, comment="Comma-separated keywords")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # relationships
    results: Mapped[list[AnalysisResult]] = relationship(back_populates="request", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<AnalysisRequest user={self.user_id} kw='{self.keywords[:30]}'>"


class AnalysisResult(Base):
    """Per-source result linked to an analysis request."""

    __tablename__ = "analysis_results"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("analysis_requests.id", ondelete="CASCADE"), nullable=False)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id", ondelete="CASCADE"), nullable=False)
    posts_analyzed: Mapped[int] = mapped_column(default=0)
    sentiment_label: Mapped[str | None] = mapped_column(String(32), nullable=True, comment="positive / neutral / negative")
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    key_phrases: Mapped[dict | None] = mapped_column(JSONB, nullable=True, comment="List of top keywords")
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # relationships
    request: Mapped[AnalysisRequest] = relationship(back_populates="results")
    source: Mapped[Source] = relationship(back_populates="analysis_results")

    def __repr__(self) -> str:
        return f"<AnalysisResult req={self.request_id} src={self.source_id} sent={self.sentiment_label}>"
