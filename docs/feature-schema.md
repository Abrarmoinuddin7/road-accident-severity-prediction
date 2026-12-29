# Approved Feature Schema Specification

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 2 — Approved Feature Schema (Step 7F)  
**Pilot Region (Hospital Mapping Only):** Hyderabad, Telangana, India  
**Status:** Approved for Phase 3 Preprocessing & Modeling *(No preprocessing code or model training executed yet)*

> **Related Documents:**  
> [Requirements](./requirements.md) · [ML Workflow](./ml-workflow.md) · [Database Design](./database-design.md) · [API Design](./api-design.md) · [System Architecture](./system-architecture.md) · [Risks & Limitations](./risks-and-limitations.md) · [Development Roadmap](./development-roadmap.md)

---

## 1. Document Metadata & Dataset Identity

| Field | Verified Value |
| :--- | :--- |
| **Approved Dataset (`OD-01`)** | `data/raw/dft-road-casualty-statistics-collision-2022.csv` *(preserved unmodified)* |
| **Official Source** | UK Department for Transport (DfT) STATS19 — *Road Safety Data – Collisions – 2022* |
| **Official Source Page** | https://www.gov.uk/government/statistical-data-sets/road-safety-open-data |
| **Direct CSV URL** | https://data.dft.gov.uk/road-accidents-safety-data/dft-road-casualty-statistics-collision-2022.csv |
| **Official Codebook Reference** | `dft-road-casualty-statistics-road-safety-open-dataset-data-guide-2025.xlsx` (`2024_code_list` & `2011_to_2024_conversion` sheets) |
| **Licence** | **Open Government Licence (OGL) v3.0** |
| **Required Attribution** | *"Contains public sector information licensed under the Open Government Licence v3.0."* |
| **File Size** | `20,116,923` bytes (`19.18 MiB` / `20.1 MB`) |
| **SHA-256** | `B0A704F7826F53774472254CF0DD5C0D2EC3FEF006622A10A2A15F31571D4E7A` |
| **Dimensions** | `106,004` unique collision rows × `44` columns (`0` exact duplicates, `0` duplicate `collision_index`) |
| **Date Range** | `2022-01-01` to `2022-12-31` (`0` parse failures) |
| **Geographic Scope** | **Great Britain** (England, Scotland, Wales) — public roads only |
| **Incident Scope** | Police-reported **personal-injury collisions** only (no property-damage-only / "No Injury" class) |
| **Preserved Indian Dataset Evidence** | `data/raw/ETP_4_New_Data_Accidents.csv` (Zenodo DOI `10.5281/zenodo.16946653`, CC BY 4.0) retained unmodified as documented audit evidence explaining why the approved fallback policy was invoked |

> **IMPORTANT GEOGRAPHIC & VALIDATION WARNING:**  
> This dataset represents **police-reported personal-injury collisions on public roads in Great Britain**, NOT Indian or Hyderabad crash data. Differences in road design, climate (e.g., snow/frost/ice), driving laws, and vehicle mix (far fewer motorized two-wheelers and auto-rickshaws than Hyderabad) mean the trained model **must NOT be presented as validated for India or Hyderabad**. Curated **Hyderabad hospital recommendations and Leaflet mapping remain a separate India-focused feature**.

### Approved Target Variable (`OD-10`)

- **Column:** `collision_severity` (collision-level — worst injury sustained in the collision)
- **Missing values:** `0` (`0.00%`)
- **Merging policy:** **No class merging** (exact native 3-class schema)

| Code | Label | Count | Percentage | Official Meaning |
| :---: | :--- | ---: | ---: | :--- |
| `1` | **`Fatal`** | `1,602` | `1.51%` | Death immediately or within 30 days due to collision injuries |
| `2` | **`Serious`** | `23,333` | `22.01%` | Serious injury (e.g., fractures, internal injury, hospitalisation) |
| `3` | **`Slight`** | `81,069` | `76.48%` | Minor injury not requiring hospital admission |
| **Total** | — | **`106,004`** | **`100.00%`** | — |

---

## 2. Approved Core Feature Schema (12 Inputs)

All 12 core inputs are available **before or at the time of a collision**, carry verified official DfT definitions, and can be entered cleanly through the public prediction workspace. *(Note: `day_of_week` and `is_weekend` should be derived automatically from the user's selected date so inputs stay mutually consistent; see Section 7.)*

| # | Feature Name | Source Column / Derivation | Type | Official Meaning & Category Codes | Missing / Unknown Handling (2022 CSV) | User-Facing Label & Input Type | Validation Rules | Geographic / Domain Limitation |
| :-: | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **`month`** | Derived from `date` (`DD/MM/YYYY` → `.month`) | Ordinal / cyclical numeric (`1–12`) | Calendar month of collision (`1 = January` … `12 = December`). `7,678–9,592` rows/month. | `0` missing (`0` parse errors). | **Month** *(auto-derived from Date Picker)* | Integer `1–12` | UK seasonal climate patterns (winter frost/snow) differ from Hyderabad monsoon/summer seasons. |
| 2 | **`is_weekend`** | Derived from `date` (`dayofweek in {Sat, Sun}`) | Binary (`0`/`1`) | `1 = Weekend` (Saturday/Sunday: `27,010` / `25.48%`); `0 = Weekday` (Mon–Fri: `78,994` / `74.52%`). | `0` missing. | **Weekend** *(auto-derived from Date Picker)* | Boolean / `{0, 1}` | UK weekend travel/commute profile differs from India (e.g., 6-day workweeks in parts of India). |
| 3 | **`day_of_week`** | `day_of_week` *(verified `0` mismatches vs. `date`)* | Categorical (`1–7`) | `1 = Sunday`, `2 = Monday`, `3 = Tuesday`, `4 = Wednesday`, `5 = Thursday`, `6 = Friday`, `7 = Saturday`. | `0` missing. | **Day of Week** *(auto-derived from Date Picker)* | Integer in `{1..7}`; must match selected `date` | UK weekday traffic peaks may differ slightly from Hyderabad. |
| 4 | **`hour`** | Derived from `time` (`HH:MM` → `.hour`) | Numeric / cyclical (`0–23`; test `sin`/`cos` in Phase 3) | Hour of day (`0` = 00:00–00:59 … `23` = 23:00–23:59). `1,440` unique minutes present. | `0` missing (`0` parse errors). | **Time / Hour of Day** *(Time Picker)* | Integer `0–23` | Daylight sunset hours shift across UK latitudes compared with Hyderabad. |
| 5 | **`weather_conditions`** | `weather_conditions` | Categorical | `1 = Fine no high winds`, `2 = Raining no high winds`, `3 = Snowing no high winds`, `4 = Fine + high winds`, `5 = Raining + high winds`, `6 = Snowing + high winds`, `7 = Fog or mist`, `8 = Other`, `9 = Unknown`, `-1 = Data missing or out of range`. | `0` NaN, `0` `-1`, `2,955` (`2.79%`) code `9`. Map `9` & `-1` → explicit `"Unknown"` category (never impute as `Fine`). | **Weather Conditions** *(Dropdown)* | Must be valid code in `{1..9}` (sentinels mapped to `"Unknown"`) | UK includes snow/high-wind categories rarely applicable to Hyderabad (and omits extreme heat/monsoon cloudburst labels). |
| 6 | **`road_surface_conditions`** | `road_surface_conditions` | Categorical | `1 = Dry`, `2 = Wet or damp`, `3 = Snow`, `4 = Frost or ice`, `5 = Flood over 3cm deep`, `6 = Oil or diesel`, `7 = Mud`, `9 = Unknown (self reported)`, `-1 = Data missing or out of range`. | `0` NaN, `694` (`0.65%`) `-1`, `1,068` (`1.01%`) code `9`. Map `-1` & `9` → explicit `"Unknown"` category. | **Road Surface Condition** *(Dropdown)* | Must be valid code in `{1..7, 9}` | Snow/frost/ice rows reflect UK winter conditions absent in Hyderabad. |
| 7 | **`road_type`** | `road_type` | Categorical | `1 = Roundabout`, `2 = One way street`, `3 = Dual carriageway`, `6 = Single carriageway`, `7 = Slip road`, `9 = Unknown`, `12 = One way street/Slip road`, `-1 = Data missing or out of range`. | `0` NaN, `0` `-1`, `2,755` (`2.60%`) code `9`. Map `9` & `-1` → `"Unknown"`. | **Road Type** *(Dropdown with plain-language tooltip)* | Must be valid code in `{1, 2, 3, 6, 7, 9, 12}` | UK terminology (*Dual/Single carriageway*, *Slip road*) differs from Indian terms (*Divided highway*, *Service/ramp road*). |
| 8 | **`junction_detail_historic`** | `junction_detail_historic` *(see Section 5)* | Categorical | `0 = Not at junction or within 20 metres`, `1 = Roundabout`, `2 = Mini-roundabout`, `3 = T, Y or staggered junction`, `5 = Slip road`, `6 = Crossroads`, `7 = Junction - more than 4 arms (not roundabout)`, `8 = Private drive or entrance`, `9 = Other junction`, `99 = Unknown (self rep only)`. | `0` NaN, `0` `-1`, `1,817` (`1.71%`) code `99`. Map `99` → `"Unknown"`. | **Junction Detail** *(Dropdown)* | Must be valid code in `{0, 1, 2, 3, 5, 6, 7, 8, 9, 99}` | UK roundabout/junction design and priority rules differ from Hyderabad intersections. |
| 9 | **`junction_control`** | `junction_control` | Categorical | `0 = Not at junction or within 20 metres`, `1 = Authorised person`, `2 = Auto traffic signal`, `3 = Stop sign`, `4 = Give way or uncontrolled`, `9 = Unknown (self reported)`, `-1 = Data missing or out of range / N/A`. | `0` NaN, `44,977` (`42.43%`) `-1` — **`44,278` (`98.45%`) are non-junction rows (`junction_detail_historic == 0`)**. Map `-1` when `junction_detail_historic == 0` → `"Not at junction (N/A)"`; map remaining `699` `-1` rows and `1,662` (`1.57%`) code-`9` rows → `"Unknown"`. | **Junction Control** *(Dropdown; auto-set & disabled to N/A when Junction Detail = Not at junction)* | Valid code in `{0, 1, 2, 3, 4, 9}`; must align with `junction_detail_historic` | UK "Give way" compliance differs from mixed Indian urban junction enforcement. |
| 10 | **`light_conditions`** | `light_conditions` | Categorical | `1 = Daylight`, `4 = Darkness - lights lit`, `5 = Darkness - lights unlit`, `6 = Darkness - no lighting`, `7 = Darkness - lighting unknown`, `-1 = Data missing or out of range`. | `0` NaN, `1` (`0.00%`) `-1`, `1,710` (`1.61%`) code `7`. Map `-1` & `7` → `"Unknown"`. | **Lighting Conditions** *(Dropdown)* | Must be valid code in `{1, 4, 5, 6, 7}` | Street-lighting standards and glare patterns differ between GB and India. |
| 11 | **`speed_limit`** | `speed_limit` | Numeric (ordinal discrete, **mph**) | Valid UK public highway limits: `20`, `30`, `40`, `50`, `60`, `70` **mph**. Distribution: `20`: `15.52%`, `30`: `54.08%`, `40`: `8.64%`, `50`: `4.29%`, `60`: `11.89%`, `70`: `5.58%`. | `0` missing, `0` `-1`, no invalid/negative values. | **Speed Limit (mph)** *(Select dropdown displaying mph clearly, optional approximate km/h hint in label)* | Must be one of `{20, 30, 40, 50, 60, 70}` (units strictly **mph**, never silently accept km/h as mph!) | Legal speed limits in UK are posted in **mph**, whereas India uses **km/h**. |
| 12 | **`urban_or_rural_area`** | `urban_or_rural_area` | Categorical | `1 = Urban` (`71,763` / `67.70%`), `2 = Rural` (`34,219` / `32.28%`), `3 = Unallocated` (`22` / `0.02%`), `-1 = Data missing`. | `0` NaN, `0` `-1`, `22` (`0.02%`) code `3` (same 22 rows missing coordinates). Map `3` → `"Unknown"` (or document dropping those 22 rows in Phase 3). | **Area Type (Urban / Rural)** *(Radio / Dropdown)* | Must be in `{1, 2, 3}` | UK urban/rural density definitions differ from Indian metro vs. peri-urban zones. |

---

## 3. Optional Ablation Features (Phase 3 Experiments Only)

These two features are **NOT exposed on the public prediction form yet**. They may be evaluated in **separate Phase 3 ablation experiments** against the 12-feature core baseline to check whether they meaningfully improve Macro F1 / Fatal & Serious recall without hurting usability:

| Feature Name | Official Codes & Distribution (2022 CSV) | Missing / Unknown Handling | Why Optional (Not Core Yet) |
| :--- | :--- | :--- | :--- |
| **`first_road_class`** | `1 = Motorway` (`2.96%`), `2 = A(M)` (`0.28%`), `3 = A` (`44.28%`), `4 = B` (`12.33%`), `5 = C` (`4.37%`), `6 = Unclassified` (`35.78%`), `-1 = missing` (`0%`). | `0` missing. | UK road hierarchy (*Motorway/A(M)/A/B/C*) is region-specific and overlaps partially with `speed_limit` and `road_type`. |
| **`pedestrian_crossing`** *(2024 consolidated)* | `0 = No physical crossing facility within 50m` (`80,150` / `75.61%`), `11 = School crossing patrol` (`0.46%`), `12 = Other authorised person` (`1.31%`), `13 = Zebra crossing` (`4.06%`), `14 = Pedestrian light crossing (pelican/puffin/toucan)` (`5.58%`), `15 = Pedestrian phase at traffic signal` (`7.36%`), `16 = Footbridge or subway` (`0.25%`), `17 = Central refuge - no other controls` (`2.43%`), `99 = unknown` (`2.30%`), `-1 = missing` (`0.65%`). | Map `-1` & `99` → `"Unknown"`. | Dominated by `0` (`75.6%`) and includes UK-specific terms (*pelican/puffin/toucan*); evaluate whether it adds real predictive lift. |

> **Initial Decision on `second_road_class`:** Kept **excluded initially** — largely redundant with `junction_detail_historic` (`0` = not at junction) and adds UK-specific road class complexity (`A(M)/B/C`).

---

## 4. Excluded Features & Mandatory Leakage List

| Column(s) | Category | Reason for Exclusion |
| :--- | :--- | :--- |
| **`collision_severity`** | Target (`y`) | This is the label being predicted — never an input feature. |
| **`number_of_casualties`** | Post-collision / leakage | Directly counts crash injuries (`min=1`) — unknown before the crash and leaks severity. |
| **`enhanced_severity_collision`** | Target-derived / leakage | Alternative DfT severity classification (`47.43%` `-1` where `collision_injury_based == 0`). Severe direct leakage. |
| **`collision_injury_based`** | Post-collision / admin | Flags whether police force used injury-based severity reporting (`0`/`1`). Administrative post-event metadata. |
| **`collision_adjusted_severity_serious`** | Target-derived / leakage | DfT post-hoc adjusted Serious probability weight (`0.0–1.0`). Severe direct leakage. |
| **`collision_adjusted_severity_slight`** | Target-derived / leakage | DfT post-hoc adjusted Slight probability weight (`0.0–1.0`). Severe direct leakage. |
| **`did_police_officer_attend_scene_of_accident`** | Post-collision / leakage | Emergency response outcome (far more likely to attend Fatal/Serious crashes). Severe target leakage. |
| **`number_of_vehicles`** | Borderline / post-event | Known only at/after crash occurrence (reporting time), not strictly pre-event. Excluded from core pre-event baseline. |
| **`junction_detail`** | Superseded (2022 spec) | Collapses `10,859` real Roundabout / Mini-roundabout / Slip-road rows into `0` (see Section 5). Use `junction_detail_historic`. |
| **`carriageway_hazards`** | Excluded (sparse / redundant) | Absorbs `special_conditions_at_site` + `carriageway_hazards_historic`; `94.00%` of rows are `0 = None` (only `~4.06%` report an actual hazard). Excluded from baseline. |
| **`special_conditions_at_site`** | Redundant / superseded | Fully subsumed into `carriageway_hazards` in the 2024 conversion (e.g., `Roadworks`: `1,225` rows match `carriageway_hazards == 13` 100%). |
| **`carriageway_hazards_historic`** | Redundant / superseded | Fully subsumed into `carriageway_hazards` in the 2024 conversion. |
| **`pedestrian_crossing_human_control_historic`** | Redundant / superseded | Fully subsumed into `pedestrian_crossing` (`1→11`, `2→12`). |
| **`pedestrian_crossing_physical_facilities_historic`** | Redundant / superseded | Fully subsumed into `pedestrian_crossing` (`1→13`, `4→14`, `5→15`, `7→16`, `8→17`). |
| **`second_road_class`** | Excluded initially | Redundant with `junction_detail_historic` + UK-specific class names. |
| **`collision_index`, `collision_ref_no`** | Identifiers | Unique per-row IDs (`106,004` unique); zero generalizable predictive signal. |
| **`collision_year`** | Constant | All rows equal `2022` (zero variance). |
| **`local_authority_district`** | Deprecated | `100.00%` `-1` (replaced by ONS district codes). |
| **`police_force`, `local_authority_ons_district`, `local_authority_highway`, `local_authority_highway_current`, `lsoa_of_accident_location`, `first_road_number`, `second_road_number`, `trunk_road_flag`** | UK-specific admin / high-cardinality IDs | Meaningless or unavailable to Hyderabad/public users and risk overfitting to specific UK police jurisdictions or road numbers. |
| **`latitude`, `longitude`, `location_easting_osgr`, `location_northing_osgr`** | UK-only coordinates | Great Britain bounds (`lat 49.91–60.44`, `lon -7.35–1.76`). **MUST NEVER be fed from Hyderabad map clicks (`lat ~17.4`, `lon ~78.5`) into the UK-trained model.** Retain only for historical STATS19 dataset EDA. |

---

## 5. Junction Conversion Findings (`2011_to_2024_conversion`)

The downloaded 2022 CSV has already been migrated by DfT to the **2024 STATS19 specification** while preserving legacy `*_historic` columns alongside. Inspection of the official `2011_to_2024_conversion` sheet and cross-tabulation against all `106,004` rows revealed:

| `junction_detail_historic` (2011 Code) | 2022 Row Count | Official 2024 Target (`junction_detail`) | Observed 2022 CSV Value |
| :--- | ---: | :--- | :---: |
| `0` — Not at junction or within 20m | `44,280` | `0` — Not at or within 20m of junction | `0` |
| **`1` — Roundabout** | **`8,121`** | **`0` — Not at or within 20m of junction** | **`0` *(collapsed!)*** |
| **`2` — Mini-roundabout** | **`1,562`** | **`0` — Not at or within 20m of junction** | **`0` *(collapsed!)*** |
| `3` — T, Y or staggered junction | `29,657` | `13` — T or staggered junction | `13` |
| **`5` — Slip road** | **`1,176`** | **`0` — Not at or within 20m of junction** | **`0` *(collapsed!)*** |
| `6` — Crossroads | `9,743` | `16` — Crossroads | `16` |
| `7` — More than 4 arms (not roundabout) | `1,630` | `17` — More than 4 arms (not roundabout) | `17` |
| `8` — Private drive or entrance | `2,275` | `18` — Using private drive or entrance | `18` |
| `9` — Other junction | `5,743` | `19` — Other junction | `19` |
| `99` — Unknown (self rep only) | `1,817` | `99` *(per conversion sheet)* | **`-1` *(sheet discrepancy!)*** |

**Why `junction_detail_historic` is preferred for this 2022 dataset:**
1. Preserves **`10,859` real junction collisions** (`8,121` Roundabout + `1,562` Mini-roundabout + `1,176` Slip road) that `junction_detail` collapses into `"Not at junction"`.
2. Keeps clean consistency with `junction_control`: `44,278` of `44,280` rows with `junction_detail_historic == 0` have `junction_control == -1` (vs. `10,742` `junction_control != -1` rows incorrectly appearing under `junction_detail == 0`).
3. Avoids the undocumented `99 → -1` conversion mismatch.

*(Note: Raw CSV `dft-road-casualty-statistics-collision-2022.csv` is never modified; selection happens inside the Phase 3 preprocessing pipeline. If a future native 2024+ CSV without `*_historic` is ever adopted, re-evaluate schema mapping at that time.)*

---

## 6. Preprocessing & Splitting Rules (Phase 3 Design — No Code Yet)

1. **Raw File Immutability:** Always read from `data/raw/dft-road-casualty-statistics-collision-2022.csv` read-only; never alter the raw CSV.
2. **Leakage & Duplicate Verification:** Confirm `0` duplicate `collision_index` rows and assert that **none** of the Section 4 excluded/leakage columns enter feature matrix `X`.
3. **Date/Time Derivation:** Parse `date` (`%d/%m/%Y`) → derive `month` (`1–12`) and `is_weekend` (`0`/`1`); verify `day_of_week` matches `date` (`0` mismatches); parse `time` (`%H:%M`) → derive `hour` (`0–23`, optionally test `sin`/`cos` cyclical encoding inside the pipeline). Drop raw `date` and `time` strings afterward.
4. **Sentinel & Unknown Handling:** Map DfT sentinel codes (`-1`, `9`, `99`, and `light_conditions == 7`, `urban_or_rural_area == 3`) explicitly to `"Unknown"` (except `junction_control == -1` when `junction_detail_historic == 0`, which maps cleanly to `"Not at junction (N/A)"`). Never silently impute `"Unknown"` weather/surface/light as `"Fine"`/`"Dry"`/`"Daylight"`.
5. **Stratified 70 / 15 / 15 Split FIRST:** Split into `70%` Train / `15%` Validation / `15%` Test using a fixed `random_seed` stratified on `collision_severity` (preserving `1.51%` Fatal across all splits: ~`1,121` train / ~`240` val / ~`240` test Fatal collisions).
6. **Train-Only Fitting (Zero Val/Test Leakage):** Fit all imputers, `OneHotEncoder(handle_unknown='ignore')`, and scalers (`StandardScaler` for KNN / Keras MLP) **strictly on the Train split** inside a Scikit-learn `Pipeline` / `ColumnTransformer`. Call `.transform()` only on Validation and Test splits.
7. **Train-Only Class Balancing:** Apply `class_weight='balanced'` (or `sample_weight` for AdaBoost) on the **training split only**. Any optional resampling (e.g., `SMOTE-NC` comparison) must never touch Validation or Test splits.
8. **Evaluation Discipline:** Report **Macro F1** (primary ranking metric), **per-class Precision/Recall/F1** (special focus on **`Fatal` and `Serious` recall**), full `3×3` **Confusion Matrix**, Weighted F1, ROC-AUC (OvR), and runtime. **Never** rely on raw Accuracy alone (~`76.48%` majority baseline).
9. **Persistence & Schema Sync:** Serialize fitted preprocessor together with each trained model artifact and export the exact 12-feature metadata for `GET /api/v1/predictions/form-schema`.

---

## 7. Prediction Form Rules (UI & API Contract Alignment)

1. **Strict 12-Core-Feature Match:** The user prediction form must render **only** the approved active model's verified 12 core features (Section 2). Optional ablation features (`first_road_class`, `pedestrian_crossing`) remain hidden unless explicitly promoted after Phase 3 testing.
2. **Consistent Date/Time Derivation:** Let users pick a **date** and **time** (or clear month/day/hour controls); derive `month`, `day_of_week`, and `is_weekend` automatically from `date`, and derive `hour` automatically from `time` so conflicting combinations cannot be submitted.
3. **Conditional Junction Control:** When `junction_detail_historic` is set to *Not at junction (within 20m)*, automatically set and lock `junction_control` to *Not at junction (N/A)*.
4. **Explicit `mph` Units:** Display `speed_limit` explicitly in **mph** (valid options: `20, 30, 40, 50, 60, 70 mph`), optionally showing an approximate km/h reference label (e.g., *"30 mph (~48 km/h)"*) while sending the exact UK mph value to the model.
5. **Visible UK Dataset Disclaimers:** Every prediction screen, explanation panel, and PDF report must clearly disclose that predictions come from a model trained on **Great Britain (UK DfT STATS19 2022)** police-reported personal-injury collisions and are **not validated for Hyderabad or India**.
6. **Separation of Hyderabad Coordinates:** Accident **latitude/longitude** picked on the Leaflet map are used **exclusively** for **Hyderabad hospital distance calculation (Haversine)** and bounding-box checks (`OD-08`) — **never** passed as features into the UK-trained ML/DL model.
