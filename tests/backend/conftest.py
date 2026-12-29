"""Isolated pytest fixtures for FastAPI backend tests (zero real DB writes)."""

from __future__ import annotations

import os
import sys
import uuid
from datetime import UTC, date, datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Provide a synthetic test JWT secret before importing app modules (never touches real .env)
os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-synthetic-jwt-secret-key-min-32-chars!!")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://test_user:test_pass@localhost:5432/test_db",
)

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import login_limiter, prediction_limiter, register_limiter
from app.core.security import create_access_token, hash_password, token_denylist
from app.main import create_app
from app.models.dataset import Dataset
from app.models.hospital import Hospital
from app.models.model_run import ModelRun
from app.models.prediction import Prediction
from app.models.report import Report
from app.models.user import User


@pytest.fixture(autouse=True)
def reset_state() -> None:
    """Clear in-memory denylist and rate limiters between every test."""
    get_settings.cache_clear()
    token_denylist.clear()
    login_limiter.reset()
    register_limiter.reset()
    prediction_limiter.reset()
    yield
    token_denylist.clear()
    login_limiter.reset()
    register_limiter.reset()
    prediction_limiter.reset()


@pytest.fixture()
def mock_session() -> MagicMock:
    session = MagicMock()
    session.get.return_value = None
    return session


@pytest.fixture()
def client(mock_session: MagicMock) -> TestClient:
    app = create_app()

    def _override_db():
        yield mock_session

    app.dependency_overrides[get_db] = _override_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


def make_user(
    *,
    role: str = "user",
    is_active: bool = True,
    email: str = "alice@roadsafety.org",
    full_name: str = "Alice Tester",
    password: str = "ValidTestPass!2026",
    user_id: uuid.UUID | None = None,
) -> User:
    now = datetime.now(UTC)
    return User(
        id=user_id or uuid.uuid4(),
        full_name=full_name,
        email=email,
        password_hash=hash_password(password),
        role=role,
        is_active=is_active,
        created_at=now,
        updated_at=now,
    )


def auth_header(user: User) -> dict[str, str]:
    token, _, _ = create_access_token(subject=str(user.id), role=user.role)
    return {"Authorization": f"Bearer {token}"}


def make_hospital(
    *,
    slug: str = "sample-hosp",
    name: str = "Sample Hospital",
    hospital_type: str = "Private",
    lat: float = 17.4200,
    lng: float = 78.4500,
    has_emergency: bool | None = None,
    has_trauma: bool | None = None,
    is_active: bool = True,
) -> Hospital:
    now = datetime.now(UTC)
    return Hospital(
        id=uuid.uuid4(),
        hospital_slug=slug,
        name=name,
        hospital_type=hospital_type,
        address="Test Road, Hyderabad",
        locality="Punjagutta",
        city="Hyderabad",
        state="Telangana",
        pincode="500082",
        latitude=lat,
        longitude=lng,
        phone="040-12345678",
        has_emergency_flag=has_emergency,
        has_trauma_flag=has_trauma,
        data_source="OSM node/123456",
        last_verified_date=date(2026, 12, 26),
        is_active=is_active,
        created_at=now,
        updated_at=now,
    )


def make_prediction(user_id: uuid.UUID, model_run_id: uuid.UUID | None = None) -> Prediction:
    return Prediction(
        id=uuid.uuid4(),
        user_id=user_id,
        model_run_id=model_run_id or uuid.uuid4(),
        input_features={"speed_limit": 30, "weather_conditions": 1},
        latitude=17.3850,
        longitude=78.4867,
        location_label="Central Hyderabad",
        predicted_severity="Serious",
        class_probabilities={"Fatal": 0.05, "Serious": 0.65, "Slight": 0.30},
        explanation_payload={"features": []},
        explanation_summary="Sample persisted test prediction.",
        within_pilot_bounds=True,
        created_at=datetime.now(UTC),
    )


def make_report(user_id: uuid.UUID, prediction_id: uuid.UUID | None = None) -> Report:
    return Report(
        id=uuid.uuid4(),
        user_id=user_id,
        report_type="single_prediction",
        format="pdf",
        prediction_id=prediction_id,
        filter_params=None,
        file_path=None,
        created_at=datetime.now(UTC),
    )


def make_dataset(status: str = "ready", is_active: bool = False) -> Dataset:
    return Dataset(
        id=uuid.uuid4(),
        name="STATS19 2022",
        description="Test metadata",
        source_region="Great Britain",
        original_filename="test.csv",
        stored_file_path="../storage/datasets/test.csv",
        file_size_bytes=1024,
        row_count=100,
        column_count=44,
        status=status,
        is_active=is_active,
        created_at=datetime.now(UTC),
    )


def make_model_run(
    dataset_id: uuid.UUID,
    status: str = "completed",
    artifact_path: str | None = "/tmp/model.joblib",
    is_active_model: bool = False,
) -> ModelRun:
    return ModelRun(
        id=uuid.uuid4(),
        dataset_id=dataset_id,
        training_batch_id=uuid.uuid4(),
        model_name="Random Forest",
        model_family="sklearn",
        version_label="v1",
        status=status,
        random_seed=42,
        evaluation_metrics={"f1_macro": 0.55, "accuracy": 0.72},
        artifact_path=artifact_path,
        preprocessor_path="/tmp/prep.joblib",
        is_active_model=is_active_model,
        created_at=datetime.now(UTC),
    )
