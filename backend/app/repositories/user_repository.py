"""Data access repository for users, sessions, and authentication tokens."""

import uuid
from datetime import datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.user import AuthToken, User, UserSession


def get_user_by_email(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email.strip().lower())
    return db.execute(stmt).scalar_one_or_none()


def get_user_by_id(db: Session, user_id: uuid.UUID) -> User | None:
    stmt = select(User).where(User.id == user_id)
    return db.execute(stmt).scalar_one_or_none()


def create_user(
    db: Session, *, full_name: str, email: str, password_hash: str
) -> User:
    user = User(
        full_name=full_name.strip(),
        email=email.strip().lower(),
        password_hash=password_hash,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def create_session(
    db: Session,
    *,
    user_id: uuid.UUID,
    token_hash: str,
    csrf_token_hash: str,
    expires_at: datetime,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> UserSession:
    session = UserSession(
        user_id=user_id,
        token_hash=token_hash,
        csrf_token_hash=csrf_token_hash,
        expires_at=expires_at,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session_by_token_hash(db: Session, token_hash: str) -> UserSession | None:
    stmt = select(UserSession).where(UserSession.token_hash == token_hash)
    return db.execute(stmt).scalar_one_or_none()


def delete_session(db: Session, session: UserSession) -> None:
    db.delete(session)
    db.commit()


def delete_user_sessions(
    db: Session, user_id: uuid.UUID, *, exclude_session_id: uuid.UUID | None = None
) -> None:
    stmt = delete(UserSession).where(UserSession.user_id == user_id)
    if exclude_session_id is not None:
        stmt = stmt.where(UserSession.id != exclude_session_id)
    db.execute(stmt)
    db.commit()


def create_auth_token(
    db: Session,
    *,
    user_id: uuid.UUID,
    token_hash: str,
    purpose: str,
    expires_at: datetime,
) -> AuthToken:
    # Invalidate older unused tokens of the same purpose for this user.
    db.execute(
        delete(AuthToken).where(
            AuthToken.user_id == user_id,
            AuthToken.purpose == purpose,
            AuthToken.used_at.is_(None),
        )
    )
    auth_token = AuthToken(
        user_id=user_id,
        token_hash=token_hash,
        purpose=purpose,
        expires_at=expires_at,
    )
    db.add(auth_token)
    db.commit()
    db.refresh(auth_token)
    return auth_token


def get_auth_token_by_hash(
    db: Session, token_hash: str, purpose: str
) -> AuthToken | None:
    stmt = select(AuthToken).where(
        AuthToken.token_hash == token_hash,
        AuthToken.purpose == purpose,
    )
    return db.execute(stmt).scalar_one_or_none()
