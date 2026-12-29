"""Tests for authentication, JWT validation, logout revocation, inactive users, and RBAC."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import MagicMock

import jwt
import pytest
from app.core.config import get_settings
from app.core.security import decode_access_token
from fastapi.testclient import TestClient

from .conftest import auth_header, make_user


def _scalar_result(value):
    res = MagicMock()
    res.scalar_one_or_none.return_value = value
    res.scalar_one.return_value = value
    return res


@pytest.mark.unit
def test_register_assigns_user_role_and_hides_password_hash(
    client: TestClient, mock_session: MagicMock
) -> None:
    mock_session.execute.return_value = _scalar_result(None)

    def _fake_refresh(obj):
        obj.created_at = datetime.now(UTC)
        obj.updated_at = datetime.now(UTC)

    mock_session.refresh.side_effect = _fake_refresh

    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "New User",
            "email": "NewUser@RoadSafety.ORG",
            "password": "StrongPassword!123",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["user"]["role"] == "user"
    assert data["user"]["email"] == "newuser@roadsafety.org"
    assert "password_hash" not in data["user"]
    assert data["token_type"] == "bearer"


@pytest.mark.unit
def test_register_rejects_role_mass_assignment(client: TestClient) -> None:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Hacker",
            "email": "hacker@roadsafety.org",
            "password": "StrongPassword!123",
            "role": "admin",
        },
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.unit
def test_register_duplicate_email_returns_409(
    client: TestClient, mock_session: MagicMock
) -> None:
    mock_session.execute.return_value = _scalar_result("existing-id")
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dup User",
            "email": "dup@roadsafety.org",
            "password": "StrongPassword!123",
        },
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "CONFLICT"


@pytest.mark.unit
def test_login_success_and_wrong_password_rejected(
    client: TestClient, mock_session: MagicMock
) -> None:
    user = make_user(password="CorrectHorse!2026")
    mock_session.execute.return_value = _scalar_result(user)

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "CorrectHorse!2026"},
    )
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "WrongPassword!999"},
    )
    assert bad.status_code == 401
    assert bad.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.unit
def test_inactive_user_blocked_on_login_and_me(
    client: TestClient, mock_session: MagicMock
) -> None:
    inactive = make_user(is_active=False, password="CorrectHorse!2026")
    mock_session.execute.return_value = _scalar_result(inactive)
    mock_session.get.return_value = inactive

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": inactive.email, "password": "CorrectHorse!2026"},
    )
    assert login_resp.status_code == 401
    assert login_resp.json()["error"]["code"] == "ACCOUNT_INACTIVE"

    me_resp = client.get("/api/v1/auth/me", headers=auth_header(inactive))
    assert me_resp.status_code == 401
    assert me_resp.json()["error"]["code"] == "ACCOUNT_INACTIVE"


@pytest.mark.unit
def test_jwt_expired_and_tampered_rejected(client: TestClient) -> None:
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000001",
            "role": "user",
            "jti": "j1",
            "iat": int((datetime.now(UTC) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(UTC) - timedelta(hours=1)).timestamp()),
            "type": "access",
        },
        settings.require_jwt_secret_key(),
        algorithm="HS256",
    )
    r1 = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert r1.status_code == 401

    r2 = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert r2.status_code == 401


@pytest.mark.unit
def test_logout_revokes_token_immediately(
    client: TestClient, mock_session: MagicMock
) -> None:
    user = make_user()
    mock_session.get.return_value = user
    headers = auth_header(user)
    token = headers["Authorization"].split()[1]

    assert decode_access_token(token)["sub"] == str(user.id)
    out = client.post("/api/v1/auth/logout", headers=headers)
    assert out.status_code == 200

    after = client.get("/api/v1/auth/me", headers=headers)
    assert after.status_code == 401


@pytest.mark.unit
def test_change_password_and_deactivate_account(
    client: TestClient, mock_session: MagicMock
) -> None:
    user = make_user(password="OldPassword!2026")
    mock_session.get.return_value = user
    headers = auth_header(user)

    bad = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "WrongOldPassword!", "new_password": "NewPassword!2026"},
    )
    assert bad.status_code == 401

    ok = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "OldPassword!2026", "new_password": "NewPassword!2026"},
    )
    assert ok.status_code == 200
    # Token used to change password is now revoked
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

    # Deactivating standard user succeeds and revokes token
    new_headers = auth_header(user)
    deact = client.post("/api/v1/auth/deactivate", headers=new_headers)
    assert deact.status_code == 200
    assert user.is_active is False


@pytest.mark.unit
def test_last_active_admin_cannot_be_demoted_or_deactivated(
    client: TestClient, mock_session: MagicMock
) -> None:
    admin = make_user(role="admin", email="admin@roadsafety.org")
    mock_session.get.return_value = admin
    mock_session.execute.return_value = _scalar_result(1)
    headers = auth_header(admin)

    r1 = client.patch(
        f"/api/v1/admin/users/{admin.id}",
        headers=headers,
        json={"role": "user"},
    )
    assert r1.status_code == 400

    r2 = client.post("/api/v1/auth/deactivate", headers=headers)
    assert r2.status_code == 400


@pytest.mark.unit
def test_admin_endpoints_reject_normal_users_and_unauthenticated(
    client: TestClient, mock_session: MagicMock
) -> None:
    user = make_user(role="user")
    mock_session.get.return_value = user

    assert client.get("/api/v1/admin/users").status_code == 401
    assert client.get("/api/v1/admin/audit-logs").status_code == 401
    assert client.get("/api/v1/admin/users", headers=auth_header(user)).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=auth_header(user)).status_code == 403
    assert client.get("/api/v1/analytics/admin/overview", headers=auth_header(user)).status_code == 403
