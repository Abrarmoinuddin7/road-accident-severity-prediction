"""Phase 6D automated integration & contract tests (isolated; zero Supabase writes)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
FRONTEND_API_TS = PROJECT_ROOT / "frontend" / "src" / "services" / "api.ts"

for p in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.main import app
from app.schemas.prediction import CoreFeatureInput
from app.services.hospital_service import haversine_km, is_within_pilot_bounds
from app.services.ml_inference import (
    CORE_FEATURE_ORDER,
    DEFAULT_MODELS_ROOT,
    load_approved_model_bundle,
    load_verified_bundle,
)
from app.services.report_service import sanitize_csv_cell


def _extract_openapi_routes() -> set[tuple[str, str]]:
    """Return {(METHOD, normalized_path)} from FastAPI OpenAPI schema."""
    schema = app.openapi()
    routes: set[tuple[str, str]] = set()
    for path_str, ops in schema["paths"].items():
        # Strip /api/v1 prefix and replace {param} with {*}
        rel = path_str.removeprefix("/api/v1")
        norm = re.sub(r"\{[^}]+\}", "{*}", rel)
        for method in ops:
            if method.upper() in {"GET", "POST", "PUT", "PATCH", "DELETE"}:
                routes.add((method.upper(), norm))
    return routes


def test_frontend_api_paths_match_fastapi_openapi() -> None:
    """Every API call declared in frontend/src/services/api.ts must exist on FastAPI."""
    ts_src = FRONTEND_API_TS.read_text(encoding="utf-8")
    pattern = re.compile(
        r"apiClient\.(get|post|patch|put|delete)(?:<[^>]+>)?\(\s*([`'\"])([^`'\"]+)\2"
    )
    matches = pattern.findall(ts_src)
    assert len(matches) >= 20, f"Expected >=20 frontend API calls, found {len(matches)}"

    backend_routes = _extract_openapi_routes()
    missing: list[tuple[str, str]] = []
    for method, _quote, raw_path in matches:
        norm = re.sub(r"\$\{[^}]+\}", "{*}", raw_path)
        key = (method.upper(), norm)
        if key not in backend_routes:
            missing.append(key)

    assert not missing, f"Frontend calls missing in FastAPI OpenAPI: {missing}"


def test_approved_v1_model_bundle_loads_and_validates() -> None:
    """Load storage/models/v1 through approved-root guard and verify inference contract."""
    assert DEFAULT_MODELS_ROOT.is_dir()
    bundle = load_approved_model_bundle("v1")
    assert bundle.version == "v1"
    assert bundle.model_name == "Random Forest"
    assert bundle.model_family == "sklearn"
    assert bundle.ordered_labels == ("Fatal", "Serious", "Slight")

    sample = CoreFeatureInput(
        month=11,
        is_weekend=1,
        day_of_week=7,
        hour=22,
        weather_conditions=2,
        road_surface_conditions=2,
        road_type=3,
        junction_detail_historic=3,
        junction_control=4,
        light_conditions=4,
        speed_limit=60,
        urban_or_rural_area=2,
    )
    out = bundle.predict(sample)
    assert out["predicted_severity"] in {"Fatal", "Serious", "Slight"}
    assert out["validated_for_india"] is False
    assert "NOT validated for India or Hyderabad" in out["disclaimer"]
    probs = out["class_probabilities"]
    assert list(probs.keys()) == ["Fatal", "Serious", "Slight"]
    assert all(0.0 <= p <= 1.0 for p in probs.values())
    assert sum(probs.values()) == pytest.approx(1.0, abs=1e-4)


def test_artifact_loader_rejects_traversal_and_bad_manifests(tmp_path: Path) -> None:
    """Verify strict path-traversal, validated_for_india, and feature-schema checks."""
    with pytest.raises(ValueError, match="Invalid model version"):
        load_approved_model_bundle("../v1")

    with pytest.raises(ValueError, match="escapes approved directory"):
        load_verified_bundle(tmp_path, allowed_root=DEFAULT_MODELS_ROOT)

    # Reject validated_for_india != False
    bad_meta = tmp_path / "model_metadata.json"
    bad_meta.write_text(json.dumps({"validated_for_india": True}), encoding="utf-8")
    with pytest.raises(ValueError, match="validated_for_india=false"):
        load_verified_bundle(tmp_path)

    # Reject missing required metadata keys
    bad_meta.write_text(json.dumps({"validated_for_india": False}), encoding="utf-8")
    with pytest.raises(ValueError, match="Incomplete model metadata"):
        load_verified_bundle(tmp_path)

    # Reject mismatched feature schema
    (tmp_path / "prep.joblib").write_bytes(b"")
    (tmp_path / "model.joblib").write_bytes(b"")
    (tmp_path / "cls.json").write_text(
        json.dumps({"ordered_labels": ["Fatal", "Serious", "Slight"]}), encoding="utf-8"
    )
    (tmp_path / "fs.json").write_text(
        json.dumps({"core_features": list(CORE_FEATURE_ORDER[:-1])}), encoding="utf-8"
    )
    bad_meta.write_text(
        json.dumps(
            {
                "version": "v_bad",
                "selected_model_name": "Test",
                "selected_model_family": "sklearn",
                "selected_model_file": "model.joblib",
                "preprocessor_file": "prep.joblib",
                "class_mapping_file": "cls.json",
                "feature_schema_file": "fs.json",
                "validated_for_india": False,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Feature schema mismatch"):
        load_verified_bundle(tmp_path)


def test_haversine_and_od08_bounds_accuracy() -> None:
    """Verify straight-line Haversine distance and locked OD-08 rectangle."""
    assert is_within_pilot_bounds(17.4065, 78.4772) is True
    assert is_within_pilot_bounds(17.18, 78.22) is True
    assert is_within_pilot_bounds(17.62, 78.68) is True
    assert is_within_pilot_bounds(17.179, 78.4772) is False
    assert is_within_pilot_bounds(51.5074, -0.1278) is False

    # Same point -> 0 km
    assert haversine_km(17.4065, 78.4772, 17.4065, 78.4772) == pytest.approx(0.0, abs=1e-9)
    # 1 degree latitude ~ 111.195 km
    assert 110.5 <= haversine_km(17.0, 78.4, 18.0, 78.4) <= 112.0


def test_csv_formula_injection_sanitization() -> None:
    assert sanitize_csv_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert sanitize_csv_cell("+cmd|'/c calc'") == "'+cmd|'/c calc'"
    assert sanitize_csv_cell("@evil") == "'@evil"
    assert sanitize_csv_cell("-10") == "'-10"
    assert sanitize_csv_cell("Normal Label") == "Normal Label"
    assert sanitize_csv_cell(None) == ""


def test_public_overview_and_unauthenticated_protection() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/public/overview")
    assert res.status_code == 200
    body = res.json()
    assert body["pilot_bounds"] == {
        "min_latitude": 17.18,
        "max_latitude": 17.62,
        "min_longitude": 78.22,
        "max_longitude": 78.68,
    }
    assert body["severity_classes"] == ["Fatal", "Serious", "Slight"]
    assert "NOT validated for India or Hyderabad" in body["model_disclaimer"]
    assert body["meta"]["live_bed_tracking"] is False

    # Protected endpoints must reject unauthenticated callers with 401
    for path in (
        "/api/v1/auth/me",
        "/api/v1/predictions/form-schema",
        "/api/v1/hospitals",
        "/api/v1/reports",
        "/api/v1/analytics/user/summary",
        "/api/v1/admin/users",
    ):
        r = client.get(path)
        assert r.status_code == 401, f"Expected 401 for {path}, got {r.status_code}"

    # Verify unused MagicMock import is avoided cleanly by checking CORS header on OPTIONS
    opt = client.options(
        "/api/v1/public/overview",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert opt.status_code == 200
    assert opt.headers.get("access-control-allow-origin") == "http://localhost:5173"
