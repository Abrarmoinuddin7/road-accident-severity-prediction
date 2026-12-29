"""Phase 7A tests for database-gated prediction service & activation safety (isolated)."""

from __future__ import annotations

import json
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.core.database import get_db
from app.core.security import create_access_token
from app.main import app
from app.models.hospital import Hospital
from app.models.model_run import ModelRun
from app.models.prediction import Prediction
from app.models.prediction_hospital_recommendation import (
    PredictionHospitalRecommendation,
)
from app.models.user import User
from app.services.model_run_service import activate_model_run
from app.services.prediction_service import (
    _validate_active_artifact_dir,
    clear_model_bundle_cache,
)


def _make_user(*, role: str = "user", email: str = "u@roadsafety.org") -> User:
    return User(
        id=uuid.uuid4(),
        full_name="Test User",
        email=email,
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$dummyhash",
        role=role,
        is_active=True,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


def _make_active_v1_run(**overrides) -> ModelRun:
    defaults = {
        "id": uuid.uuid4(),
        "dataset_id": uuid.uuid4(),
        "training_batch_id": uuid.uuid4(),
        "model_name": "Random Forest",
        "model_family": "sklearn",
        "version_label": "v1",
        "status": "completed",
        "random_seed": 42,
        "artifact_path": "storage/models/v1/random_forest.joblib",
        "preprocessor_path": "storage/models/v1/preprocessor.joblib",
        "is_active_model": True,
        "created_at": datetime.now(UTC),
        "completed_at": datetime.now(UTC),
    }
    defaults.update(overrides)
    return ModelRun(**defaults)


def _make_hospital() -> Hospital:
    return Hospital(
        id=uuid.uuid4(),
        hospital_slug="test-hyd-hosp",
        name="Test Hyderabad Hospital",
        hospital_type="Government",
        address="Test Road",
        locality="Banjara Hills",
        city="Hyderabad",
        state="Telangana",
        pincode="500034",
        latitude=17.412,
        longitude=78.448,
        phone="040-00000000",
        has_emergency_flag=True,
        has_trauma_flag=None,
        data_source="Test fixture",
        is_active=True,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


def _valid_payload() -> dict:
    return {
        "features": {
            "month": 6,
            "is_weekend": 0,
            "day_of_week": 2,
            "hour": 18,
            "weather_conditions": 1,
            "road_surface_conditions": 1,
            "road_type": 6,
            "junction_detail_historic": 0,
            "junction_control": -1,
            "light_conditions": 1,
            "speed_limit": 30,
            "urban_or_rural_area": 1,
        },
        "location": {
            "latitude": 17.4065,
            "longitude": 78.4772,
            "location_label": "Central Hyderabad Test Pin",
        },
        "hospital_filters": {
            "max_radius_km": 15,
            "hospital_type": None,
            "require_emergency_flag": False,
            "require_trauma_flag": False,
            "limit": 5,
        },
    }


def _scalars_result(items: list):
    res = MagicMock()
    res.scalar_one_or_none.return_value = items[0] if items else None
    scalars = MagicMock()
    scalars.all.return_value = items
    res.scalars.return_value = scalars
    return res


def _auth_header(user: User) -> dict[str, str]:
    token, _, _ = create_access_token(subject=str(user.id), role=user.role)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def isolated_client():
    clear_model_bundle_cache()
    session = MagicMock()
    app.dependency_overrides[get_db] = lambda: session
    with TestClient(app) as c:
        yield c, session
    app.dependency_overrides.clear()
    clear_model_bundle_cache()


def test_prediction_service_end_to_end_with_active_v1_mock(isolated_client) -> None:
    """When DB reports a valid active v1 ModelRun, real RF inference runs & persists atomically."""
    client, session = isolated_client
    user = _make_user()
    active_run = _make_active_v1_run()
    hosp = _make_hospital()

    added_objects: list[object] = []
    session.add.side_effect = added_objects.append
    session.get.return_value = user
    session.execute.side_effect = [
        _scalars_result([active_run]),  # get_active_model_run
        _scalars_result([hosp]),        # recommend_hospitals
    ]

    resp = client.post("/api/v1/predictions", headers=_auth_header(user), json=_valid_payload())
    assert resp.status_code == 201, resp.text
    body = resp.json()

    assert body["user_id"] == str(user.id)
    assert body["model_run_id"] == str(active_run.id)
    assert body["predicted_severity"] in {"Fatal", "Serious", "Slight"}
    assert body["within_pilot_bounds"] is True
    assert set(body["class_probabilities"].keys()) == {"Fatal", "Serious", "Slight"}
    assert sum(body["class_probabilities"].values()) == pytest.approx(1.0, abs=1e-4)
    assert body["explanation_payload"]["validated_for_india"] is False
    assert "NOT validated for India or Hyderabad" in body["explanation_summary"]
    assert len(body["recommended_hospitals"]) == 1
    assert body["recommended_hospitals"][0]["hospital_slug"] == "test-hyd-hosp"
    assert body["recommended_hospitals"][0]["has_trauma_flag"] is None

    # Verify atomic persistence of 1 Prediction + 1 PredictionHospitalRecommendation
    preds = [o for o in added_objects if isinstance(o, Prediction)]
    recs = [o for o in added_objects if isinstance(o, PredictionHospitalRecommendation)]
    assert len(preds) == 1
    assert len(recs) == 1
    assert recs[0].ranking_score is None  # OD-04 strict distance-first
    assert len(preds[0].input_features) == 12
    session.commit.assert_called_once()


def test_prediction_returns_503_when_no_active_model(isolated_client) -> None:
    client, session = isolated_client
    user = _make_user()
    session.get.return_value = user
    session.execute.return_value = _scalars_result([])

    resp = client.post("/api/v1/predictions", headers=_auth_header(user), json=_valid_payload())
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "MODEL_NOT_READY"
    session.commit.assert_not_called()


@pytest.mark.parametrize(
    "overrides",
    [
        {"artifact_path": "storage/models/v1/does_not_exist.joblib"},
        {"artifact_path": "../../outside/random_forest.joblib"},
        {"preprocessor_path": None},
        {"version_label": "v999"},
        {"model_name": "Wrong Model Name"},
        {"model_family": "tensorflow"},
    ],
)
def test_prediction_returns_503_on_invalid_active_metadata_or_paths(
    isolated_client, overrides: dict
) -> None:
    client, session = isolated_client
    user = _make_user()
    bad_run = _make_active_v1_run(**overrides)
    session.get.return_value = user
    session.execute.return_value = _scalars_result([bad_run])

    resp = client.post("/api/v1/predictions", headers=_auth_header(user), json=_valid_payload())
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "MODEL_NOT_READY"
    session.commit.assert_not_called()


def test_validate_active_artifact_dir_rejects_india_validated_flag(tmp_path: Path, monkeypatch) -> None:
    import app.services.prediction_service as pred_svc

    monkeypatch.setattr(pred_svc, "DEFAULT_MODELS_ROOT", tmp_path)
    monkeypatch.setattr(pred_svc, "PROJECT_ROOT", tmp_path)
    vdir = tmp_path / "v_bad"
    vdir.mkdir()
    (vdir / "m.joblib").write_bytes(b"x")
    (vdir / "p.joblib").write_bytes(b"x")
    (vdir / "model_metadata.json").write_text(
        json.dumps(
            {
                "version": "v_bad",
                "selected_model_name": "RF",
                "selected_model_family": "sklearn",
                "selected_model_file": "m.joblib",
                "preprocessor_file": "p.joblib",
                "validated_for_india": True,
            }
        ),
        encoding="utf-8",
    )
    run = _make_active_v1_run(
        version_label="v_bad",
        model_name="RF",
        artifact_path="v_bad/m.joblib",
        preprocessor_path="v_bad/p.joblib",
    )
    with pytest.raises(ValueError, match="validated_for_india=false"):
        _validate_active_artifact_dir(run)


def test_prediction_unauthorized_and_invalid_inputs(isolated_client) -> None:
    client, session = isolated_client
    # Unauthorized
    assert client.post("/api/v1/predictions", json=_valid_payload()).status_code == 401

    # Invalid inputs (422)
    user = _make_user()
    session.get.return_value = user
    p = _valid_payload()
    p["features"]["extra_leak"] = 123
    assert client.post("/api/v1/predictions", headers=_auth_header(user), json=p).status_code == 422

    p2 = _valid_payload()
    p2["features"]["speed_limit"] = 80
    assert client.post("/api/v1/predictions", headers=_auth_header(user), json=p2).status_code == 422


def test_activate_model_run_rejects_missing_preprocessor_path() -> None:
    from app.core.exceptions import ConflictError

    session = MagicMock()
    admin = _make_user(role="admin", email="admin@roadsafety.org")
    run = _make_active_v1_run(is_active_model=False, preprocessor_path=None)
    session.get.return_value = run

    with pytest.raises(ConflictError, match="preprocessor_path"):
        activate_model_run(session, actor=admin, model_run_id=run.id)
