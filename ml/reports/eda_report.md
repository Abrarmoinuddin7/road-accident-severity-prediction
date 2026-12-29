# EDA Report — UK DfT STATS19 2022 (Collision-Level)

> **Scope Warning:** Police-reported personal-injury collisions on public roads in **Great Britain** (OGL v3.0). **NOT** validated for India or Hyderabad.

## 1. Dataset Validation
- Rows: **106,004** | Columns: **44**
- Date range: `2022-01-01` to `2022-12-31` (`0` parse errors, `0` `day_of_week` mismatches)
- Exact duplicates: `0` | Duplicate `collision_index`: `0`
- SHA-256: `B0A704F7826F53774472254CF0DD5C0D2EC3FEF006622A10A2A15F31571D4E7A`

## 2. Target Distribution & Class Imbalance (`collision_severity`)
- **Fatal (1):** 1,602 (1.51%)
- **Serious (2):** 23,333 (22.01%)
- **Slight (3):** 81,069 (76.48%)
- Majority-to-minority imbalance ratio (`Slight / Fatal`): **50.6:1**
- Majority-class accuracy baseline: **76.48%** (why accuracy alone MUST NOT be used!).

## 3. Data Quality & Sentinel Handling (12 Core Features)
- `junction_control` has **44,278** non-junction rows (`junction_detail_historic == 0`) mapped cleanly to `Not_At_Junction_NA` instead of missing.
- Unknown/sentinel codes (`-1`, `9`, `99`, `light_conditions=7`, `urban_or_rural_area=3`) preserved as explicit `'Unknown'` categories:
  - `weather_conditions`: 2,955 (2.79%)
  - `road_surface_conditions`: 1,762 (1.66%)
  - `road_type`: 2,755 (2.60%)
  - `junction_detail_historic`: 1,817 (1.71%)
  - `junction_control`: 2,361 (2.23%)
  - `light_conditions`: 1,711 (1.61%)
  - `urban_or_rural_area`: 22 (0.02%)

## 4. Key Feature–Target Relationships
- **Numeric Spearman correlation with severity index** (`0=Fatal`, `1=Serious`, `2=Slight`, so negative = higher severity):
  - `month`: min=1.0, max=12.0, mean=6.571, median=7.0, spearman=-0.0026
  - `is_weekend`: min=0.0, max=1.0, mean=0.255, median=0.0, spearman=-0.0373
  - `hour`: min=0.0, max=23.0, mean=13.715, median=14.0, spearman=-0.0023
  - `speed_limit`: min=20.0, max=70.0, mean=35.968, median=30.0, spearman=-0.0937

- **Categorical Cramér's V association with severity:**
  - `urban_or_rural_area`: **0.0780**
  - `junction_detail_historic`: **0.0760**
  - `junction_control`: **0.0683**
  - `light_conditions`: **0.0658**
  - `road_type`: **0.0624**
  - `weather_conditions`: **0.0396**
  - `road_surface_conditions`: **0.0321**
  - `day_of_week`: **0.0303**

## 5. Generated Charts
- `ml/reports/eda_target_distribution.png`
- `ml/reports/eda_severity_by_speed_and_area.png`
- `ml/reports/eda_severity_by_hour_and_light.png`
- `ml/reports/eda_missingness_and_association.png`
