"""Tests for hospitals, Haversine ranking, 12-feature prediction validation, ownership, reports, and admin CRUD."""

from __future__ import annotations

import uuid
from unittest.mock import MagicMock

import pytest
from app.services.hospital_service import haversine_km, is_within_pilot_bounds
from app.services.report_service import sanitize_csv_cell
from fastapi.testclient import TestClient

from .conftest import (
    auth_header,
    make_dataset,
    make_hospital,
    make_model_run,
    make_prediction,
    make_report,
    make_user,
)


def _scalars_result(items):
    res = MagicMock()
    res.scalars.return_value.all.return_value = items
    res.scalar_one.return_value = len(items)
    res.scalar_one_or_none.return_value = items[0] if items else None
    res.all.return_value = items
    return res


def _valid_12_features() -> dict[str, int]:
    return {
        "month": 6,
        "is_weekend": 0,
        "day_of_week": 2,  # Monday
        "hour": 18,
        "weather_conditions": 1,
        "road_surface_conditions": 1,
        "road_type": 6,
        "junction_detail_historic": 0,
        "junction_control": -1,
        "light_conditions": 1,
        "speed_limit": 30,
        "urban_or_rural_area": 1,
    }


@pytest.mark.unit
def test_haversine_and_pilot_bounds() -> None:
    assert haversine_km(17.42, 78.45, 17.42, 78.45) == pytest.approx(0.0, abs=1e-6)
    dist = haversine_km(17.372954, 78.474270, 17.423123, 78.503454)
    assert 6.0 < dist < 7.0
    assert is_within_pilot_bounds(17.3850, 78.4867) is True
    assert is_within_pilot_bounds(17.10, 78.48) is False


@pytest.mark.unit
def test_hospital_recommendations_distance_first_and_bounds_warning(
    client: TestClient, mock_session: MagicMock
) -> None:
    user = make_user()
    mock_session.get.return_value = user
    near = make_hospital(slug="near-h", name="Near Hospital", lat=17.421, lng=78.451, has_emergency=True)
    far = make_hospital(slug="far-h", name="Far Hospital", lat=17.450, lng=78.480, has_emergency=None)
    mock_session.execute.return_value = _scalars_result([far, near])

    resp = client.post(
        "/api/v1/hospitals/recommend",
        headers=auth_header(user),
        json={"latitude": 17.420, "longitude": 78.450, "max_radius_km": 10, "limit": 5},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["within_pilot_bounds"] is True
    assert data["bounds_warning"] is None
    assert [r["hospital_slug"] for r in data["recommendations"]] == ["near-h", "far-h"]
    assert data["recommendations"][0]["has_trauma_flag"] is None
    assert "108 or 112" in data["disclaimer"]

    # Out-of-bounds warning check
    oob = client.post(
        "/api/v1/hospitals/recommend",
        headers=auth_header(user),
        json={"latitude": 12.9716, "longitude": 77.5946, "max_radius_km": 10},
    )
    assert oob.status_code == 200
    assert oob.json()["within_pilot_bounds"] is False
    assert oob.json()["bounds_warning"] is not None


@pytest.mark.unit
def test_public_hospital_preview_works_without_login(
    client: TestClient, mock_session: MagicMock
) -> None:
    h = make_hospital(slug="preview-h", name="Preview Hospital")
    mock_session.execute.side_effect = [_scalars_result([h]), _scalars_result([h])]
    resp = client.get("/api/v1/public/hospitals/preview?limit=5")
    assert resp.status_code == 200
    assert resp.json()["total_returned"] == 1


@pytest.mark.unit
def test_prediction_form_schema_has_exact_12_features(
    client: TestClient, mock_session: MagicMock
) -> None:
    user = make_user()
    mock_session.get.return_value = user
    mock_session.execute.return_value = _scalars_result([])

    resp = client.get("/api/v1/predictions/form-schema", headers=auth_header(user))
    assert resp.status_code == 200
    data = resp.json()
    assert data["active_model_ready"] is False
    assert len(data["features"]) == 12
    assert data["speed_unit"] == "mph"
    assert "NOT validated for India or Hyderabad" in data["model_disclaimer"]


@pytest.mark.unit
def test_prediction_returns_503_model_not_ready_and_rejects_bad_features(
    client: TestClient, mock_session: MagicMock
) -> None:
    user = make_user()
    mock_session.get.return_value = user
    mock_session.execute.return_value = _scalars_result([])

    ok_shape = {
        "features": _valid_12_features(),
        "location": {"latitude": 17.385, "longitude": 78.4867},
    }
    resp = client.post("/api/v1/predictions", headers=auth_header(user), json=ok_shape)
    assert resp.status_code == 503
    assert resp.json()["error"]["code"] == "MODEL_NOT_READY"

    # Bad speed limit (km/h 80 not in UK mph set)
    bad_speed = _valid_12_features()
    bad_speed["speed_limit"] = 80
    r_bad = client.post(
        "/api/v1/predictions",
        headers=auth_header(user),
        json={"features": bad_speed, "location": {"latitude": 17.385, "longitude": 78.4867}},
    )
    assert r_bad.status_code == 422

    # Mismatched day_of_week (Monday=2) vs is_weekend=1
    bad_wknd = _valid_12_features()
    bad_wknd["is_weekend"] = 1
    r_wknd = client.post(
        "/api/v1/predictions",
        headers=auth_header(user),
        json={"features": bad_wknd, "location": {"latitude": 17.385, "longitude": 78.4867}},
    )
    assert r_wknd.status_code == 422


@pytest.mark.unit
def test_ownership_enforcement_on_predictions_and_reports(
    client: TestClient, mock_session: MagicMock
) -> None:
    alice = make_user(email="alice@roadsafety.org")
    bob = make_user(email="bob@roadsafety.org")
    bobs_pred = make_prediction(user_id=bob.id)
    bobs_report = make_report(user_id=bob.id, prediction_id=bobs_pred.id)

    def _get(model, obj_id):
        if obj_id == alice.id:
            return alice
        if obj_id == bobs_pred.id:
            return bobs_pred
        if obj_id == bobs_report.id:
            return bobs_report
        return None

    mock_session.get.side_effect = _get
    headers = auth_header(alice)

    assert client.get(f"/api/v1/predictions/{bobs_pred.id}", headers=headers).status_code == 403
    assert client.delete(f"/api/v1/predictions/{bobs_pred.id}", headers=headers).status_code == 403
    assert client.get(f"/api/v1/reports/{bobs_report.id}", headers=headers).status_code == 403
    assert (
        client.post(f"/api/v1/reports/prediction/{bobs_pred.id}/pdf", headers=headers).status_code
        == 403
    )


@pytest.mark.unit
def test_report_csv_formula_neutralization_and_pdf_streaming(
    client: TestClient, mock_session: MagicMock
) -> None:
    assert sanitize_csv_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    assert sanitize_csv_cell("+1+1") == "'+1+1"
    assert sanitize_csv_cell("safe text") == "safe text"

    user = make_user()
    pred = make_prediction(user_id=user.id)
    pred.location_label = "=MALICIOUS"

    mock_session.get.side_effect = lambda m, oid: user if oid == user.id else (pred if oid == pred.id else None)
    mock_session.execute.side_effect = [
        _scalars_result([pred]),
        _scalars_result([pred]),
        _scalars_result([]),
    ]

    headers = auth_header(user)
    csv_resp = client.get("/api/v1/reports/predictions/csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "'=MALICIOUS" in csv_resp.text

    pdf_resp = client.post(f"/api/v1/reports/prediction/{pred.id}/pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")


@pytest.mark.unit
def test_admin_dataset_archive_blocked_if_active_model_exists(
    client: TestClient, mock_session: MagicMock
) -> None:
    admin = make_user(role="admin", email="admin@roadsafety.org")
    ds = make_dataset()
    active_run = make_model_run(dataset_id=ds.id, is_active_model=True)

    mock_session.get.side_effect = lambda m, oid: admin if oid == admin.id else (ds if oid == ds.id else None)
    mock_session.execute.return_value = _scalars_result([active_run.id])

    resp = client.delete(f"/api/v1/admin/datasets/{ds.id}", headers=auth_header(admin))
    assert resp.status_code == 409


@pytest.mark.unit
def test_admin_model_activate_requires_completed_status(
    client: TestClient, mock_session: MagicMock
) -> None:
    admin = make_user(role="admin", email="admin@roadsafety.org")
    run = make_model_run(dataset_id=uuid.uuid4(), status="queued")

    mock_session.get.side_effect = lambda m, oid: admin if oid == admin.id else (run if oid == run.id else None)
    resp = client.post(f"/api/v1/admin/models/{run.id}/activate", headers=auth_header(admin))
    assert resp.status_code == 409
