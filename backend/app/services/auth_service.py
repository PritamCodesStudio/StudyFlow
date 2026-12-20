"""Business logic for authentication, sessions, verification, and password reset."""

from datetime import timedelta

from fastapi import HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.core.security import (
    ensure_utc,
    generate_opaque_token,
    hash_password,
    hash_token,
    needs_rehash,
    utc_now,
    verify_password,
)
from app.models.user import User, UserSession
from app.repositories import user_repository

logger = get_logger("auth")

PURPOSE_EMAIL_VERIFICATION = "email_verification"
PURPOSE_PASSWORD_RESET = "password_reset"


def set_auth_cookies(
    response: Response, *, raw_session_token: str, raw_csrf_token: str
) -> None:
    """Attach HTTP-only session cookie and readable double-submit CSRF cookie."""
    max_age = settings.SESSION_EXPIRE_HOURS * 3600

    response.set_cookie(
        key=settings.SESSION_COOKIE_NAME,
        value=raw_session_token,
        max_age=max_age,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=raw_csrf_token,
        max_age=max_age,
        httponly=False,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path="/",
    )


def clear_auth_cookies(response: Response) -> None:
    """Clear session and CSRF cookies on logout."""
    response.delete_cookie(key=settings.SESSION_COOKIE_NAME, path="/")
    response.delete_cookie(key=settings.CSRF_COOKIE_NAME, path="/")


def issue_session(
    db: Session,
    response: Response,
    *,
    user: User,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> UserSession:
    """Create a persistent DB-backed session and set secure cookies."""
    raw_session = generate_opaque_token(32)
    raw_csrf = generate_opaque_token(32)
    expires_at = utc_now() + timedelta(hours=settings.SESSION_EXPIRE_HOURS)

    session = user_repository.create_session(
        db,
        user_id=user.id,
        token_hash=hash_token(raw_session),
        csrf_token_hash=hash_token(raw_csrf),
        expires_at=expires_at,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    set_auth_cookies(response, raw_session_token=raw_session, raw_csrf_token=raw_csrf)
    return session


def issue_email_verification_token(db: Session, user: User) -> str:
    """Create a single-use email verification token and log link in non-prod."""
    raw_token = generate_opaque_token(32)
    expires_at = utc_now() + timedelta(hours=settings.EMAIL_VERIFICATION_EXPIRE_HOURS)
    user_repository.create_auth_token(
        db,
        user_id=user.id,
        token_hash=hash_token(raw_token),
        purpose=PURPOSE_EMAIL_VERIFICATION,
        expires_at=expires_at,
    )
    if not settings.is_production:
        verify_url = f"{settings.FRONTEND_BASE_URL}/pages/profile.html?verify={raw_token}"
        logger.info("Email verification link for %s: %s", user.email, verify_url)
    return raw_token


def issue_password_reset_token(db: Session, user: User) -> str:
    """Create a single-use password reset token and log link in non-prod."""
    raw_token = generate_opaque_token(32)
    expires_at = utc_now() + timedelta(minutes=settings.PASSWORD_RESET_EXPIRE_MINUTES)
    user_repository.create_auth_token(
        db,
        user_id=user.id,
        token_hash=hash_token(raw_token),
        purpose=PURPOSE_PASSWORD_RESET,
        expires_at=expires_at,
    )
    if not settings.is_production:
        reset_url = f"{settings.FRONTEND_BASE_URL}/pages/reset-password.html?token={raw_token}"
        logger.info("Password reset link for %s: %s", user.email, reset_url)
    return raw_token


def register_user(
    db: Session, *, full_name: str, email: str, password: str
) -> tuple[User, str]:
    """Validate uniqueness, hash password with Argon2, and create user."""
    existing = user_repository.get_user_by_email(db, email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = user_repository.create_user(
        db,
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
    )
    verification_token = issue_email_verification_token(db, user)
    logger.info("New user registered: id=%s", user.id)
    return user, verification_token


def authenticate_user(db: Session, *, email: str, password: str) -> User:
    """Authenticate a user by email and Argon2 password verification."""
    user = user_repository.get_user_by_email(db, email)
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
        db.commit()
        db.refresh(user)

    return user


def consume_verification_token(db: Session, raw_token: str) -> User:
    """Mark an email verification token as used and verify the user."""
    token_row = user_repository.get_auth_token_by_hash(
        db, hash_token(raw_token), PURPOSE_EMAIL_VERIFICATION
    )
    if not token_row or token_row.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification token.",
        )
    if ensure_utc(token_row.expires_at) < utc_now():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification token has expired. Request a new one.",
        )

    user = user_repository.get_user_by_id(db, token_row.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated account was not found.",
        )

    token_row.used_at = utc_now()
    user.is_verified = True
    db.commit()
    db.refresh(user)
    return user


def consume_password_reset_token(
    db: Session, *, raw_token: str, new_password: str
) -> User:
    """Consume a reset token, update password hash, and revoke active sessions."""
    token_row = user_repository.get_auth_token_by_hash(
        db, hash_token(raw_token), PURPOSE_PASSWORD_RESET
    )
    if not token_row or token_row.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset link.",
        )
    if ensure_utc(token_row.expires_at) < utc_now():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset link has expired. Request a new one.",
        )

    user = user_repository.get_user_by_id(db, token_row.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated account was not found.",
        )

    token_row.used_at = utc_now()
    user.password_hash = hash_password(new_password)
    db.commit()
    # Revoke all existing sessions after a password reset.
    user_repository.delete_user_sessions(db, user.id)
    db.refresh(user)
    return user
