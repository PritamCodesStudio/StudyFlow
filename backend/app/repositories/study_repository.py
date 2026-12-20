"""Database repositories for StudyFlow domain models with user-level isolation."""

import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.study import (
    AssessmentAttempt,
    Bookmark,
    DailyActivity,
    GeneratedNote,
    MCQOption,
    MCQQuestion,
    StudySession,
    Transcript,
    UserSettings,
    Video,
    VideoChapter,
    WatchProgress,
)
from app.schemas.pagination import PaginationParams


# --- Video ---
def create_video(db: Session, *, user_id: uuid.UUID, **data: object) -> Video:
    video = Video(user_id=user_id, **data)
    db.add(video)
    db.commit()
    db.refresh(video)
    return video


def get_video_for_user(
    db: Session, *, video_id: uuid.UUID, user_id: uuid.UUID
) -> Video | None:
    stmt = select(Video).where(Video.id == video_id, Video.user_id == user_id)
    return db.execute(stmt).scalar_one_or_none()


def list_videos_for_user(
    db: Session, *, user_id: uuid.UUID, params: PaginationParams
) -> tuple[list[Video], int]:
    total = db.execute(
        select(func.count(Video.id)).where(Video.user_id == user_id)
    ).scalar_one()
    items = (
        db.execute(
            select(Video)
            .where(Video.user_id == user_id)
            .order_by(Video.created_at.desc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def delete_video(db: Session, video: Video) -> None:
    db.delete(video)
    db.commit()


# --- VideoChapter ---
def create_chapter(db: Session, *, video_id: uuid.UUID, **data: object) -> VideoChapter:
    chapter = VideoChapter(video_id=video_id, **data)
    db.add(chapter)
    db.commit()
    db.refresh(chapter)
    return chapter


def get_chapter_for_user(
    db: Session, *, chapter_id: uuid.UUID, user_id: uuid.UUID
) -> VideoChapter | None:
    stmt = (
        select(VideoChapter)
        .join(Video, Video.id == VideoChapter.video_id)
        .where(VideoChapter.id == chapter_id, Video.user_id == user_id)
    )
    return db.execute(stmt).scalar_one_or_none()


def list_chapters_for_video(
    db: Session, *, video_id: uuid.UUID, user_id: uuid.UUID, params: PaginationParams
) -> tuple[list[VideoChapter], int]:
    base = (
        select(VideoChapter)
        .join(Video, Video.id == VideoChapter.video_id)
        .where(VideoChapter.video_id == video_id, Video.user_id == user_id)
    )
    total = db.execute(
        select(func.count()).select_from(base.subquery())
    ).scalar_one()
    items = (
        db.execute(
            base.order_by(VideoChapter.chapter_index.asc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


# --- Transcript ---
def create_transcript(db: Session, *, video_id: uuid.UUID, **data: object) -> Transcript:
    segment = Transcript(video_id=video_id, **data)
    db.add(segment)
    db.commit()
    db.refresh(segment)
    return segment


def list_transcripts_for_video(
    db: Session,
    *,
    video_id: uuid.UUID,
    user_id: uuid.UUID,
    params: PaginationParams,
    language: str = "en",
) -> tuple[list[Transcript], int]:
    base = (
        select(Transcript)
        .join(Video, Video.id == Transcript.video_id)
        .where(
            Transcript.video_id == video_id,
            Transcript.language == language,
            Video.user_id == user_id,
        )
    )
    total = db.execute(
        select(func.count()).select_from(base.subquery())
    ).scalar_one()
    items = (
        db.execute(
            base.order_by(Transcript.segment_index.asc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


# --- GeneratedNote ---
def create_note(
    db: Session, *, user_id: uuid.UUID, chapter_id: uuid.UUID, **data: object
) -> GeneratedNote:
    note = GeneratedNote(user_id=user_id, chapter_id=chapter_id, **data)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


def list_notes_for_user(
    db: Session,
    *,
    user_id: uuid.UUID,
    params: PaginationParams,
    chapter_id: uuid.UUID | None = None,
) -> tuple[list[GeneratedNote], int]:
    stmt = select(GeneratedNote).where(GeneratedNote.user_id == user_id)
    if chapter_id is not None:
        stmt = stmt.where(GeneratedNote.chapter_id == chapter_id)

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar_one()
    items = (
        db.execute(
            stmt.order_by(GeneratedNote.created_at.desc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def get_note_for_user(
    db: Session, *, note_id: uuid.UUID, user_id: uuid.UUID
) -> GeneratedNote | None:
    stmt = select(GeneratedNote).where(
        GeneratedNote.id == note_id, GeneratedNote.user_id == user_id
    )
    return db.execute(stmt).scalar_one_or_none()


# --- MCQQuestion & MCQOption ---
def create_question_with_options(
    db: Session,
    *,
    chapter_id: uuid.UUID,
    question_text: str,
    explanation: str | None,
    difficulty: str,
    order_index: int,
    options: list[dict[str, object]],
) -> MCQQuestion:
    question = MCQQuestion(
        chapter_id=chapter_id,
        question_text=question_text,
        explanation=explanation,
        difficulty=difficulty,
        order_index=order_index,
    )
    for opt in options:
        question.options.append(MCQOption(**opt))
    db.add(question)
    db.commit()
    db.refresh(question)
    return question


def list_questions_for_chapter(
    db: Session,
    *,
    chapter_id: uuid.UUID,
    user_id: uuid.UUID,
    params: PaginationParams,
) -> tuple[list[MCQQuestion], int]:
    base = (
        select(MCQQuestion)
        .join(VideoChapter, VideoChapter.id == MCQQuestion.chapter_id)
        .join(Video, Video.id == VideoChapter.video_id)
        .where(MCQQuestion.chapter_id == chapter_id, Video.user_id == user_id)
    )
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    items = (
        db.execute(
            base.order_by(MCQQuestion.order_index.asc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


# --- AssessmentAttempt ---
def create_assessment_attempt(
    db: Session, *, user_id: uuid.UUID, chapter_id: uuid.UUID, **data: object
) -> AssessmentAttempt:
    attempt = AssessmentAttempt(user_id=user_id, chapter_id=chapter_id, **data)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


def list_attempts_for_user(
    db: Session, *, user_id: uuid.UUID, params: PaginationParams
) -> tuple[list[AssessmentAttempt], int]:
    base = select(AssessmentAttempt).where(AssessmentAttempt.user_id == user_id)
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    items = (
        db.execute(
            base.order_by(AssessmentAttempt.completed_at.desc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


# --- WatchProgress ---
def upsert_watch_progress(
    db: Session, *, user_id: uuid.UUID, video_id: uuid.UUID, **data: object
) -> WatchProgress:
    existing = db.execute(
        select(WatchProgress).where(
            WatchProgress.user_id == user_id, WatchProgress.video_id == video_id
        )
    ).scalar_one_or_none()

    if existing:
        for key, value in data.items():
            setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing

    progress = WatchProgress(user_id=user_id, video_id=video_id, **data)
    db.add(progress)
    db.commit()
    db.refresh(progress)
    return progress


# --- StudySession ---
def create_study_session(
    db: Session, *, user_id: uuid.UUID, **data: object
) -> StudySession:
    session = StudySession(user_id=user_id, **data)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def list_study_sessions_for_user(
    db: Session, *, user_id: uuid.UUID, params: PaginationParams
) -> tuple[list[StudySession], int]:
    base = select(StudySession).where(StudySession.user_id == user_id)
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    items = (
        db.execute(
            base.order_by(StudySession.started_at.desc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


# --- DailyActivity ---
def upsert_daily_activity(
    db: Session, *, user_id: uuid.UUID, activity_date: date, **data: object
) -> DailyActivity:
    existing = db.execute(
        select(DailyActivity).where(
            DailyActivity.user_id == user_id,
            DailyActivity.activity_date == activity_date,
        )
    ).scalar_one_or_none()

    if existing:
        for key, value in data.items():
            setattr(existing, key, value)
        db.commit()
        db.refresh(existing)
        return existing

    row = DailyActivity(user_id=user_id, activity_date=activity_date, **data)
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# --- Bookmark ---
def create_bookmark(
    db: Session, *, user_id: uuid.UUID, video_id: uuid.UUID, **data: object
) -> Bookmark:
    bookmark = Bookmark(user_id=user_id, video_id=video_id, **data)
    db.add(bookmark)
    db.commit()
    db.refresh(bookmark)
    return bookmark


def list_bookmarks_for_user(
    db: Session,
    *,
    user_id: uuid.UUID,
    params: PaginationParams,
    video_id: uuid.UUID | None = None,
) -> tuple[list[Bookmark], int]:
    base = select(Bookmark).where(Bookmark.user_id == user_id)
    if video_id is not None:
        base = base.where(Bookmark.video_id == video_id)
    total = db.execute(select(func.count()).select_from(base.subquery())).scalar_one()
    items = (
        db.execute(
            base.order_by(Bookmark.timestamp_seconds.asc())
            .offset(params.offset)
            .limit(params.page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


# --- UserSettings ---
def get_or_create_settings(db: Session, *, user_id: uuid.UUID) -> UserSettings:
    existing = db.execute(
        select(UserSettings).where(UserSettings.user_id == user_id)
    ).scalar_one_or_none()
    if existing:
        return existing

    settings_row = UserSettings(user_id=user_id)
    db.add(settings_row)
    db.commit()
    db.refresh(settings_row)
    return settings_row
