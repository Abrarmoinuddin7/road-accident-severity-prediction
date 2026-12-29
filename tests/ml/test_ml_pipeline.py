"""Automated tests for dataset validation, feature schema, preprocessing, leakage, artifacts, and inference."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
ML_DIR = PROJECT_ROOT / "ml"
for p in (str(PROJECT_ROOT), str(BACKEND_DIR), str(ML_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.schemas.prediction import CoreFeatureInput
from app.services.ml_inference import load_verified_bundle
from src.data import (
    CLASS_LABELS,
    CORE_FEATURES,
    INDEX_TO_CLASS_LABEL,
    RAW_TARGET_TO_INDEX,
    build_feature_matrix_and_target,
    load_config,
    normalize_feature_row_values,
    split_stratified_70_15_15,
    validate_and_load_raw,
)
from src.preprocessing import build_preprocessor


@pytest.fixture(scope="module")
def config():
    return load_config()


@pytest.fixture(scope="module")
def raw_and_audit(config):
    return validate_and_load_raw(config)


@pytest.mark.ml
def test_dataset_validation_and_counts(raw_and_audit, config) -> None:
    df, audit = raw_and_audit
    assert audit["validation_passed"] is True
    assert df.shape == (106004, 44)
    assert audit["sha256"] == config["expected_sha256"]
    assert audit["exact_duplicates"] == 0
    assert audit["duplicate_collision_index"] == 0
    assert audit["missing_target"] == 0
    assert audit["day_of_week_mismatches_vs_date"] == 0
    assert audit["target_counts_raw"] == {"1": 1602, "2": 23333, "3": 81069}


@pytest.mark.ml
def test_feature_schema_and_zero_leakage(raw_and_audit, config) -> None:
    raw_df, _ = raw_and_audit
    X, y = build_feature_matrix_and_target(raw_df, config["excluded_leakage_columns"])
    assert tuple(X.columns) == CORE_FEATURES
    assert len(X.columns) == 12
    assert set(X.columns).isdisjoint(set(config["excluded_leakage_columns"]))
    assert set(y.unique()) == {0, 1, 2}
    assert RAW_TARGET_TO_INDEX == {1: 0, 2: 1, 3: 2}
    assert tuple(INDEX_TO_CLASS_LABEL[i] for i in range(3)) == CLASS_LABELS


@pytest.mark.ml
def test_stratified_split_and_train_only_preprocessing_no_leakage(raw_and_audit, config) -> None:
    raw_df, _ = raw_and_audit
    X, y = build_feature_matrix_and_target(raw_df, config["excluded_leakage_columns"])
    X_tr, X_val, X_te, y_tr, y_val, y_te = split_stratified_70_15_15(X, y, seed=42)

    assert len(X_tr) + len(X_val) + len(X_te) == len(X)
    # Disjoint indices check
    assert set(X_tr.index).isdisjoint(set(X_val.index))
    assert set(X_tr.index).isdisjoint(set(X_te.index))
    assert set(X_val.index).isdisjoint(set(X_te.index))

    # Fatal class ratio preserved across all three splits (~1.51%)
    for ys in (y_tr, y_val, y_te):
        fatal_pct = float((ys == 0).mean()) * 100.0
        assert 1.45 <= fatal_pct <= 1.57

    # Fit preprocessor strictly on training split & verify unseen category handled cleanly
    prep = build_preprocessor()
    X_tr_t = prep.fit_transform(X_tr)
    X_te_t = prep.transform(X_te)
    assert X_tr_t.shape[1] == X_te_t.shape[1]
    assert np.isfinite(X_tr_t).all() and np.isfinite(X_te_t).all()

    unseen_row = X_te.iloc[[0]].copy()
    unseen_row.loc[:, "weather_conditions"] = "UNSEEN_CODE_999"
    unseen_t = prep.transform(unseen_row)
    assert unseen_t.shape == (1, X_tr_t.shape[1])
    assert np.isfinite(unseen_t).all()


@pytest.mark.ml
def test_reproducible_split_same_seed() -> None:
    df = pd.DataFrame(
        {
            "month": [1, 2, 3, 4, 5, 6] * 10,
            "is_weekend": [0, 1] * 30,
            "day_of_week": [2, 1] * 30,
            "hour": list(range(20)) * 3,
            "weather_conditions": [1, 2, 9] * 20,
            "road_surface_conditions": [1, 2, -1] * 20,
            "road_type": [3, 6] * 30,
            "junction_detail_historic": [0, 3] * 30,
            "junction_control": [-1, 4] * 30,
            "light_conditions": [1, 4, 7] * 20,
            "speed_limit": [20, 30, 60] * 20,
            "urban_or_rural_area": [1, 2] * 30,
        }
    )
    X = normalize_feature_row_values(df)
    y = pd.Series([0, 0, 1, 1, 1, 2, 2, 2, 2, 2] * 6)
    s1 = split_stratified_70_15_15(X, y, seed=42)
    s2 = split_stratified_70_15_15(X, y, seed=42)
    assert list(s1[0].index) == list(s2[0].index)
    assert list(s1[2].index) == list(s2[2].index)
    assert (X.loc[X["junction_detail_historic"] == "0", "junction_control"] == "Not_At_Junction_NA").all()


@pytest.mark.ml
def test_saved_artifacts_load_and_predict_valid_probabilities() -> None:
    artifacts_dir = PROJECT_ROOT / "storage" / "models" / "v1"
    assert (artifacts_dir / "model_metadata.json").is_file(), "Run Phase 4 training first."

    bundle = load_verified_bundle(artifacts_dir)
    sample = CoreFeatureInput(
        month=6,
        is_weekend=0,
        day_of_week=2,
        hour=18,
        weather_conditions=1,
        road_surface_conditions=1,
        road_type=6,
        junction_detail_historic=0,
        junction_control=-1,
        light_conditions=1,
        speed_limit=30,
        urban_or_rural_area=1,
    )
    res1 = bundle.predict(sample)
    res2 = bundle.predict(sample)

    assert res1 == res2  # deterministic reproducibility
    assert res1["predicted_severity"] in {"Fatal", "Serious", "Slight"}
    probs = res1["class_probabilities"]
    assert set(probs.keys()) == {"Fatal", "Serious", "Slight"}
    assert all(0.0 <= v <= 1.0 for v in probs.values())
    assert sum(probs.values()) == pytest.approx(1.0, abs=1e-4)
    assert res1["validated_for_india"] is False
    assert "NOT validated for India or Hyderabad" in res1["disclaimer"]

    # Confirm zero secrets in metadata JSON
    meta_text = (artifacts_dir / "model_metadata.json").read_text(encoding="utf-8").lower()
    for bad in ("password", "secret", "postgresql", "supabase"):
        assert bad not in meta_text

    # Confirm evaluation metrics JSON exists and records all 5 models
    eval_data = json.loads((artifacts_dir / "evaluation_metrics.json").read_text(encoding="utf-8"))
    assert len(eval_data["test_metrics"]) == 5


@pytest.mark.ml
def test_invalid_inference_inputs_rejected() -> None:
    with pytest.raises(ValidationError):
        CoreFeatureInput(
            month=13,  # invalid
            is_weekend=0,
            day_of_week=2,
            hour=18,
            weather_conditions=1,
            road_surface_conditions=1,
            road_type=6,
            junction_detail_historic=0,
            junction_control=-1,
            light_conditions=1,
            speed_limit=30,
            urban_or_rural_area=1,
        )
    with pytest.raises(ValidationError):
        CoreFeatureInput(
            month=6,
            is_weekend=0,
            day_of_week=2,
            hour=18,
            weather_conditions=1,
            road_surface_conditions=1,
            road_type=6,
            junction_detail_historic=0,
            junction_control=-1,
            light_conditions=1,
            speed_limit=80,  # km/h rejected; must be UK mph set
            urban_or_rural_area=1,
        )
