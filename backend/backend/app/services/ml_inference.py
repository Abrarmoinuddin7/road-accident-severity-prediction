"""Safe local ML/DL artifact loader and inference adapter (Phase 4 preparation).

IMPORTANT:
- Loads ONLY verified local artifacts declared in model_metadata.json.
- Does NOT write to or activate anything in Supabase.
- Strictly validates and orders the 12 approved UK STATS19 core features.
- Never accepts UK or Hyderabad coordinates as model inputs.
- Always attaches the mandatory Great Britain / not-validated-for-India disclaimer.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from app.core.constants import MODEL_DOMAIN_DISCLAIMER
from app.schemas.prediction import CoreFeatureInput

CORE_FEATURE_ORDER: tuple[str, ...] = (
    "month",
    "is_weekend",
    "day_of_week",
    "hour",
    "weather_conditions",
    "road_surface_conditions",
    "road_type",
    "junction_detail_historic",
    "junction_control",
    "light_conditions",
    "speed_limit",
    "urban_or_rural_area",
)

NUMERIC_FEATURES: tuple[str, ...] = ("month", "is_weekend", "hour", "speed_limit")


_UNKNOWN_CODES: dict[str, frozenset[int]] = {
    "weather_conditions": frozenset({-1, 9}),
    "road_surface_conditions": frozenset({-1, 9}),
    "road_type": frozenset({-1, 9}),
    "junction_detail_historic": frozenset({-1, 99}),
    "light_conditions": frozenset({-1, 7}),
    "urban_or_rural_area": frozenset({-1, 3}),
}


def _normalize_single_row(features: CoreFeatureInput) -> pd.DataFrame:
    """Convert validated 12-feature schema into exact training-time representation."""
    raw = features.model_dump()
    row: dict[str, Any] = {}
    for col in CORE_FEATURE_ORDER:
        val = int(raw[col])
        if col in NUMERIC_FEATURES:
            row[col] = val
        elif col == "junction_control":
            jd = int(raw["junction_detail_historic"])
            if val == -1 and jd == 0:
                row[col] = "Not_At_Junction_NA"
            elif val in {-1, 9}:
                row[col] = "Unknown"
            else:
                row[col] = str(val)
        elif val in _UNKNOWN_CODES.get(col, frozenset()):
            row[col] = "Unknown"
        else:
            row[col] = str(val)
    return pd.DataFrame([row], columns=list(CORE_FEATURE_ORDER))


@dataclass
class LoadedArtifactBundle:
    version: str
    model_name: str
    model_family: str
    model: Any
    preprocessor: Any
    ordered_labels: tuple[str, ...]
    disclaimer: str = MODEL_DOMAIN_DISCLAIMER

    def predict(self, features: CoreFeatureInput) -> dict[str, Any]:
        """Run single-row inference returning class label, probabilities, and disclaimer."""
        df_row = _normalize_single_row(features)
        X_t = self.preprocessor.transform(df_row)

        if self.model_family == "tensorflow":
            probs = np.asarray(self.model.predict(X_t.astype("float32"), verbose=0))[0]
        else:
            probs = np.asarray(self.model.predict_proba(X_t))[0]

        if probs.shape != (len(self.ordered_labels),):
            raise ValueError(f"Unexpected probability shape: {probs.shape}")

        prob_sum = float(np.sum(probs))
        if not np.isfinite(prob_sum) or prob_sum <= 0.0:
            raise ValueError("Model returned invalid probabilities.")
        probs = probs / prob_sum

        pred_idx = int(np.argmax(probs))
        return {
            "predicted_severity": self.ordered_labels[pred_idx],
            "class_probabilities": {
                lbl: round(float(probs[i]), 6)
                for i, lbl in enumerate(self.ordered_labels)
            },
            "model_version": self.version,
            "model_name": self.model_name,
            "model_family": self.model_family,
            "validated_for_india": False,
            "disclaimer": self.disclaimer,
        }


DEFAULT_MODELS_ROOT: Path = Path(__file__).resolve().parents[3] / "storage" / "models"


def _ensure_within_dir(target: Path, parent: Path, label: str) -> None:
    resolved_parent = parent.resolve()
    resolved_target = target.resolve()
    if resolved_target != resolved_parent and resolved_parent not in resolved_target.parents:
        raise ValueError(f"{label} escapes approved directory: {target}")


def load_verified_bundle(
    artifacts_dir: Path,
    *,
    allowed_root: Path | None = None,
) -> LoadedArtifactBundle:
    """Load verified artifacts declared in model_metadata.json inside artifacts_dir."""
    resolved_dir = artifacts_dir.resolve()
    if allowed_root is not None:
        _ensure_within_dir(resolved_dir, allowed_root, "Model directory")

    meta_path = resolved_dir / "model_metadata.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"Missing model metadata manifest: {meta_path}")

    metadata = json.loads(meta_path.read_text(encoding="utf-8"))
    if metadata.get("validated_for_india") is not False:
        raise ValueError("Artifact metadata must explicitly record validated_for_india=false.")

    required_keys = (
        "version",
        "selected_model_name",
        "selected_model_family",
        "selected_model_file",
        "preprocessor_file",
        "class_mapping_file",
    )
    missing_keys = [k for k in required_keys if not metadata.get(k)]
    if missing_keys:
        raise ValueError(f"Incomplete model metadata manifest; missing keys: {missing_keys}")

    prep_path = resolved_dir / str(metadata["preprocessor_file"])
    model_path = resolved_dir / str(metadata["selected_model_file"])
    class_map_path = resolved_dir / str(metadata["class_mapping_file"])
    feature_schema_name = metadata.get("feature_schema_file")
    schema_path = resolved_dir / str(feature_schema_name) if feature_schema_name else None

    files_to_check: list[tuple[str, Path]] = [
        ("Preprocessor artifact", prep_path),
        ("Model artifact", model_path),
        ("Class mapping artifact", class_map_path),
    ]
    if schema_path is not None:
        files_to_check.append(("Feature schema artifact", schema_path))

    for label, p in files_to_check:
        _ensure_within_dir(p, resolved_dir, label)
        if not p.is_file():
            raise FileNotFoundError(f"Missing required artifact file: {p}")

    if schema_path is not None:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        core_feats = tuple(schema.get("core_features", ()))
        if core_feats != CORE_FEATURE_ORDER:
            raise ValueError(
                f"Feature schema mismatch: expected {CORE_FEATURE_ORDER}, got {core_feats}"
            )

    preprocessor = joblib.load(prep_path)
    class_map = json.loads(class_map_path.read_text(encoding="utf-8"))
    ordered_labels = tuple(class_map["ordered_labels"])
    if ordered_labels != ("Fatal", "Serious", "Slight"):
        raise ValueError(f"Unexpected class order: {ordered_labels}")
    raw_map = class_map.get("raw_target_to_index")
    if raw_map is not None and raw_map != {"1": 0, "2": 1, "3": 2}:
        raise ValueError(f"Unexpected raw_target_to_index mapping: {raw_map}")

    family = metadata["selected_model_family"]
    if family == "tensorflow":
        import tensorflow as tf

        model = tf.keras.models.load_model(model_path)
    elif family == "sklearn":
        model = joblib.load(model_path)
    else:
        raise ValueError(f"Unsupported model family: {family}")

    return LoadedArtifactBundle(
        version=str(metadata["version"]),
        model_name=str(metadata["selected_model_name"]),
        model_family=family,
        model=model,
        preprocessor=preprocessor,
        ordered_labels=ordered_labels,
    )


def load_approved_model_bundle(version: str = "v1") -> LoadedArtifactBundle:
    """Load an approved local model bundle strictly restricted to storage/models/."""
    if not version or any(sep in version for sep in ("/", "\\", "..")):
        raise ValueError("Invalid model version identifier.")
    return load_verified_bundle(
        DEFAULT_MODELS_ROOT / version,
        allowed_root=DEFAULT_MODELS_ROOT,
    )
