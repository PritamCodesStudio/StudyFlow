"""Authentication and user profile API routes."""

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import AuthContext, get_current_user, verify_session_csrf
from app.core.config import settings
from app.core.rate_limit import get_client_ip, rate_limiter
from app.core.security import generate_opaque_token, hash_password, verify_password
from app.database.session import get_db
from app.models.user import User
from app.repositories import user_repository
from app.schemas.auth import (
    AuthMessageResponse,
    AuthSessionResponse,
    ChangePasswordRequest,
    CsrfResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UpdateProfileRequest,
    UserPublic,
    VerifyEmailRequest,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/csrf", response_model=CsrfResponse, summary="Issue CSRF token")
async def get_csrf_token(request: Request, response: Response) -> CsrfResponse:
    """Return existing or newly generated CSRF token cookie for safe state changes."""
    existing = request.cookies.get(settings.CSRF_COOKIE_NAME)
    token = existing or generate_opaque_token(32)
    if not existing:
        response.set_cookie(
            key=settings.CSRF_COOKIE_NAME,
            value=token,
            max_age=settings.SESSION_EXPIRE_HOURS * 3600,
            httponly=False,
            secure=settings.COOKIE_SECURE,
            samesite=settings.COOKIE_SAMESITE,
            path="/",
        )
    return CsrfResponse(csrf_token=token)


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account",
)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    rate_limiter.check(
        f"register:{get_client_ip(request)}",
        settings.RATE_LIMIT_REGISTER_MAX,
        settings.RATE_LIMIT_WINDOW_SECONDS,
    )
    user, verification_token = auth_service.register_user(
        db,
        full_name=payload.full_name,
        email=str(payload.email),
        password=payload.password,
    )
    auth_service.issue_session(
        db,
        response,
        user=user,
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("User-Agent"),
    )
    return AuthSessionResponse(
        message="Account created. Please verify your email address.",
        user=UserPublic.model_validate(user),
        dev_verification_token=(
            verification_token if settings.AUTH_DEV_EXPOSE_TOKENS else None
        ),
    )


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    summary="Log in with email and password",
)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    client_ip = get_client_ip(request)
    rate_limiter.check(
        f"login:{client_ip}:{payload.email}",
        settings.RATE_LIMIT_LOGIN_MAX,
        settings.RATE_LIMIT_WINDOW_SECONDS,
    )
    user = auth_service.authenticate_user(
        db, email=str(payload.email), password=payload.password
    )
    auth_service.issue_session(
        db,
        response,
        user=user,
        ip_address=client_ip,
        user_agent=request.headers.get("User-Agent"),
    )
    return AuthSessionResponse(
        message="Signed in successfully.",
        user=UserPublic.model_validate(user),
    )


@router.post(
    "/logout",
    response_model=AuthMessageResponse,
    summary="Log out and revoke active session",
)
async def logout(
    response: Response,
    auth: AuthContext = Depends(verify_session_csrf),
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    user_repository.delete_session(db, auth.session)
    auth_service.clear_auth_cookies(response)
    return AuthMessageResponse(message="Signed out successfully.")


@router.get(
    "/me",
    response_model=UserPublic,
    summary="Get authenticated user profile (protected)",
)
async def get_me(user: User = Depends(get_current_user)) -> UserPublic:
    return UserPublic.model_validate(user)


@router.patch(
    "/me",
    response_model=UserPublic,
    summary="Update authenticated user profile (protected, CSRF)",
)
async def update_me(
    payload: UpdateProfileRequest,
    auth: AuthContext = Depends(verify_session_csrf),
    db: Session = Depends(get_db),
) -> UserPublic:
    auth.user.full_name = payload.full_name
    db.commit()
    db.refresh(auth.user)
    return UserPublic.model_validate(auth.user)


@router.post(
    "/change-password",
    response_model=AuthMessageResponse,
    summary="Change password while signed in (protected, CSRF)",
)
async def change_password(
    payload: ChangePasswordRequest,
    auth: AuthContext = Depends(verify_session_csrf),
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    if not verify_password(payload.current_password, auth.user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )

    auth.user.password_hash = hash_password(payload.new_password)
    db.commit()
    user_repository.delete_user_sessions(
        db, auth.user.id, exclude_session_id=auth.session.id
    )
    return AuthMessageResponse(
        message="Password updated. Other active sessions were signed out."
    )


@router.post(
    "/verify-email",
    response_model=AuthMessageResponse,
    summary="Verify user email with single-use token",
)
async def verify_email(
    payload: VerifyEmailRequest,
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    auth_service.consume_verification_token(db, payload.token)
    return AuthMessageResponse(message="Email verified successfully.")


@router.post(
    "/resend-verification",
    response_model=AuthMessageResponse,
    summary="Resend email verification token (protected, CSRF)",
)
async def resend_verification(
    auth: AuthContext = Depends(verify_session_csrf),
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    if auth.user.is_verified:
        return AuthMessageResponse(message="Your email is already verified.")

    token = auth_service.issue_email_verification_token(db, auth.user)
    return AuthMessageResponse(
        message="A new verification link has been generated.",
        dev_token=token if settings.AUTH_DEV_EXPOSE_TOKENS else None,
    )


@router.post(
    "/forgot-password",
    response_model=AuthMessageResponse,
    summary="Request a password reset link",
)
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    rate_limiter.check(
        f"forgot:{get_client_ip(request)}",
        settings.RATE_LIMIT_FORGOT_MAX,
        settings.RATE_LIMIT_WINDOW_SECONDS,
    )
    user = user_repository.get_user_by_email(db, str(payload.email))
    dev_token = None
    if user and user.is_active:
        token = auth_service.issue_password_reset_token(db, user)
        if settings.AUTH_DEV_EXPOSE_TOKENS:
            dev_token = token

    # Generic response prevents email enumeration.
    return AuthMessageResponse(
        message="If an account matches that email, a password reset link has been sent.",
        dev_token=dev_token,
    )


@router.post(
    "/reset-password",
    response_model=AuthMessageResponse,
    summary="Reset password with single-use token",
)
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> AuthMessageResponse:
    rate_limiter.check(
        f"reset:{get_client_ip(request)}",
        settings.RATE_LIMIT_RESET_MAX,
        settings.RATE_LIMIT_WINDOW_SECONDS,
    )
    auth_service.consume_password_reset_token(
        db, raw_token=payload.token, new_password=payload.password
    )
    return AuthMessageResponse(
        message="Password reset successful. You can now sign in with your new password."
    )
