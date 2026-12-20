"""Tests for StudyFlow database schema, CRUD, pagination, isolation, and Alembic."""

import uuid
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi import HTTPException
from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import hash_password
from app.database.base import Base
from app.models import (
    AssessmentAttempt,
    Bookmark,
    DailyActivity,
    GeneratedNote,
    MCQOption,
    MCQQuestion,
    StudySession,
    Transcript,
    User,
    UserSettings,
    Video,
    VideoChapter,
    WatchProgress,
)
from app.schemas.pagination import PaginationParams
from app.schemas.study import (
    AssessmentAttemptCreate,
    BookmarkCreate,
    DailyActivityUpsert,
    GeneratedNoteCreate,
    GeneratedNoteUpdate,
    MCQOptionCreate,
    MCQQuestionCreate,
    StudySessionCreate,
    TranscriptCreate,
    UserSettingsUpdate,
    VideoChapterCreate,
    VideoCreate,
    VideoUpdate,
    WatchProgressUpsert,
)
from app.services import study_service


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _create_user(db, email: str, name: str) -> User:
    user = User(
        full_name=name,
        email=email,
        password_hash=hash_password("StrongPassword1"),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_full_13_model_crud_and_cascade(db_session):
    alice = _create_user(db_session, "alice@studyflow.edu", "Alice")
    assert isinstance(alice.id, uuid.UUID)

    # Video CRUD
    video = study_service.create_video(
        db_session,
        user_id=alice.id,
        payload=VideoCreate(
            title="Graph Algorithms",
            source_url="https://example.edu/graphs-1",
            duration_seconds=1800,
        ),
    )
    assert isinstance(video.id, uuid.UUID)

    updated_video = study_service.update_video(
        db_session,
        video_id=video.id,
        user_id=alice.id,
        payload=VideoUpdate(status="ready"),
    )
    assert updated_video.status == "ready"

    # Chapter & Transcript
    chapter = study_service.add_chapter(
        db_session,
        video_id=video.id,
        user_id=alice.id,
        payload=VideoChapterCreate(
            chapter_index=1,
            title="Dijkstra Basics",
            summary="Shortest path algorithm.",
            start_seconds=0,
            end_seconds=600,
        ),
    )
    study_service.add_transcript_segment(
        db_session,
        video_id=video.id,
        user_id=alice.id,
        payload=TranscriptCreate(
            language="en",
            segment_index=0,
            start_seconds=0.0,
            end_seconds=5.5,
            text="Welcome to graph algorithms.",
        ),
    )
    transcripts = study_service.list_transcripts(
        db_session,
        video_id=video.id,
        user_id=alice.id,
        params=PaginationParams(page=1, page_size=10),
    )
    assert transcripts.total == 1

    # GeneratedNote CRUD
    note = study_service.create_note(
        db_session,
        user_id=alice.id,
        payload=GeneratedNoteCreate(
            chapter_id=chapter.id,
            title="Key invariant",
            content="Popped vertices have final distances.",
            note_type="key_point",
            timestamp_seconds=120,
        ),
    )
    note = study_service.update_note(
        db_session,
        note_id=note.id,
        user_id=alice.id,
        payload=GeneratedNoteUpdate(title="Updated invariant"),
    )
    assert note.title == "Updated invariant"

    # MCQQuestion + MCQOption
    question = study_service.create_question(
        db_session,
        user_id=alice.id,
        payload=MCQQuestionCreate(
            chapter_id=chapter.id,
            question_text="What structure speeds up Dijkstra?",
            difficulty="easy",
            order_index=1,
            options=[
                MCQOptionCreate(option_key="A", option_text="Min-heap", is_correct=True),
                MCQOptionCreate(option_key="B", option_text="Stack", is_correct=False),
            ],
        ),
    )
    assert len(question.options) == 2

    # AssessmentAttempt
    attempt = study_service.record_assessment_attempt(
        db_session,
        user_id=alice.id,
        payload=AssessmentAttemptCreate(
            chapter_id=chapter.id,
            total_questions=4,
            correct_answers=3,
            answers_json={"q1": "A"},
        ),
    )
    assert attempt.score_percent == 75.0

    # WatchProgress (upsert)
    progress = study_service.upsert_watch_progress(
        db_session,
        user_id=alice.id,
        payload=WatchProgressUpsert(
            video_id=video.id,
            last_chapter_id=chapter.id,
            last_position_seconds=300,
            watched_seconds=300,
            progress_percent=16.7,
        ),
    )
    assert progress.last_position_seconds == 300
    progress2 = study_service.upsert_watch_progress(
        db_session,
        user_id=alice.id,
        payload=WatchProgressUpsert(
            video_id=video.id,
            last_chapter_id=chapter.id,
            last_position_seconds=1800,
            watched_seconds=1800,
            progress_percent=100.0,
            is_completed=True,
        ),
    )
    assert progress2.id == progress.id
    assert progress2.is_completed is True

    # StudySession
    study_sess = study_service.create_study_session(
        db_session,
        user_id=alice.id,
        payload=StudySessionCreate(
            video_id=video.id,
            focus_label="Evening review",
            duration_seconds=1200,
        ),
    )
    assert study_sess.duration_seconds == 1200

    # DailyActivity (upsert)
    activity = study_service.upsert_daily_activity(
        db_session,
        user_id=alice.id,
        payload=DailyActivityUpsert(
            activity_date=date(2026, 12, 20),
            study_seconds=1200,
            videos_completed=1,
            notes_created=1,
        ),
    )
    assert activity.videos_completed == 1

    # Bookmark
    bookmark = study_service.create_bookmark(
        db_session,
        user_id=alice.id,
        payload=BookmarkCreate(
            video_id=video.id,
            chapter_id=chapter.id,
            timestamp_seconds=120,
            label="Important proof",
        ),
    )
    assert bookmark.timestamp_seconds == 120

    # UserSettings (1:1)
    user_settings = study_service.update_user_settings(
        db_session,
        user_id=alice.id,
        payload=UserSettingsUpdate(playback_speed=1.5, daily_goal_minutes=45),
    )
    assert user_settings.playback_speed == 1.5
    assert user_settings.daily_goal_minutes == 45

    # Cascade delete video removes child rows cleanly.
    study_service.delete_video(db_session, video_id=video.id, user_id=alice.id)
    assert db_session.execute(select(VideoChapter)).all() == []
    assert db_session.execute(select(Transcript)).all() == []
    assert db_session.execute(select(GeneratedNote)).all() == []
    assert db_session.execute(select(MCQQuestion)).all() == []
    assert db_session.execute(select(MCQOption)).all() == []
    assert db_session.execute(select(AssessmentAttempt)).all() == []
    assert db_session.execute(select(WatchProgress)).all() == []
    assert db_session.execute(select(Bookmark)).all() == []


def test_pagination_and_user_isolation(db_session):
    alice = _create_user(db_session, "alice@iso.edu", "Alice")
    bob = _create_user(db_session, "bob@iso.edu", "Bob")

    created_ids = []
    for i in range(5):
        v = study_service.create_video(
            db_session,
            user_id=alice.id,
            payload=VideoCreate(
                title=f"Lecture {i}",
                source_url=f"https://example.edu/lecture-{i}",
            ),
        )
        created_ids.append(v.id)

    # Pagination returns exact page counts.
    page1 = study_service.list_videos(
        db_session, user_id=alice.id, params=PaginationParams(page=1, page_size=2)
    )
    assert page1.total == 5
    assert page1.total_pages == 3
    assert len(page1.items) == 2

    page3 = study_service.list_videos(
        db_session, user_id=alice.id, params=PaginationParams(page=3, page_size=2)
    )
    assert len(page3.items) == 1

    # Bob sees zero of Alice's videos and cannot access/modify/delete them.
    bob_list = study_service.list_videos(
        db_session, user_id=bob.id, params=PaginationParams(page=1, page_size=10)
    )
    assert bob_list.total == 0

    with pytest.raises(HTTPException) as exc:
        study_service.get_video(db_session, video_id=created_ids[0], user_id=bob.id)
    assert exc.value.status_code == 404

    with pytest.raises(HTTPException) as exc:
        study_service.delete_video(db_session, video_id=created_ids[0], user_id=bob.id)
    assert exc.value.status_code == 404


def test_alembic_upgrade_and_downgrade_migrations(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "alembic_check.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))

    from app.core.config import settings

    monkeypatch.setattr(settings, "DATABASE_URL_OVERRIDE", db_url)

    command.upgrade(alembic_cfg, "head")

    engine = create_engine(db_url)
    tables = set(inspect(engine).get_table_names())
    engine.dispose()

    expected_tables = {
        "users",
        "user_sessions",
        "auth_tokens",
        "videos",
        "video_chapters",
        "transcripts",
        "generated_notes",
        "mcq_questions",
        "mcq_options",
        "assessment_attempts",
        "watch_progress",
        "study_sessions",
        "daily_activity",
        "bookmarks",
        "user_settings",
    }
    assert expected_tables.issubset(tables)

    command.downgrade(alembic_cfg, "base")
    command.upgrade(alembic_cfg, "head")
