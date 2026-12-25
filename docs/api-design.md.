# REST API Design Plan

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 1 — Planning & Documentation  
**Backend Framework:** Python + FastAPI  
**Base URL Prefix:** `/api/v1`  
**Status:** Planned Contract Specification (No endpoints implemented in Phase 1)

> **Related Documents:**  
> [Requirements](./requirements.md) · [System Architecture](./system-architecture.md) · [Database Design](./database-design.md) · [ML Workflow](./ml-workflow.md) · [Risks & Limitations](./risks-and-limitations.md)

---

## 1. API Design Principles (Beginner Guide)

A **REST API** lets the React frontend ask the FastAPI backend to perform actions using standard web verbs:
- **`GET`** — Read/retrieve data (does not change database state)
- **`POST`** — Create a record, run a prediction, upload a file, or trigger a job
- **`PATCH` / `PUT`** — Update an existing record
- **`DELETE`** — Delete or archive a record

### Conventions Used Across All Endpoints
- **Versioning:** Every path starts with `/api/v1/` so future breaking changes can safely move to `/api/v2/`.
- **Data Format:** JSON for standard requests and responses; `multipart/form-data` for CSV uploads; binary stream (`application/pdf` or `text/csv`) for report downloads.
- **Authentication:** `Authorization: Bearer <jwt_access_token>` header on all protected routes.
- **Pagination:** List endpoints accept `?page=1&page_size=20` (with a sensible max like `100`) and return pagination metadata.
- **Filtering & Sorting:** Use clear query parameters (e.g., `?severity=Serious&from_date=2026-01-01`).
- **Auto-Generated Docs:** Once implemented in Phase 4, FastAPI automatically provides interactive Swagger UI (`/docs`) and ReDoc (`/redoc`).

---

## 2. Standard Response & Error Formats

> **Illustrative Shapes Only:** All example payloads below show *structure and placeholder values*—not real user data, hospital records, or model accuracy scores.

### 2.1 Standard Error Envelope
Consistent error responses make it much easier for the React frontend to show helpful messages:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Latitude must be between -90 and 90.",
    "details": [
      { "field": "latitude", "issue": "value out of range" }
    ]
  }
}
```

### 2.2 Common HTTP Status Codes

| Status Code | Meaning | Typical Situation |
| :-: | :--- | :--- |
| `200 OK` | Success | Fetching records, login, updating metadata |
| `201 Created` | Created | User signup, new prediction saved, CSV uploaded |
| `202 Accepted` | Background Job Started | Admin triggered async ML/DL training batch |
| `400 Bad Request` | Invalid input/business rule | Malformed CSV, missing column mapping |
| `401 Unauthorized` | Not logged in / invalid token | Missing or expired JWT |
| `403 Forbidden` | Insufficient role | A `user` tries to call an `/admin/*` endpoint |
| `404 Not Found` | Resource missing | Invalid prediction/dataset/hospital ID |
| `409 Conflict` | Duplicate/state conflict | Registering an already-used email |
| `413 Payload Too Large` | File too big | CSV exceeds configured upload size limit |
| `422 Unprocessable Entity` | Schema validation failed | Wrong field type (e.g., text in speed field) |
| `500 Internal Server Error` | Unexpected server fault | Logged server-side; generic message sent to client |
| `503 Service Unavailable` | Active model not ready | User submits prediction before any model is activated |

---

## 3. Endpoint Catalog

Access levels:
- **Public:** No login required
- **User:** Any authenticated `user` or `admin`
- **Admin:** Authenticated `admin` only

### 3.1 System & Public Endpoints

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/health` | Public | Simple health status check (API up, DB reachable, active model loaded flag) |
| `GET` | `/public/overview` | Public | High-level project summary, pilot region metadata, disclaimer text, supported severity labels |
| `GET` | `/public/hospitals/preview` | Public (`OD-03`) | Limited read-only preview of curated static Hyderabad hospital markers for the public landing page map |

### 3.2 Authentication & Profile (`/auth`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `POST` | `/auth/register` | Public | Create a new `user` account (ignores any client-supplied `role` field) |
| `POST` | `/auth/login` | Public | Validate email/password and return JWT access token + basic user info |
| `POST` | `/auth/logout` | User | Confirm logout (client clears token; optional server-side denylist if added later) |
| `GET` | `/auth/me` | User | Return logged-in user's profile and role |
| `PATCH` | `/auth/me` | User | Update editable profile fields (e.g., `full_name`) |

### 3.3 Predictions & Explanations (`/predictions`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/predictions/form-schema` | User | Return **only** the verified feature fields, dropdown choices, and numeric ranges supported by the **selected dataset and active trained model** (prevents assuming unverified weather/speed/traffic fields!) |
| `POST` | `/predictions` | User | Predict severity, compute local SHAP/feature-importance explanation, rank nearby Hyderabad hospitals (distance-first), save to DB, and return full result |
| `GET` | `/predictions` | User | List logged-in user's prediction history (paginated; filter by severity/date) |
| `GET` | `/predictions/{prediction_id}` | User (owner or Admin) | Retrieve full saved prediction, explanation payload, and linked hospital recommendations |
| `DELETE` | `/predictions/{prediction_id}` | User (owner or Admin) | **Hard-delete** user-owned prediction record (`OD-05`), cascading linked recommendations and setting `reports.prediction_id` to `NULL` |

**Example `POST /api/v1/predictions` Request Structure (Illustrative Placeholder Keys Only):**
> **Important:** The keys inside `"features"` below are illustrative examples only. Actual keys must match `GET /predictions/form-schema`—only features verified in the selected dataset and trained model may be requested or sent.

```json
{
  "features": {
    "<verified_feature_1>": "<category_or_numeric_from_form_schema>",
    "<verified_feature_2>": "<category_or_numeric_from_form_schema>"
  },
  "location": {
    "latitude": 17.3850,
    "longitude": 78.4867,
    "location_label": "<optional_hyderabad_area>"
  },
  "hospital_filters": {
    "max_radius_km": 10,
    "hospital_type": null,
    "require_emergency_flag": false,
    "limit": 5
  }
}
```

**Example `POST /api/v1/predictions` Response Structure (Placeholders — No Real Values):**
```json
{
  "id": "<uuid>",
  "created_at": "<iso-8601-timestamp>",
  "model_info": {
    "model_run_id": "<uuid>",
    "model_name": "<active_model_name>",
    "version_label": "<version_label>"
  },
  "prediction": {
    "predicted_severity": "<Slight | Serious | Fatal>",
    "class_probabilities": {
      "Slight": null,
      "Serious": null,
      "Fatal": null
    },
    "within_pilot_bounds": true,
    "bounds_warning": null
  },
  "explanation": {
    "method": "<shap | feature_importance>",
    "summary_text": "<plain-language template summary>",
    "contributions": [
      { "feature": "<feature_name>", "value": "<input_value>", "impact": 0.0 }
    ]
  },
  "recommended_hospitals": [
    {
      "rank_order": 1,
      "hospital_id": "<uuid>",
      "name": "<hospital_name>",
      "distance_km": 0.0,
      "distance_method": "haversine",
      "hospital_type": "<verified_type_or_null>",
      "has_emergency_flag": null,
      "has_trauma_flag": null,
      "latitude": 0.0,
      "longitude": 0.0,
      "last_verified_date": "<yyyy-mm-dd_or_null>"
    }
  ],
  "disclaimer": "Academic decision-support output only. Hospital metadata is static and does not reflect live bed availability."
}
```

### 3.4 Hospital Lookup & Map Endpoints (`/hospitals`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/hospitals` | User | List/search curated active Hyderabad hospitals (filters: `q`, `locality`, `hospital_type`, `emergency_flag`) |
| `GET` | `/hospitals/{hospital_id}` | User | Detailed static metadata and verification source for one hospital |
| `POST` | `/hospitals/recommend` | User | Standalone nearby hospital lookup ranked **distance-first** (`OD-04`, Haversine `km`), with optional filters for radius and **verified** static hospital/emergency/trauma flags (no new ML prediction required) |

### 3.5 Analytics Endpoints (`/analytics`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/analytics/user/summary` | User | Logged-in user's personal severity counts, recent activity trend, and common input patterns (for Plotly) |
| `GET` | `/analytics/admin/overview` | Admin | System-wide usage stats, active dataset/model info, user counts, severity distribution |
| `GET` | `/analytics/admin/dataset/{dataset_id}` | Admin | Dataset EDA summaries (severity breakdown by weather/road/hour, missingness stats, spatial points) for Plotly |
| `GET` | `/analytics/admin/models/comparison` | Admin | Side-by-side metrics, confusion matrices, training times, and global feature importances for a `training_batch_id` |

### 3.6 Report Export Endpoints (`/reports`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `GET` | `/reports` | User | List user's own report generation history (Admins can view all) |
| `POST` | `/reports/prediction/{prediction_id}/pdf` | User (owner or Admin) | Generate and **stream on demand** (`OD-09`) a single-prediction **PDF** report via **ReportLab** (`OD-07`: inputs, prediction, explanation summary, hospitals, disclaimer) |
| `GET` | `/reports/predictions/csv` | User | Generate and **stream on demand** (`OD-09`) the logged-in user's filtered prediction history as **CSV** (with formula-injection protection) |
| `POST` | `/reports/admin/model-comparison/pdf` | Admin | Generate and **stream on demand** a **PDF** comparison report via **ReportLab** for a selected `training_batch_id` |
| `GET` | `/reports/admin/model-comparison/csv` | Admin | Generate and **stream on demand** the model comparison table as **CSV** |
| `GET` | `/reports/admin/dataset/{dataset_id}/summary/csv` | Admin | Generate and **stream on demand** dataset EDA summary statistics as **CSV** |

### 3.7 Admin Dataset Management (`/admin/datasets`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `POST` | `/admin/datasets` | Admin | Upload accident CSV (`multipart/form-data`), validate file, compute schema diagnostics |
| `GET` | `/admin/datasets` | Admin | List uploaded datasets, sizes, statuses, and active indicator |
| `GET` | `/admin/datasets/{dataset_id}` | Admin | Detailed metadata, missing-value report, and schema summary |
| `GET` | `/admin/datasets/{dataset_id}/preview` | Admin | Preview first *N* rows (e.g., 20 rows) safely without loading whole CSV into browser |
| `PATCH` | `/admin/datasets/{dataset_id}/mapping` | Admin | Save confirmed column mapping & severity label mapping (`Slight`, `Serious`, `Fatal`) |
| `POST` | `/admin/datasets/{dataset_id}/validate` | Admin | Run preprocessing readiness check (missing target, class counts, post-accident leakage warnings) |
| `POST` | `/admin/datasets/{dataset_id}/activate` | Admin | Mark dataset as active for upcoming training jobs |
| `DELETE` | `/admin/datasets/{dataset_id}` | Admin | Archive dataset (`status = 'archived'`; blocks deletion if linked to active model) |

### 3.8 Admin Model Training & Lifecycle (`/admin/models`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `POST` | `/admin/models/train` | Admin | Start async training batch for selected dataset (5 Scikit-learn models + Keras MLP or chosen subset) |
| `GET` | `/admin/models/batches/{training_batch_id}/status` | Admin | Poll job status (`queued`, `running`, `completed`, `failed`) per model |
| `GET` | `/admin/models` | Admin | List all trained model runs across batches with status and active flag |
| `GET` | `/admin/models/{model_run_id}` | Admin | Detailed hyperparameters, preprocessing config, evaluation metrics, confusion matrix, global importance |
| `POST` | `/admin/models/{model_run_id}/activate` | Admin | Promote a completed model run to be the single active inference model (writes audit log) |

### 3.9 Admin Hospital Management & Audit Logs (`/admin`)

| Method | Path | Access | Purpose |
| :--- | :--- | :---: | :--- |
| `POST` | `/admin/hospitals/import` | Admin | Upload curated Hyderabad hospitals CSV (supports `?dry_run=true` preview before saving to DB!) |
| `POST` | `/admin/hospitals` | Admin | Manually add a single verified hospital record |
| `PATCH` | `/admin/hospitals/{hospital_id}` | Admin | Edit hospital metadata, verification date, or active status |
| `DELETE` | `/admin/hospitals/{hospital_id}` | Admin | Soft-archive (`is_active = false`) to preserve past prediction recommendation links |
| `GET` | `/admin/audit-logs` | Admin | Paginated, filterable list of admin actions (`action_type`, `actor_user_id`, date range) |

---

## 4. Validation, Upload Limits & Safety Rules

1. **CSV Upload Guards:** Accept `.csv` only; verify UTF-8/standard encoding; enforce configurable max file size (e.g., `25–50 MB` default for local student hardware); sanitize displayed filenames; never trust client paths.
2. **Coordinate Validation:** Require numeric `latitude` (`-90` to `90`) and `longitude` (`-180` to `180`); set `within_pilot_bounds = false` + clear warning when outside Hyderabad pilot area.
3. **CSV Export Safety:** Prefix any user-supplied text cell starting with `=`, `+`, `-`, or `@` with a safe quote (`'`) when generating CSV downloads to prevent Excel formula-injection issues.
4. **Rate Limiting (Recommended for Public Deployment):** Add light rate limits on `/auth/login`, `/auth/register`, and `/predictions` to deter spam/brute-force attempts.
5. **Active Model Sync:** Using `GET /predictions/form-schema` ensures React never sends outdated dropdown options after an admin activates a new model trained on a different dataset.
