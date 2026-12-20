"""StudyFlow domain ORM models with UUID primary keys, constraints, and indexes."""

import uuid
from datetime import date, datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, utc_now

if TYPE_CHECKING:
    from app.models.user import User


class Video(TimestampMixin, Base):
    """Educational video owned by a specific user."""

    __tablename__ = "videos"
    __table_args__ = (
        UniqueConstraint("user_id", "source_url", name="uq_videos_user_source_url"),
        CheckConstraint("duration_seconds >= 0", name="non_negative_duration"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    platform: Mapped[str] = mapped_column(String(40), default="youtube", nullable=False)
    external_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    thumbnail_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="pending", index=True, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="videos")
    chapters: Mapped[list["VideoChapter"]] = relationship(
        back_populates="video",
        cascade="all, delete-orphan",
        order_by="VideoChapter.chapter_index",
    )
    transcripts: Mapped[list["Transcript"]] = relationship(
        back_populates="video",
        cascade="all, delete-orphan",
        order_by="Transcript.segment_index",
    )
    watch_progress: Mapped[list["WatchProgress"]] = relationship(
        back_populates="video", cascade="all, delete-orphan"
    )
    bookmarks: Mapped[list["Bookmark"]] = relationship(
        back_populates="video", cascade="all, delete-orphan"
    )
    study_sessions: Mapped[list["StudySession"]] = relationship(
        back_populates="video", passive_deletes=True
    )


class VideoChapter(TimestampMixin, Base):
    """Structured chapter belonging to a Video."""

    __tablename__ = "video_chapters"
    __table_args__ = (
        UniqueConstraint("video_id", "chapter_index", name="uq_chapters_video_index"),
        CheckConstraint("end_seconds >= start_seconds", name="valid_chapter_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    video_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("videos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    chapter_index: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    end_seconds: Mapped[int] = mapped_column(Integer, nullable=False)

    video: Mapped["Video"] = relationship(back_populates="chapters")
    notes: Mapped[list["GeneratedNote"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan"
    )
    questions: Mapped[list["MCQQuestion"]] = relationship(
        back_populates="chapter",
        cascade="all, delete-orphan",
        order_by="MCQQuestion.order_index",
    )
    assessment_attempts: Mapped[list["AssessmentAttempt"]] = relationship(
        back_populates="chapter", cascade="all, delete-orphan"
    )


class Transcript(TimestampMixin, Base):
    """Timestamped transcript segment for a Video."""

    __tablename__ = "transcripts"
    __table_args__ = (
        UniqueConstraint(
            "video_id", "language", "segment_index", name="uq_transcript_segment"
        ),
        CheckConstraint("end_seconds >= start_seconds", name="valid_transcript_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    video_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("videos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    language: Mapped[str] = mapped_column(String(16), default="en", index=True, nullable=False)
    segment_index: Mapped[int] = mapped_column(Integer, nullable=False)
    start_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    end_seconds: Mapped[float] = mapped_column(Float, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    video: Mapped["Video"] = relationship(back_populates="transcripts")


class GeneratedNote(TimestampMixin, Base):
    """Structured AI or user-authored note linked to a VideoChapter."""

    __tablename__ = "generated_notes"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    chapter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("video_chapters.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    note_type: Mapped[str] = mapped_column(
        String(32), default="summary", index=True, nullable=False
    )
    timestamp_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)

    user: Mapped["User"] = relationship(back_populates="notes")
    chapter: Mapped["VideoChapter"] = relationship(back_populates="notes")


class MCQQuestion(TimestampMixin, Base):
    """Multiple-choice question associated with a VideoChapter."""

    __tablename__ = "mcq_questions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    chapter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("video_chapters.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(
        String(20), default="medium", index=True, nullable=False
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    chapter: Mapped["VideoChapter"] = relationship(back_populates="questions")
    options: Mapped[list["MCQOption"]] = relationship(
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="MCQOption.option_key",
    )


class MCQOption(TimestampMixin, Base):
    """Answer option belonging to an MCQQuestion."""

    __tablename__ = "mcq_options"
    __table_args__ = (
        UniqueConstraint("question_id", "option_key", name="uq_mcq_option_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("mcq_questions.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    option_key: Mapped[str] = mapped_column(String(4), nullable=False)
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    question: Mapped["MCQQuestion"] = relationship(back_populates="options")


class AssessmentAttempt(TimestampMixin, Base):
    """Recorded quiz attempt submitted by a user for a chapter."""

    __tablename__ = "assessment_attempts"
    __table_args__ = (
        CheckConstraint(
            "score_percent >= 0 AND score_percent <= 100", name="valid_score_range"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    chapter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("video_chapters.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False)
    score_percent: Mapped[float] = mapped_column(Float, nullable=False)
    answers_json: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="assessment_attempts")
    chapter: Mapped["VideoChapter"] = relationship(back_populates="assessment_attempts")


class WatchProgress(TimestampMixin, Base):
    """Per-user playback position and completion state for a Video."""

    __tablename__ = "watch_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "video_id", name="uq_watch_progress_user_video"),
        CheckConstraint(
            "progress_percent >= 0 AND progress_percent <= 100",
            name="valid_progress_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    video_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("videos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    last_chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("video_chapters.id", ondelete="SET NULL"),
        nullable=True,
    )
    last_position_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    watched_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship(back_populates="watch_progress")
    video: Mapped["Video"] = relationship(back_populates="watch_progress")


class StudySession(TimestampMixin, Base):
    """Focused study session logged by a user (distinct from auth UserSession)."""

    __tablename__ = "study_sessions"
    __table_args__ = (
        CheckConstraint("duration_seconds >= 0", name="non_negative_session_duration"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    video_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("videos.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    focus_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, index=True, nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="study_sessions")
    video: Mapped["Video | None"] = relationship(back_populates="study_sessions")


class DailyActivity(TimestampMixin, Base):
    """Aggregated daily learning activity metrics for a user."""

    __tablename__ = "daily_activity"
    __table_args__ = (
        UniqueConstraint("user_id", "activity_date", name="uq_daily_activity_user_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    activity_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    study_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    videos_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    chapters_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notes_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attempts_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="daily_activities")


class Bookmark(TimestampMixin, Base):
    """Timestamped bookmark saved by a user within a Video."""

    __tablename__ = "bookmarks"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "video_id",
            "timestamp_seconds",
            name="uq_bookmark_user_video_time",
        ),
        CheckConstraint("timestamp_seconds >= 0", name="non_negative_bookmark_time"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    video_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("videos.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("video_chapters.id", ondelete="SET NULL"),
        nullable=True,
    )
    timestamp_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="bookmarks")
    video: Mapped["Video"] = relationship(back_populates="bookmarks")


class UserSettings(TimestampMixin, Base):
    """One-to-one learning preferences for a user."""

    __tablename__ = "user_settings"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_settings_user_id"),
        CheckConstraint(
            "playback_speed >= 0.5 AND playback_speed <= 3.0",
            name="valid_playback_speed",
        ),
        CheckConstraint("daily_goal_minutes >= 5", name="min_daily_goal"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    playback_speed: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    autoplay_next: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    preferred_language: Mapped[str] = mapped_column(String(16), default="en", nullable=False)
    daily_goal_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    email_digest_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    theme_preference: Mapped[str] = mapped_column(String(24), default="editorial", nullable=False)

    user: Mapped["User"] = relationship(back_populates="settings")
