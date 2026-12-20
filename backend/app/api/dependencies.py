"""FastAPI authentication and CSRF protection dependencies."""

from dataclasses import dataclass

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import constant_time_compare, ensure_utc, hash_token, utc_now
from app.database.session import get_db
from app.models.user import User, UserSession
from app.repositories import user_repository


@dataclass
class AuthContext:
    user: User
    session: UserSession


def get_current_auth(
    request: Request, db: Session = Depends(get_db)
) -> AuthContext:
    """Resolve the active authenticated session from the HTTP-only cookie."""
    raw_token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    session = user_repository.get_session_by_token_hash(db, hash_token(raw_token))
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session.",
        )

    if ensure_utc(session.expires_at) <= utc_now():
        user_repository.delete_session(db, session)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please log in again.",
        )

    user = user_repository.get_user_by_id(db, session.user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive or unavailable.",
        )

    return AuthContext(user=user, session=session)


def get_current_user(auth: AuthContext = Depends(get_current_auth)) -> User:
    """Convenience dependency returning only the authenticated User model."""
    return auth.user


def verify_session_csrf(
    request: Request, auth: AuthContext = Depends(get_current_auth)
) -> AuthContext:
    """Validate double-submit CSRF cookie + header against the server session."""
    cookie_csrf = request.cookies.get(settings.CSRF_COOKIE_NAME)
    header_csrf = request.headers.get(settings.CSRF_HEADER_NAME)

    if not constant_time_compare(cookie_csrf, header_csrf):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed. Refresh the page and try again.",
        )

    if not constant_time_compare(hash_token(header_csrf or ""), auth.session.csrf_token_hash):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token does not match the active session.",
        )

    return auth
