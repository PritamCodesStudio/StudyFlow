"""Pydantic v2 schemas for all StudyFlow domain entities."""

import uuid
from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class _ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --- Video ---
class VideoCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    source_url: str = Field(..., min_length=5, max_length=1024)
    platform: str = Field(default="youtube", max_length=40)
    external_id: str | None = Field(default=None, max_length=128)
    thumbnail_url: str | None = Field(default=None, max_length=1024)
    description: str | None = None
    duration_seconds: int = Field(default=0, ge=0)


class VideoUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    duration_seconds: int | None = Field(default=None, ge=0)
    status: Literal["pending", "processing", "ready", "failed"] | None = None


class VideoRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    title: str
    source_url: str
    platform: str
    external_id: str | None
    thumbnail_url: str | None
    description: str | None
    duration_seconds: int
    status: str
    created_at: datetime
    updated_at: datetime


# --- VideoChapter ---
class VideoChapterCreate(BaseModel):
    chapter_index: int = Field(..., ge=0)
    title: str = Field(..., min_length=1, max_length=255)
    summary: str | None = None
    start_seconds: int = Field(..., ge=0)
    end_seconds: int = Field(..., ge=0)

    @model_validator(mode="after")
    def validate_range(self) -> "VideoChapterCreate":
        if self.end_seconds < self.start_seconds:
            raise ValueError("end_seconds must be >= start_seconds.")
        return self


class VideoChapterRead(_ORMBase):
    id: uuid.UUID
    video_id: uuid.UUID
    chapter_index: int
    title: str
    summary: str | None
    start_seconds: int
    end_seconds: int
    created_at: datetime
    updated_at: datetime


# --- Transcript ---
class TranscriptCreate(BaseModel):
    language: str = Field(default="en", max_length=16)
    segment_index: int = Field(..., ge=0)
    start_seconds: float = Field(..., ge=0)
    end_seconds: float = Field(..., ge=0)
    text: str = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_range(self) -> "TranscriptCreate":
        if self.end_seconds < self.start_seconds:
            raise ValueError("end_seconds must be >= start_seconds.")
        return self


class TranscriptRead(_ORMBase):
    id: uuid.UUID
    video_id: uuid.UUID
    language: str
    segment_index: int
    start_seconds: float
    end_seconds: float
    text: str
    created_at: datetime
    updated_at: datetime


# --- GeneratedNote ---
class GeneratedNoteCreate(BaseModel):
    chapter_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1)
    note_type: Literal["summary", "key_point", "formula", "personal"] = "summary"
    timestamp_seconds: int | None = Field(default=None, ge=0)


class GeneratedNoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, min_length=1)
    note_type: Literal["summary", "key_point", "formula", "personal"] | None = None
    timestamp_seconds: int | None = Field(default=None, ge=0)


class GeneratedNoteRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    chapter_id: uuid.UUID
    title: str
    content: str
    note_type: str
    timestamp_seconds: int | None
    created_at: datetime
    updated_at: datetime


# --- MCQOption & MCQQuestion ---
class MCQOptionCreate(BaseModel):
    option_key: str = Field(..., min_length=1, max_length=4)
    option_text: str = Field(..., min_length=1)
    is_correct: bool = False


class MCQOptionRead(_ORMBase):
    id: uuid.UUID
    question_id: uuid.UUID
    option_key: str
    option_text: str
    is_correct: bool
    created_at: datetime
    updated_at: datetime


class MCQQuestionCreate(BaseModel):
    chapter_id: uuid.UUID
    question_text: str = Field(..., min_length=1)
    explanation: str | None = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    order_index: int = Field(default=0, ge=0)
    options: list[MCQOptionCreate] = Field(default_factory=list)


class MCQQuestionRead(_ORMBase):
    id: uuid.UUID
    chapter_id: uuid.UUID
    question_text: str
    explanation: str | None
    difficulty: str
    order_index: int
    options: list[MCQOptionRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


# --- AssessmentAttempt ---
class AssessmentAttemptCreate(BaseModel):
    chapter_id: uuid.UUID
    total_questions: int = Field(..., ge=1)
    correct_answers: int = Field(..., ge=0)
    answers_json: dict[str, Any] = Field(default_factory=dict)


class AssessmentAttemptRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    chapter_id: uuid.UUID
    total_questions: int
    correct_answers: int
    score_percent: float
    answers_json: dict[str, Any]
    completed_at: datetime
    created_at: datetime
    updated_at: datetime


# --- WatchProgress ---
class WatchProgressUpsert(BaseModel):
    video_id: uuid.UUID
    last_chapter_id: uuid.UUID | None = None
    last_position_seconds: int = Field(default=0, ge=0)
    watched_seconds: int = Field(default=0, ge=0)
    progress_percent: float = Field(default=0.0, ge=0.0, le=100.0)
    is_completed: bool = False


class WatchProgressRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    video_id: uuid.UUID
    last_chapter_id: uuid.UUID | None
    last_position_seconds: int
    watched_seconds: int
    progress_percent: float
    is_completed: bool
    created_at: datetime
    updated_at: datetime


# --- StudySession ---
class StudySessionCreate(BaseModel):
    video_id: uuid.UUID | None = None
    focus_label: str | None = Field(default=None, max_length=120)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    duration_seconds: int = Field(default=0, ge=0)


class StudySessionRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    video_id: uuid.UUID | None
    focus_label: str | None
    started_at: datetime
    ended_at: datetime | None
    duration_seconds: int
    created_at: datetime
    updated_at: datetime


# --- DailyActivity ---
class DailyActivityUpsert(BaseModel):
    activity_date: date
    study_seconds: int = Field(default=0, ge=0)
    videos_completed: int = Field(default=0, ge=0)
    chapters_completed: int = Field(default=0, ge=0)
    notes_created: int = Field(default=0, ge=0)
    attempts_completed: int = Field(default=0, ge=0)


class DailyActivityRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    activity_date: date
    study_seconds: int
    videos_completed: int
    chapters_completed: int
    notes_created: int
    attempts_completed: int
    created_at: datetime
    updated_at: datetime


# --- Bookmark ---
class BookmarkCreate(BaseModel):
    video_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    timestamp_seconds: int = Field(..., ge=0)
    label: str = Field(..., min_length=1, max_length=160)
    note: str | None = None


class BookmarkRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    video_id: uuid.UUID
    chapter_id: uuid.UUID | None
    timestamp_seconds: int
    label: str
    note: str | None
    created_at: datetime
    updated_at: datetime


# --- UserSettings ---
class UserSettingsUpdate(BaseModel):
    playback_speed: float | None = Field(default=None, ge=0.5, le=3.0)
    autoplay_next: bool | None = None
    preferred_language: str | None = Field(default=None, max_length=16)
    daily_goal_minutes: int | None = Field(default=None, ge=5)
    email_digest_enabled: bool | None = None
    theme_preference: str | None = Field(default=None, max_length=24)


class UserSettingsRead(_ORMBase):
    id: uuid.UUID
    user_id: uuid.UUID
    playback_speed: float
    autoplay_next: bool
    preferred_language: str
    daily_goal_minutes: int
    email_digest_enabled: bool
    theme_preference: str
    created_at: datetime
    updated_at: datetime
