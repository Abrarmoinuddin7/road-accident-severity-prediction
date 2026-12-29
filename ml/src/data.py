"""Dataset validation, feature derivation, sentinel handling, and stratified splitting."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pandas as pd
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = PROJECT_ROOT / "ml" / "configs" / "training_config.json"

CORE_FEATURES: tuple[str, ...] = (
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
CATEGORICAL_FEATURES: tuple[str, ...] = (
    "day_of_week",
    "weather_conditions",
    "road_surface_conditions",
    "road_type",
    "junction_detail_historic",
    "junction_control",
    "light_conditions",
    "urban_or_rural_area",
)

CLASS_LABELS: tuple[str, ...] = ("Fatal", "Serious", "Slight")
RAW_TARGET_TO_INDEX: dict[int, int] = {1: 0, 2: 1, 3: 2}
INDEX_TO_CLASS_LABEL: dict[int, str] = {0: "Fatal", 1: "Serious", 2: "Slight"}

REQUIRED_RAW_COLUMNS: tuple[str, ...] = (
    "collision_index",
    "date",
    "time",
    "day_of_week",
    "weather_conditions",
    "road_surface_conditions",
    "road_type",
    "junction_detail_historic",
    "junction_control",
    "light_conditions",
    "speed_limit",
    "urban_or_rural_area",
    "collision_severity",
)


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def validate_and_load_raw(config: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load the immutable STATS19 2022 CSV and verify integrity, schema, and target counts."""
    csv_path = PROJECT_ROOT / config["dataset_path"]
    if not csv_path.is_file():
        raise FileNotFoundError(f"Primary dataset not found: {csv_path}")

    actual_sha = compute_sha256(csv_path)
    expected_sha = config["expected_sha256"]
    if actual_sha != expected_sha:
        raise ValueError(f"Dataset SHA-256 mismatch: expected {expected_sha}, got {actual_sha}")

    df = pd.read_csv(csv_path, low_memory=False)
    if df.shape != (config["expected_rows"], config["expected_columns"]):
        raise ValueError(
            f"Unexpected shape {df.shape}; expected "
            f"({config['expected_rows']}, {config['expected_columns']})"
        )

    missing_cols = [c for c in REQUIRED_RAW_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    exact_dups = int(df.duplicated().sum())
    id_dups = int(df["collision_index"].duplicated().sum())
    if exact_dups != 0 or id_dups != 0:
        raise ValueError(f"Unexpected duplicates: exact={exact_dups}, collision_index={id_dups}")

    target_col = config["target_column"]
    missing_target = int(df[target_col].isna().sum())
    if missing_target != 0:
        raise ValueError(f"Target {target_col} has {missing_target} missing values")

    vc = df[target_col].value_counts().sort_index()
    actual_counts = {str(int(k)): int(v) for k, v in vc.items()}
    if actual_counts != config["expected_target_counts"]:
        raise ValueError(
            f"Target class counts mismatch: expected {config['expected_target_counts']}, "
            f"got {actual_counts}"
        )

    # Check feature derivation consistency: day_of_week in STATS19 is 1=Sun..7=Sat
    parsed_date = pd.to_datetime(df["date"], format="%d/%m/%Y", errors="raise")
    derived_dow = ((parsed_date.dt.dayofweek + 1) % 7) + 1  # Mon=0->2, ..., Sat=5->7, Sun=6->1
    dow_mismatches = int((derived_dow != df["day_of_week"]).sum())
    if dow_mismatches != 0:
        raise ValueError(f"Found {dow_mismatches} day_of_week mismatches vs date!")

    parsed_time = pd.to_datetime(df["time"], format="%H:%M", errors="raise")

    audit = {
        "dataset_path": config["dataset_path"],
        "sha256": actual_sha,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "exact_duplicates": exact_dups,
        "duplicate_collision_index": id_dups,
        "missing_target": missing_target,
        "date_min": str(parsed_date.min().date()),
        "date_max": str(parsed_date.max().date()),
        "day_of_week_mismatches_vs_date": dow_mismatches,
        "time_parse_errors": int(parsed_time.isna().sum()),
        "target_counts_raw": actual_counts,
        "validation_passed": True,
    }
    return df, audit


def normalize_feature_row_values(df: pd.DataFrame) -> pd.DataFrame:
    """Apply approved docs/feature-schema.md sentinel & Unknown handling.

    Works identically for both training batches and single-row API inference.
    """
    out = df[list(CORE_FEATURES)].copy()

    for col in NUMERIC_FEATURES:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    # Approved sentinel-to-Unknown mappings (never impute Unknown as Fine/Dry/Daylight)
    junc_detail_num = pd.to_numeric(out["junction_detail_historic"], errors="coerce")
    junc_ctrl_num = pd.to_numeric(out["junction_control"], errors="coerce")

    def _to_cat(series: pd.Series, unknown_codes: set[int]) -> pd.Series:
        num = pd.to_numeric(series, errors="coerce")
        result = num.map(
            lambda v: "Unknown"
            if pd.isna(v) or int(v) in unknown_codes
            else str(int(v))
        )
        return result.astype(str)

    out["day_of_week"] = _to_cat(out["day_of_week"], {-1})
    out["weather_conditions"] = _to_cat(out["weather_conditions"], {-1, 9})
    out["road_surface_conditions"] = _to_cat(out["road_surface_conditions"], {-1, 9})
    out["road_type"] = _to_cat(out["road_type"], {-1, 9})
    out["junction_detail_historic"] = _to_cat(out["junction_detail_historic"], {-1, 99})
    out["light_conditions"] = _to_cat(out["light_conditions"], {-1, 7})
    out["urban_or_rural_area"] = _to_cat(out["urban_or_rural_area"], {-1, 3})

    # Conditional junction_control rule from docs/feature-schema.md:
    # -1 when junction_detail_historic == 0 -> "Not_At_Junction_NA"
    # remaining -1 and 9 -> "Unknown"
    ctrl_vals: list[str] = []
    for jd, jc in zip(junc_detail_num, junc_ctrl_num, strict=True):
        if pd.isna(jc):
            ctrl_vals.append("Unknown")
        else:
            jc_i = int(jc)
            if jc_i == -1 and not pd.isna(jd) and int(jd) == 0:
                ctrl_vals.append("Not_At_Junction_NA")
            elif jc_i in {-1, 9}:
                ctrl_vals.append("Unknown")
            else:
                ctrl_vals.append(str(jc_i))
    out["junction_control"] = pd.Series(ctrl_vals, index=out.index, dtype=str)

    return out[list(CORE_FEATURES)]


def build_feature_matrix_and_target(
    raw_df: pd.DataFrame, excluded_leakage_columns: list[str]
) -> tuple[pd.DataFrame, pd.Series]:
    """Derive strictly the 12 approved core features and mapped target (0=Fatal,1=Serious,2=Slight)."""
    parsed_date = pd.to_datetime(raw_df["date"], format="%d/%m/%Y", errors="raise")
    parsed_time = pd.to_datetime(raw_df["time"], format="%H:%M", errors="raise")

    derived = pd.DataFrame(
        {
            "month": parsed_date.dt.month.astype(int),
            "is_weekend": parsed_date.dt.dayofweek.isin([5, 6]).astype(int),
            "day_of_week": raw_df["day_of_week"].astype(int),
            "hour": parsed_time.dt.hour.astype(int),
            "weather_conditions": raw_df["weather_conditions"],
            "road_surface_conditions": raw_df["road_surface_conditions"],
            "road_type": raw_df["road_type"],
            "junction_detail_historic": raw_df["junction_detail_historic"],
            "junction_control": raw_df["junction_control"],
            "light_conditions": raw_df["light_conditions"],
            "speed_limit": raw_df["speed_limit"],
            "urban_or_rural_area": raw_df["urban_or_rural_area"],
        },
        index=raw_df.index,
    )

    # Leakage assertion: zero excluded columns may enter X
    leak_overlap = set(derived.columns).intersection(set(excluded_leakage_columns))
    if leak_overlap:
        raise AssertionError(f"Leakage columns entered feature matrix: {leak_overlap}")
    if tuple(derived.columns) != CORE_FEATURES:
        raise AssertionError("Feature order does not match approved CORE_FEATURES.")

    X = normalize_feature_row_values(derived)
    y = raw_df["collision_severity"].map(RAW_TARGET_TO_INDEX).astype(int)
    if y.isna().any():
        raise ValueError("Unmapped severity label encountered.")
    return X, y


def split_stratified_70_15_15(
    X: pd.DataFrame, y: pd.Series, *, seed: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, pd.Series]:
    """Perform reproducible stratified 70% train / 15% validation / 15% test split."""
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=seed
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=seed
    )
    return X_train, X_val, X_test, y_train, y_val, y_test
