"""End-to-end tests for StudyFlow authentication, sessions, CSRF, and rate limiting."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.rate_limit import rate_limiter
from app.database.base import Base
from app.database.session import get_db
from app.models.user import User
from main import app

# Isolated in-memory SQLite DB strictly for automated tests.
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def reset_env(monkeypatch):
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    rate_limiter.reset()
    monkeypatch.setattr(settings, "AUTH_DEV_EXPOSE_TOKENS", True)
    yield
    app.dependency_overrides.clear()


def test_register_login_logout_csrf_and_session_persistence():
    with TestClient(app) as client:
        # 1. Protected route rejects unauthenticated user.
        assert client.get("/api/v1/auth/me").status_code == 401

        # 2. Validation rejects weak password and mismatch.
        bad_pw = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Ada Lovelace",
                "email": "ada@studyflow.edu",
                "password": "weak",
                "confirm_password": "weak",
            },
        )
        assert bad_pw.status_code == 422

        mismatch = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Ada Lovelace",
                "email": "ada@studyflow.edu",
                "password": "StrongPassword1",
                "confirm_password": "DifferentPassword1",
            },
        )
        assert mismatch.status_code == 422

        # 3. Successful registration creates session + HTTP-only cookie + CSRF cookie.
        reg = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Ada Lovelace",
                "email": "Ada@StudyFlow.edu",
                "password": "StrongPassword1",
                "confirm_password": "StrongPassword1",
            },
        )
        assert reg.status_code == 201
        reg_data = reg.json()
        assert reg_data["user"]["email"] == "ada@studyflow.edu"
        assert reg_data["user"]["is_verified"] is False
        verify_token = reg_data["dev_verification_token"]
        assert verify_token

        set_cookie_headers = reg.headers.get_list("set-cookie")
        assert any(
            h.startswith("sf_session=") and "httponly" in h.lower()
            for h in set_cookie_headers
        )
        assert "sf_csrf" in client.cookies
        csrf_token = client.cookies["sf_csrf"]

        # Confirm Argon2 hash stored (never plaintext).
        with TestingSessionLocal() as db:
            user = db.execute(
                select(User).where(User.email == "ada@studyflow.edu")
            ).scalar_one()
            assert user.password_hash != "StrongPassword1"
            assert user.password_hash.startswith("$argon2")

        # 4. Duplicate registration returns 409.
        dup = client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Ada Two",
                "email": "ada@studyflow.edu",
                "password": "StrongPassword1",
                "confirm_password": "StrongPassword1",
            },
        )
        assert dup.status_code == 409

        # 5. Session persists on protected route.
        me = client.get("/api/v1/auth/me")
        assert me.status_code == 200
        assert me.json()["full_name"] == "Ada Lovelace"

        # 6. CSRF check rejects missing or wrong X-CSRF-Token.
        assert (
            client.patch("/api/v1/auth/me", json={"full_name": "No Csrf"}).status_code
            == 403
        )
        assert (
            client.patch(
                "/api/v1/auth/me",
                json={"full_name": "Wrong Csrf"},
                headers={"X-CSRF-Token": "invalid-token"},
            ).status_code
            == 403
        )

        # 7. Valid CSRF allows profile update.
        updated = client.patch(
            "/api/v1/auth/me",
            json={"full_name": "Ada Byron"},
            headers={"X-CSRF-Token": csrf_token},
        )
        assert updated.status_code == 200
        assert updated.json()["full_name"] == "Ada Byron"

        # 8. Email verification is single-use.
        verify = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
        assert verify.status_code == 200
        assert client.get("/api/v1/auth/me").json()["is_verified"] is True
        reuse = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
        assert reuse.status_code == 400

        # 9. Logout requires CSRF and revokes server session.
        assert client.post("/api/v1/auth/logout").status_code == 403
        logout = client.post(
            "/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token}
        )
        assert logout.status_code == 200
        assert client.get("/api/v1/auth/me").status_code == 401

        # 10. Login rejects wrong password and succeeds with valid password.
        bad_login = client.post(
            "/api/v1/auth/login",
            json={"email": "ada@studyflow.edu", "password": "WrongPassword1"},
        )
        assert bad_login.status_code == 401

        good_login = client.post(
            "/api/v1/auth/login",
            json={"email": "ada@studyflow.edu", "password": "StrongPassword1"},
        )
        assert good_login.status_code == 200
        assert client.get("/api/v1/auth/me").status_code == 200


def test_forgot_and_reset_password_revokes_sessions():
    with TestClient(app) as client:
        client.post(
            "/api/v1/auth/register",
            json={
                "full_name": "Grace Hopper",
                "email": "grace@studyflow.edu",
                "password": "OldPassword1",
                "confirm_password": "OldPassword1",
            },
        )
        # Unknown email gives generic message with no token.
        unknown = client.post(
            "/api/v1/auth/forgot-password", json={"email": "nobody@studyflow.edu"}
        )
        assert unknown.status_code == 200
        assert unknown.json()["dev_token"] is None

        # Known email issues reset token.
        forgot = client.post(
            "/api/v1/auth/forgot-password", json={"email": "grace@studyflow.edu"}
        )
        assert forgot.status_code == 200
        reset_token = forgot.json()["dev_token"]
        assert reset_token

        reset = client.post(
            "/api/v1/auth/reset-password",
            json={
                "token": reset_token,
                "password": "NewPassword2",
                "confirm_password": "NewPassword2",
            },
        )
        assert reset.status_code == 200

        # Active session must be revoked after password reset.
        assert client.get("/api/v1/auth/me").status_code == 401

        # Old password rejected, new password works.
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"email": "grace@studyflow.edu", "password": "OldPassword1"},
            ).status_code
            == 401
        )
        assert (
            client.post(
                "/api/v1/auth/login",
                json={"email": "grace@studyflow.edu", "password": "NewPassword2"},
            ).status_code
            == 200
        )


def test_login_rate_limiting():
    with TestClient(app) as client:
        for _ in range(settings.RATE_LIMIT_LOGIN_MAX):
            resp = client.post(
                "/api/v1/auth/login",
                json={"email": "missing@studyflow.edu", "password": "WrongPassword1"},
            )
            assert resp.status_code == 401

        blocked = client.post(
            "/api/v1/auth/login",
            json={"email": "missing@studyflow.edu", "password": "WrongPassword1"},
        )
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
