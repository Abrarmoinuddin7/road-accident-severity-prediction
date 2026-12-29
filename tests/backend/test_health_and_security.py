"""Tests for app startup, OpenAPI schema, health/public endpoints, logging redaction, and rate limits."""

from __future__ import annotations

import logging
from unittest.mock import MagicMock

import pytest
from app.core.exceptions import RateLimitError
from app.core.logging_config import SecretRedactionFilter
from app.core.rate_limit import SlidingWindowRateLimiter
from app.main import create_app
from fastapi.testclient import TestClient


@pytest.mark.unit
def test_openapi_schema_generates_cleanly(client: TestClient) -> None:
    resp = client.get("/api/v1/openapi.json")
    assert resp.status_code == 200
    spec = resp.json()
    paths = spec["paths"]
    for expected in (
        "/api/v1/health",
        "/api/v1/health/ready",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/hospitals",
        "/api/v1/hospitals/recommend",
        "/api/v1/predictions/form-schema",
        "/api/v1/predictions",
        "/api/v1/reports",
        "/api/v1/admin/users",
        "/api/v1/admin/audit-logs",
    ):
        assert expected in paths, f"Missing route in OpenAPI: {expected}"


@pytest.mark.unit
def test_health_endpoint_and_security_headers(client: TestClient) -> None:
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"
    assert "X-Request-ID" in resp.headers


@pytest.mark.unit
def test_readiness_endpoint_db_ok(client: TestClient, mock_session: MagicMock) -> None:
    mock_session.execute.return_value.scalar_one_or_none.return_value = None
    resp = client.get("/api/v1/health/ready")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ready"
    assert data["database_connected"] is True
    assert data["active_model_ready"] is False


@pytest.mark.unit
def test_readiness_endpoint_degraded_on_db_error(client: TestClient, mock_session: MagicMock) -> None:
    mock_session.execute.side_effect = RuntimeError("db down")
    resp = client.get("/api/v1/health/ready")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "degraded"
    assert data["database_connected"] is False
    assert "db down" not in resp.text


@pytest.mark.unit
def test_public_overview_contains_disclaimers_and_pilot_bounds(client: TestClient) -> None:
    resp = client.get("/api/v1/public/overview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["pilot_bounds"] == {
        "min_latitude": 17.18,
        "max_latitude": 17.62,
        "min_longitude": 78.22,
        "max_longitude": 78.68,
    }
    assert "NOT validated for India or Hyderabad" in data["model_disclaimer"]
    assert data["meta"]["live_bed_tracking"] is False


@pytest.mark.unit
def test_secret_redaction_filter_scrubs_tokens_and_urls() -> None:
    flt = SecretRedactionFilter()
    rec = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname="",
        lineno=1,
        msg="Authorization: Bearer eyJhbGciOi.abc.def url=postgresql+psycopg://u:pw@host:5432/db",
        args=(),
        exc_info=None,
    )
    assert flt.filter(rec) is True
    assert "eyJhbGciOi" not in rec.msg
    assert "pw@host" not in rec.msg
    assert "[REDACTED]" in rec.msg
    assert "[REDACTED_DATABASE_URL]" in rec.msg


@pytest.mark.unit
def test_sliding_window_rate_limiter_blocks_excess() -> None:
    lim = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    lim.check("k1")
    lim.check("k1")
    with pytest.raises(RateLimitError):
        lim.check("k1")


@pytest.mark.unit
def test_unhandled_error_returns_safe_envelope_without_traceback() -> None:
    from fastapi import APIRouter

    app = create_app()
    boom_router = APIRouter()

    @boom_router.get("/boom")
    def boom() -> None:
        raise RuntimeError("sensitive internal detail")

    app.include_router(boom_router)
    with TestClient(app, raise_server_exceptions=False) as tc:
        resp = tc.get("/boom")
    assert resp.status_code == 500
    assert resp.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "sensitive internal detail" not in resp.text
