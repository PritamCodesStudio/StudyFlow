"""Service layer enforcing ownership, user-level data isolation, and pagination."""

import uuid

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.study import (
    AssessmentAttempt,
    Bookmark,
    DailyActivity,
    GeneratedNote,
    MCQQuestion,
    StudySession,
    Transcript,
    UserSettings,
    Video,
    VideoChapter,
    WatchProgress,
)
from app.repositories import study_repository
from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.schemas.study import (
    AssessmentAttemptCreate,
    BookmarkCreate,
    DailyActivityUpsert,
    GeneratedNoteCreate,
    GeneratedNoteUpdate,
    MCQQuestionCreate,
    StudySessionCreate,
    TranscriptCreate,
    UserSettingsUpdate,
    VideoChapterCreate,
    VideoCreate,
    VideoUpdate,
    WatchProgressUpsert,
)


def _require_video(db: Session, *, video_id: uuid.UUID, user_id: uuid.UUID) -> Video:
    video = study_repository.get_video_for_user(db, video_id=video_id, user_id=user_id)
    if not video:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Video not found."
        )
    return video


def _require_chapter(
    db: Session, *, chapter_id: uuid.UUID, user_id: uuid.UUID
) -> VideoChapter:
    chapter = study_repository.get_chapter_for_user(
        db, chapter_id=chapter_id, user_id=user_id
    )
    if not chapter:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Chapter not found."
        )
    return chapter


# --- Videos ---
def create_video(db: Session, *, user_id: uuid.UUID, payload: VideoCreate) -> Video:
    try:
        return study_repository.create_video(
            db, user_id=user_id, **payload.model_dump()
        )
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already added a video with this URL.",
        ) from exc


def get_video(db: Session, *, video_id: uuid.UUID, user_id: uuid.UUID) -> Video:
    return _require_video(db, video_id=video_id, user_id=user_id)


def list_videos(
    db: Session, *, user_id: uuid.UUID, params: PaginationParams
) -> PaginatedResponse[Video]:
    items, total = study_repository.list_videos_for_user(
        db, user_id=user_id, params=params
    )
    return PaginatedResponse.create(items, total=total, params=params)


def update_video(
    db: Session, *, video_id: uuid.UUID, user_id: uuid.UUID, payload: VideoUpdate
) -> Video:
    video = _require_video(db, video_id=video_id, user_id=user_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(video, key, value)
    db.commit()
    db.refresh(video)
    return video


def delete_video(db: Session, *, video_id: uuid.UUID, user_id: uuid.UUID) -> None:
    video = _require_video(db, video_id=video_id, user_id=user_id)
    study_repository.delete_video(db, video)


# --- Chapters & Transcripts ---
def add_chapter(
    db: Session,
    *,
    video_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: VideoChapterCreate,
) -> VideoChapter:
    _require_video(db, video_id=video_id, user_id=user_id)
    return study_repository.create_chapter(
        db, video_id=video_id, **payload.model_dump()
    )


def list_chapters(
    db: Session, *, video_id: uuid.UUID, user_id: uuid.UUID, params: PaginationParams
) -> PaginatedResponse[VideoChapter]:
    _require_video(db, video_id=video_id, user_id=user_id)
    items, total = study_repository.list_chapters_for_video(
        db, video_id=video_id, user_id=user_id, params=params
    )
    return PaginatedResponse.create(items, total=total, params=params)


def add_transcript_segment(
    db: Session,
    *,
    video_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: TranscriptCreate,
) -> Transcript:
    _require_video(db, video_id=video_id, user_id=user_id)
    return study_repository.create_transcript(
        db, video_id=video_id, **payload.model_dump()
    )


def list_transcripts(
    db: Session,
    *,
    video_id: uuid.UUID,
    user_id: uuid.UUID,
    params: PaginationParams,
    language: str = "en",
) -> PaginatedResponse[Transcript]:
    _require_video(db, video_id=video_id, user_id=user_id)
    items, total = study_repository.list_transcripts_for_video(
        db, video_id=video_id, user_id=user_id, params=params, language=language
    )
    return PaginatedResponse.create(items, total=total, params=params)


# --- Notes ---
def create_note(
    db: Session, *, user_id: uuid.UUID, payload: GeneratedNoteCreate
) -> GeneratedNote:
    _require_chapter(db, chapter_id=payload.chapter_id, user_id=user_id)
    return study_repository.create_note(
        db, user_id=user_id, **payload.model_dump()
    )


def update_note(
    db: Session,
    *,
    note_id: uuid.UUID,
    user_id: uuid.UUID,
    payload: GeneratedNoteUpdate,
) -> GeneratedNote:
    note = study_repository.get_note_for_user(db, note_id=note_id, user_id=user_id)
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Note not found."
        )
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(note, key, value)
    db.commit()
    db.refresh(note)
    return note


def list_notes(
    db: Session,
    *,
    user_id: uuid.UUID,
    params: PaginationParams,
    chapter_id: uuid.UUID | None = None,
) -> PaginatedResponse[GeneratedNote]:
    items, total = study_repository.list_notes_for_user(
        db, user_id=user_id, params=params, chapter_id=chapter_id
    )
    return PaginatedResponse.create(items, total=total, params=params)


# --- MCQ Questions & Attempts ---
def create_question(
    db: Session, *, user_id: uuid.UUID, payload: MCQQuestionCreate
) -> MCQQuestion:
    _require_chapter(db, chapter_id=payload.chapter_id, user_id=user_id)
    return study_repository.create_question_with_options(
        db,
        chapter_id=payload.chapter_id,
        question_text=payload.question_text,
        explanation=payload.explanation,
        difficulty=payload.difficulty,
        order_index=payload.order_index,
        options=[opt.model_dump() for opt in payload.options],
    )


def record_assessment_attempt(
    db: Session, *, user_id: uuid.UUID, payload: AssessmentAttemptCreate
) -> AssessmentAttempt:
    _require_chapter(db, chapter_id=payload.chapter_id, user_id=user_id)
    if payload.correct_answers > payload.total_questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="correct_answers cannot exceed total_questions.",
        )
    score_percent = round(
        (payload.correct_answers / payload.total_questions) * 100.0, 2
    )
    return study_repository.create_assessment_attempt(
        db,
        user_id=user_id,
        chapter_id=payload.chapter_id,
        total_questions=payload.total_questions,
        correct_answers=payload.correct_answers,
        score_percent=score_percent,
        answers_json=payload.answers_json,
    )


# --- WatchProgress, StudySession, DailyActivity, Bookmark, UserSettings ---
def upsert_watch_progress(
    db: Session, *, user_id: uuid.UUID, payload: WatchProgressUpsert
) -> WatchProgress:
    _require_video(db, video_id=payload.video_id, user_id=user_id)
    data = payload.model_dump()
    video_id = data.pop("video_id")
    return study_repository.upsert_watch_progress(
        db, user_id=user_id, video_id=video_id, **data
    )


def create_study_session(
    db: Session, *, user_id: uuid.UUID, payload: StudySessionCreate
) -> StudySession:
    if payload.video_id is not None:
        _require_video(db, video_id=payload.video_id, user_id=user_id)
    data = {k: v for k, v in payload.model_dump().items() if v is not None}
    return study_repository.create_study_session(db, user_id=user_id, **data)


def upsert_daily_activity(
    db: Session, *, user_id: uuid.UUID, payload: DailyActivityUpsert
) -> DailyActivity:
    data = payload.model_dump()
    activity_date = data.pop("activity_date")
    return study_repository.upsert_daily_activity(
        db, user_id=user_id, activity_date=activity_date, **data
    )


def create_bookmark(
    db: Session, *, user_id: uuid.UUID, payload: BookmarkCreate
) -> Bookmark:
    _require_video(db, video_id=payload.video_id, user_id=user_id)
    data = payload.model_dump()
    video_id = data.pop("video_id")
    try:
        return study_repository.create_bookmark(
            db, user_id=user_id, video_id=video_id, **data
        )
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A bookmark already exists at this timestamp.",
        ) from exc


def update_user_settings(
    db: Session, *, user_id: uuid.UUID, payload: UserSettingsUpdate
) -> UserSettings:
    settings_row = study_repository.get_or_create_settings(db, user_id=user_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(settings_row, key, value)
    db.commit()
    db.refresh(settings_row)
    return settings_row
