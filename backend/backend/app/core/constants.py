"""Authoritative project constants locked in Phase 1 and Phase 2 documentation."""

from __future__ import annotations

from typing import Any

# OD-08: APPROVED / LOCKED (Option 2) — Greater Hyderabad pilot rectangle.
# Initial pilot rectangle only; NOT complete Hyderabad metropolitan or ORR coverage.
PILOT_BOUNDS_MIN_LAT: float = 17.18
PILOT_BOUNDS_MAX_LAT: float = 17.62
PILOT_BOUNDS_MIN_LNG: float = 78.22
PILOT_BOUNDS_MAX_LNG: float = 78.68

# OD-10: Native three-class collision-level severity schema (no merging).
SEVERITY_CLASSES: tuple[str, ...] = ("Fatal", "Serious", "Slight")

# Pagination limits
DEFAULT_PAGE_SIZE: int = 20
MAX_PAGE_SIZE: int = 100
PUBLIC_HOSPITAL_PREVIEW_LIMIT: int = 10

# Mandatory transparent disclaimers
HOSPITAL_DISCLAIMER: str = (
    "Hospital metadata is static and curated. It does NOT reflect live bed, ICU, "
    "doctor, or ambulance availability. Distances are approximate straight-line "
    "(Haversine) distances. In a real emergency, call 108 or 112."
)
MODEL_DOMAIN_DISCLAIMER: str = (
    "Severity predictions are produced by an academic prototype trained on Great Britain "
    "police-reported personal-injury collision data (UK DfT STATS19 2022, OGL v3.0) and "
    "are NOT validated for India or Hyderabad. Hyderabad hospital recommendations remain "
    "a separate India-focused static feature."
)
OUT_OF_BOUNDS_WARNING: str = (
    "Selected coordinates fall outside the approved OD-08 Greater Hyderabad pilot rectangle "
    "(lat 17.18–17.62, lng 78.22–78.68). Distances are still computed against the curated "
    "Hyderabad pilot hospitals only."
)

# Valid values for the approved 12-feature UK STATS19 core schema (docs/feature-schema.md)
VALID_WEATHER_CODES: frozenset[int] = frozenset({1, 2, 3, 4, 5, 6, 7, 8, 9})
VALID_ROAD_SURFACE_CODES: frozenset[int] = frozenset({1, 2, 3, 4, 5, 6, 7, 9})
VALID_ROAD_TYPE_CODES: frozenset[int] = frozenset({1, 2, 3, 6, 7, 9, 12})
VALID_JUNCTION_DETAIL_HISTORIC_CODES: frozenset[int] = frozenset(
    {0, 1, 2, 3, 5, 6, 7, 8, 9, 99}
)
VALID_JUNCTION_CONTROL_CODES: frozenset[int] = frozenset({-1, 0, 1, 2, 3, 4, 9})
VALID_LIGHT_CODES: frozenset[int] = frozenset({1, 4, 5, 6, 7})
VALID_SPEED_LIMITS_MPH: frozenset[int] = frozenset({20, 30, 40, 50, 60, 70})
VALID_URBAN_RURAL_CODES: frozenset[int] = frozenset({1, 2, 3})

# Authoritative metadata served by GET /api/v1/predictions/form-schema
CORE_FEATURE_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "month",
        "label": "Month",
        "type": "integer",
        "min": 1,
        "max": 12,
        "derived_from": "date",
    },
    {
        "name": "is_weekend",
        "label": "Weekend",
        "type": "integer",
        "allowed_values": [0, 1],
        "derived_from": "date",
    },
    {
        "name": "day_of_week",
        "label": "Day of Week",
        "type": "categorical",
        "options": [
            {"value": 1, "label": "Sunday"},
            {"value": 2, "label": "Monday"},
            {"value": 3, "label": "Tuesday"},
            {"value": 4, "label": "Wednesday"},
            {"value": 5, "label": "Thursday"},
            {"value": 6, "label": "Friday"},
            {"value": 7, "label": "Saturday"},
        ],
        "derived_from": "date",
    },
    {
        "name": "hour",
        "label": "Hour of Day",
        "type": "integer",
        "min": 0,
        "max": 23,
        "derived_from": "time",
    },
    {
        "name": "weather_conditions",
        "label": "Weather Conditions",
        "type": "categorical",
        "options": [
            {"value": 1, "label": "Fine no high winds"},
            {"value": 2, "label": "Raining no high winds"},
            {"value": 3, "label": "Snowing no high winds"},
            {"value": 4, "label": "Fine + high winds"},
            {"value": 5, "label": "Raining + high winds"},
            {"value": 6, "label": "Snowing + high winds"},
            {"value": 7, "label": "Fog or mist"},
            {"value": 8, "label": "Other"},
            {"value": 9, "label": "Unknown"},
        ],
    },
    {
        "name": "road_surface_conditions",
        "label": "Road Surface Conditions",
        "type": "categorical",
        "options": [
            {"value": 1, "label": "Dry"},
            {"value": 2, "label": "Wet or damp"},
            {"value": 3, "label": "Snow"},
            {"value": 4, "label": "Frost or ice"},
            {"value": 5, "label": "Flood over 3cm deep"},
            {"value": 6, "label": "Oil or diesel"},
            {"value": 7, "label": "Mud"},
            {"value": 9, "label": "Unknown"},
        ],
    },
    {
        "name": "road_type",
        "label": "Road Type",
        "type": "categorical",
        "options": [
            {"value": 1, "label": "Roundabout"},
            {"value": 2, "label": "One way street"},
            {"value": 3, "label": "Dual carriageway"},
            {"value": 6, "label": "Single carriageway"},
            {"value": 7, "label": "Slip road"},
            {"value": 9, "label": "Unknown"},
            {"value": 12, "label": "One way street / Slip road"},
        ],
    },
    {
        "name": "junction_detail_historic",
        "label": "Junction Detail",
        "type": "categorical",
        "options": [
            {"value": 0, "label": "Not at junction or within 20 metres"},
            {"value": 1, "label": "Roundabout"},
            {"value": 2, "label": "Mini-roundabout"},
            {"value": 3, "label": "T, Y or staggered junction"},
            {"value": 5, "label": "Slip road"},
            {"value": 6, "label": "Crossroads"},
            {"value": 7, "label": "More than 4 arms (not roundabout)"},
            {"value": 8, "label": "Private drive or entrance"},
            {"value": 9, "label": "Other junction"},
            {"value": 99, "label": "Unknown"},
        ],
    },
    {
        "name": "junction_control",
        "label": "Junction Control",
        "type": "categorical",
        "options": [
            {"value": -1, "label": "Not at junction (N/A)"},
            {"value": 0, "label": "Not at junction or within 20 metres"},
            {"value": 1, "label": "Authorised person"},
            {"value": 2, "label": "Auto traffic signal"},
            {"value": 3, "label": "Stop sign"},
            {"value": 4, "label": "Give way or uncontrolled"},
            {"value": 9, "label": "Unknown"},
        ],
    },
    {
        "name": "light_conditions",
        "label": "Lighting Conditions",
        "type": "categorical",
        "options": [
            {"value": 1, "label": "Daylight"},
            {"value": 4, "label": "Darkness - lights lit"},
            {"value": 5, "label": "Darkness - lights unlit"},
            {"value": 6, "label": "Darkness - no lighting"},
            {"value": 7, "label": "Darkness - lighting unknown"},
        ],
    },
    {
        "name": "speed_limit",
        "label": "Speed Limit (mph)",
        "type": "discrete_numeric",
        "unit": "mph",
        "allowed_values": [20, 30, 40, 50, 60, 70],
    },
    {
        "name": "urban_or_rural_area",
        "label": "Area Type",
        "type": "categorical",
        "options": [
            {"value": 1, "label": "Urban"},
            {"value": 2, "label": "Rural"},
            {"value": 3, "label": "Unallocated / Unknown"},
        ],
    },
]
