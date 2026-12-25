# Database Design (PostgreSQL)

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 1 — Planning & Documentation  
**Database Engine:** PostgreSQL  
**Status:** Logical Schema Specification (No SQL scripts executed or created in Phase 1)

> **Related Documents:**  
> [Requirements](./requirements.md) · [System Architecture](./system-architecture.md) · [ML Workflow](./ml-workflow.md) · [API Design](./api-design.md) · [Risks & Limitations](./risks-and-limitations.md)

---

## 1. Why PostgreSQL? (Beginner Explanation)

This project handles **connected, structured data**:
- A **User** makes many **Predictions**.
- A **Prediction** uses one specific **Model Run** (which came from one **Dataset**).
- A **Prediction** links to several recommended **Hospitals** along with the calculated distance for each.
- An **Admin** generates **Audit Logs** whenever datasets, hospitals, or active models change.

**PostgreSQL** is a relational database that enforces these connections using **Primary Keys** (unique IDs) and **Foreign Keys** (verified references between tables). It also supports **`JSONB`** columns—perfect for storing flexible payloads like raw prediction inputs, SHAP contribution maps, and confusion matrices without creating dozens of rigid extra columns whenever a dataset's features change.

---

## 2. File Storage vs. Database Storage Strategy

| Data Type | Where It Lives | Why |
| :--- | :--- | :--- |
| Users, roles, predictions, hospitals, recommendations, audit logs | **PostgreSQL tables** | Fast querying, filtering, joins, integrity checks, and analytics |
| Uploaded raw accident CSV datasets | **Local storage folder** (path saved in `datasets.file_path`) | Raw datasets can contain tens or hundreds of thousands of rows; keeping CSVs on disk avoids bloating the database and lets Pandas read them directly |
| Preprocessed datasets / trained model artifacts (`.joblib`, `.keras`, SHAP explainers) | **Local storage folder** (path saved in `model_runs.artifact_path`) | Binary ML/DL files belong on disk, versioned by `model_runs.id` |
| Generated PDF/CSV report files | **Generated and streamed on demand** (`OD-09`; metadata logged in `reports`, no permanent file cache required) | Saves disk space, avoids stale files, and keeps report history auditable |

---

## 3. Entity-Relationship Diagram (ERD)

```mermaid
erDiagram
    USERS ||--o{ DATASETS : "uploads (admin)"
    USERS ||--o{ MODEL_RUNS : "triggers (admin)"
    USERS ||--o{ PREDICTIONS : "creates"
    USERS ||--o{ REPORTS : "generates"
    USERS ||--o{ AUDIT_LOGS : "performs (admin)"
    USERS ||--o{ HOSPITALS : "imports/updates (admin)"

    DATASETS ||--o{ MODEL_RUNS : "trains"
    MODEL_RUNS ||--o{ PREDICTIONS : "produces"

    PREDICTIONS ||--o{ PREDICTION_HOSPITAL_RECOMMENDATIONS : "has"
    HOSPITALS ||--o{ PREDICTION_HOSPITAL_RECOMMENDATIONS : "recommended_in"

    USERS {
        uuid id PK
        varchar full_name
        varchar email UK
        varchar password_hash
        varchar role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    DATASETS {
        uuid id PK
        varchar name
        text description
        varchar source_region
        varchar original_filename
        varchar stored_file_path
        bigint file_size_bytes
        integer row_count
        integer column_count
        jsonb schema_summary
        jsonb column_mapping
        jsonb severity_mapping
        varchar status
        boolean is_active
        uuid uploaded_by FK
        timestamptz created_at
    }

    MODEL_RUNS {
        uuid id PK
        uuid dataset_id FK
        varchar training_batch_id
        varchar model_name
        varchar model_family
        varchar version_label
        varchar status
        integer random_seed
        jsonb hyperparameters
        jsonb preprocessing_config
        jsonb evaluation_metrics
        jsonb confusion_matrix
        jsonb global_feature_importance
        real training_duration_sec
        varchar artifact_path
        varchar preprocessor_path
        boolean is_active_model
        text error_message
        uuid trained_by FK
        timestamptz created_at
        timestamptz completed_at
    }

    PREDICTIONS {
        uuid id PK
        uuid user_id FK
        uuid model_run_id FK
        jsonb input_features
        double_precision latitude
        double_precision longitude
        varchar location_label
        varchar predicted_severity
        jsonb class_probabilities
        jsonb explanation_payload
        text explanation_summary
        boolean within_pilot_bounds
        timestamptz created_at
    }

    HOSPITALS {
        uuid id PK
        varchar name
        varchar hospital_type
        text address
        varchar locality
        varchar city
        varchar state
        varchar pincode
        double_precision latitude
        double_precision longitude
        varchar phone
        boolean has_emergency_flag
        boolean has_trauma_flag
        varchar data_source
        date last_verified_date
        boolean is_active
        uuid updated_by FK
        timestamptz created_at
        timestamptz updated_at
    }

    PREDICTION_HOSPITAL_RECOMMENDATIONS {
        uuid id PK
        uuid prediction_id FK
        uuid hospital_id FK
        integer rank_order
        real distance_km
        varchar distance_method
        real ranking_score
        varchar filter_snapshot
        timestamptz created_at
    }

    REPORTS {
        uuid id PK
        uuid user_id FK
        varchar report_type
        varchar format
        uuid prediction_id FK
        jsonb filter_params
        varchar file_path
        timestamptz created_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid actor_user_id FK
        varchar action_type
        varchar target_entity
        uuid target_id
        jsonb details
        timestamptz created_at
    }
```

---

## 4. Detailed Table Specifications

> **Note:** UUIDs are recommended as primary keys because they are safe to expose in URLs (users cannot easily guess sequential record IDs like `/predictions/1`, `/predictions/2`). All timestamps use `TIMESTAMPTZ` (timezone-aware UTC timestamps) and can be formatted in IST (`Asia/Kolkata`) on the frontend.

### 4.1 `users`
Stores authentication credentials and role assignments for both regular users and administrators.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique user identifier |
| `full_name` | `VARCHAR(120)` | NOT NULL | Display name |
| `email` | `VARCHAR(255)` | UNIQUE, NOT NULL | Login email (normalized lowercase) |
| `password_hash` | `VARCHAR(255)` | NOT NULL | Secure salted hash (`bcrypt` or `Argon2`) — never plaintext |
| `role` | `VARCHAR(20)` | NOT NULL, CHECK (`'user'`, `'admin'`) | Controls RBAC access |
| `is_active` | `BOOLEAN` | NOT NULL, DEFAULT `true` | Allows disabling accounts without breaking history FKs |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Account creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last profile/status update |

**Recommended Indexes:** Unique index on `email`; index on `role`.

---

### 4.2 `datasets`
Tracks uploaded accident CSV datasets, schema diagnostics, and severity label mappings. Raw rows stay in the CSV file on disk.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique dataset identifier |
| `name` | `VARCHAR(150)` | NOT NULL | Friendly admin-supplied dataset name |
| `description` | `TEXT` | NULL | Source notes, citations, license notes |
| `source_region` | `VARCHAR(100)` | NULL | E.g., `"Hyderabad"`, `"India"`, or fallback region |
| `original_filename` | `VARCHAR(255)` | NOT NULL | Original uploaded filename (sanitized for display) |
| `stored_file_path` | `VARCHAR(500)` | NOT NULL | UUID-based local disk path outside public web root |
| `file_size_bytes` | `BIGINT` | NOT NULL | File size for audit and quota checks |
| `row_count` | `INTEGER` | NULL | Row count after inspection |
| `column_count` | `INTEGER` | NULL | Column count after inspection |
| `schema_summary` | `JSONB` | NULL | Column types, missing counts, unique counts, sample preview stats |
| `column_mapping` | `JSONB` | NULL | Mapping from raw CSV headers to canonical model features |
| `severity_mapping` | `JSONB` | NULL | Mapping from raw target values to `Slight`, `Serious`, `Fatal` (or active schema) |
| `status` | `VARCHAR(30)` | NOT NULL | E.g., `'uploaded'`, `'validated'`, `'ready'`, `'error'`, `'archived'` |
| `is_active` | `BOOLEAN` | NOT NULL, DEFAULT `false` | Indicates the currently selected dataset for new training runs |
| `uploaded_by` | `UUID` | FK → `users.id` | Admin who uploaded the dataset |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Upload timestamp |

**Constraints / Business Rules:** Only one dataset should have `is_active = true` at a time (enforced via application transaction or partial unique index).

---

### 4.3 `model_runs`
Stores metadata, configurations, artifact paths, and evaluation outputs for each trained model. One training job triggered by the admin groups all 6 models under a shared `training_batch_id` so they can be compared side-by-side.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique model run identifier |
| `dataset_id` | `UUID` | FK → `datasets.id`, NOT NULL | Dataset version used for training |
| `training_batch_id` | `UUID` | NOT NULL | Groups models trained together in the same experiment/split |
| `model_name` | `VARCHAR(60)` | NOT NULL | `Decision Tree`, `Random Forest`, `AdaBoost`, `KNN`, `Naive Bayes`, `Neural Network (MLP)` |
| `model_family` | `VARCHAR(30)` | NOT NULL | `'sklearn'` or `'tensorflow'` |
| `version_label` | `VARCHAR(50)` | NOT NULL | Human-friendly tag (e.g., `"v1-batch-01"`) |
| `status` | `VARCHAR(25)` | NOT NULL | `'queued'`, `'running'`, `'completed'`, `'failed'` |
| `random_seed` | `INTEGER` | NOT NULL | Seed used for reproducible splitting & training |
| `hyperparameters` | `JSONB` | NULL | Actual parameters used (e.g., tree depth, `n_estimators`, epochs, learning rate) |
| `preprocessing_config` | `JSONB` | NULL | Imputation, encoding, scaling, class-imbalance strategy, train/val/test ratios |
| `evaluation_metrics` | `JSONB` | NULL | Schema only until training runs (`accuracy`, `precision_macro`, `recall_macro`, `f1_macro`, `f1_weighted`, `roc_auc_ovr`) |
| `confusion_matrix` | `JSONB` | NULL | Labels list + 2D matrix array from test set evaluation |
| `global_feature_importance` | `JSONB` | NULL | Feature names & importance scores (where supported) |
| `training_duration_sec` | `REAL` | NULL | Wall-clock seconds taken to train |
| `artifact_path` | `VARCHAR(500)` | NULL | Path to saved model file |
| `preprocessor_path` | `VARCHAR(500)` | NULL | Path to saved fitted preprocessing pipeline |
| `is_active_model` | `BOOLEAN` | NOT NULL, DEFAULT `false` | Marks the single model serving live predictions |
| `error_message` | `TEXT` | NULL | Error summary if `status = 'failed'` |
| `trained_by` | `UUID` | FK → `users.id` | Admin who triggered the run |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Job creation time |
| `completed_at` | `TIMESTAMPTZ` | NULL | Job completion time |

**Business Rule:** Partial unique index ensuring at most **one** row has `is_active_model = true`.

> **Important Note:** No accuracy, precision, recall, F1, or AUC values are populated or assumed during Phase 1. All metric fields start empty (`NULL`) until real experiments run in Phase 3/4.

---

### 4.4 `predictions`
Records each severity prediction made by a logged-in user, along with its explanation and model version for full reproducibility.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique prediction identifier |
| `user_id` | `UUID` | FK → `users.id`, NOT NULL | User who submitted the prediction |
| `model_run_id` | `UUID` | FK → `model_runs.id`, NOT NULL | Exact model version that generated the output |
| `input_features` | `JSONB` | NOT NULL | Submitted feature values matching **only** the verified features supported by the selected dataset and active trained model |
| `latitude` | `DOUBLE PRECISION` | NOT NULL | Accident latitude (WGS84) |
| `longitude` | `DOUBLE PRECISION` | NOT NULL | Accident longitude (WGS84) |
| `location_label` | `VARCHAR(150)` | NULL | Optional Hyderabad locality/landmark entered or selected |
| `predicted_severity` | `VARCHAR(30)` | NOT NULL | Predicted class label (e.g., `Slight`, `Serious`, `Fatal`) |
| `class_probabilities` | `JSONB` | NULL | Probability per class (if supported by model) |
| `explanation_payload` | `JSONB` | NULL | Local SHAP / feature contribution values per feature |
| `explanation_summary` | `TEXT` | NULL | Deterministic plain-language explanation text |
| `within_pilot_bounds` | `BOOLEAN` | NOT NULL | Whether coordinates fall inside the Hyderabad pilot boundary |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Prediction timestamp |

**Recommended Indexes:** `(user_id, created_at DESC)` for fast personal history; `predicted_severity` and `model_run_id` for analytics aggregations.

---

### 4.5 `hospitals`
Stores the **curated static Hyderabad hospital dataset** imported from CSV. **No live bed, ICU, or real-time capacity columns exist** to avoid inventing or implying unavailable real-time data.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique hospital identifier |
| `name` | `VARCHAR(200)` | NOT NULL | Hospital name |
| `hospital_type` | `VARCHAR(60)` | NULL | E.g., Government, Private, Trust *(only if verified)* |
| `address` | `TEXT` | NULL | Street/area address |
| `locality` | `VARCHAR(120)` | NULL | Hyderabad neighborhood/zone |
| `city` | `VARCHAR(80)` | NOT NULL, DEFAULT `'Hyderabad'` | City name |
| `state` | `VARCHAR(80)` | NOT NULL, DEFAULT `'Telangana'` | State name |
| `pincode` | `VARCHAR(15)` | NULL | Postal code (if verified) |
| `latitude` | `DOUBLE PRECISION` | NOT NULL | Verified latitude (CHECK `-90` to `90`) |
| `longitude` | `DOUBLE PRECISION` | NOT NULL | Verified longitude (CHECK `-180` to `180`) |
| `phone` | `VARCHAR(40)` | NULL | Public contact phone (if verified) |
| `has_emergency_flag` | `BOOLEAN` | NULL | Static documented flag (`NULL` if unknown — never assumed `true`) |
| `has_trauma_flag` | `BOOLEAN` | NULL | Static documented flag (`NULL` if unknown — never assumed `true`) |
| `data_source` | `VARCHAR(200)` | NOT NULL | Origin/reference of the static CSV row |
| `last_verified_date` | `DATE` | NULL | Date metadata was manually verified |
| `is_active` | `BOOLEAN` | NOT NULL, DEFAULT `true` | Allows retiring outdated entries without breaking past links |
| `updated_by` | `UUID` | FK → `users.id`, NULL | Admin who imported/updated this record |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Record creation timestamp |
| `updated_at` | `TIMESTAMPTZ` | NOT NULL | Last update timestamp |

> **Beginner Note on `NULL` vs. `false`:** For `has_emergency_flag` and `has_trauma_flag`, `NULL` means *"not yet verified in our source CSV"*, whereas `false` means *"confirmed unavailable."* Keeping this distinction prevents misleading recommendations.

**Recommended Indexes:** `(latitude, longitude)` B-tree index (sufficient for hundreds of Hyderabad pilot records without requiring the PostGIS extension on day one); index on `(is_active, hospital_type)`.  
*(Optional upgrade: PostGIS `geography(Point, 4326)` if scaling to nationwide datasets later.)*

---

### 4.6 `prediction_hospital_recommendations`
Junction table saving the exact ranked list of hospitals shown when a prediction was generated.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique recommendation row identifier |
| `prediction_id` | `UUID` | FK → `predictions.id` ON DELETE CASCADE | Parent prediction |
| `hospital_id` | `UUID` | FK → `hospitals.id` | Recommended hospital |
| `rank_order` | `INTEGER` | NOT NULL | Rank (`1`, `2`, `3`, …) |
| `distance_km` | `REAL` | NOT NULL | Calculated distance in km |
| `distance_method` | `VARCHAR(30)` | NOT NULL | E.g., `'haversine'` |
| `ranking_score` | `REAL` | NULL | Optional combined score if static capability weights are enabled |
| `filter_snapshot` | `VARCHAR(255)` | NULL | Summary of active filters (e.g., max radius) |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | When recommendation was recorded |

**Constraints:** Unique `(prediction_id, rank_order)` and unique `(prediction_id, hospital_id)`.

---

### 4.7 `reports`
Tracks metadata for generated PDF and CSV report exports.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique report record ID |
| `user_id` | `UUID` | FK → `users.id`, NOT NULL | User/admin who requested the export |
| `report_type` | `VARCHAR(40)` | NOT NULL | `'single_prediction'`, `'prediction_history'`, `'model_comparison'`, `'dataset_summary'` |
| `format` | `VARCHAR(10)` | NOT NULL, CHECK (`'pdf'`, `'csv'`) | Export format |
| `prediction_id` | `UUID` | FK → `predictions.id`, NULL | Linked prediction (if single-prediction report) |
| `filter_params` | `JSONB` | NULL | Date range, severity filter, batch ID, etc. |
| `file_path` | `VARCHAR(500)` | NULL | Always `NULL` in MVP because reports are generated and streamed on demand (`OD-09`); reserved if caching is added later |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Export timestamp |

---

### 4.8 `audit_logs`
Append-only log of sensitive or state-changing administrative operations.

| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | PK | Unique log entry ID |
| `actor_user_id` | `UUID` | FK → `users.id`, NULL | Admin who performed the action |
| `action_type` | `VARCHAR(60)` | NOT NULL | E.g., `'DATASET_UPLOAD'`, `'HOSPITAL_CSV_IMPORT'`, `'MODEL_TRAIN_START'`, `'MODEL_ACTIVATE'` |
| `target_entity` | `VARCHAR(50)` | NOT NULL | Affected table/resource name |
| `target_id` | `UUID` | NULL | ID of the affected record |
| `details` | `JSONB` | NULL | Safe metadata summary (no passwords or secrets) |
| `created_at` | `TIMESTAMPTZ` | NOT NULL | Event timestamp |

---

## 5. Normalization & Data Retention Decisions

1. **Normalization (3NF Baseline):** Users, hospitals, model runs, and datasets are stored once and referenced by IDs instead of duplicated inside every prediction row.
2. **Intentional `JSONB` Use:** Input features, SHAP explanations, and evaluation metrics use `JSONB` because column names can differ between Indian datasets and potential fallback datasets.
3. **Referential Safety & Hard Delete Policy (`OD-05` Approved):**
   - User-owned `predictions` support **hard delete**: deleting a prediction removes its dependent `prediction_hospital_recommendations` rows via `ON DELETE CASCADE` and safely sets `reports.prediction_id` to `NULL` via `ON DELETE SET NULL` (keeping report audit history intact without breaking foreign keys).
   - Datasets, hospitals, and model runs referenced by historical predictions should be **archived (`is_active = false`)** rather than hard-deleted so past prediction records stay intact.
4. **Migration Plan:** In Phase 2, schema creation and versioned changes should be managed using a migration tool such as **Alembic** alongside **SQLAlchemy** models.

---

## 6. Approved & Remaining Database Decisions

- **Resolved (`OD-05`):** User-owned `predictions` use **hard delete** with safe FK handling (`ON DELETE CASCADE` on `prediction_hospital_recommendations`, `ON DELETE SET NULL` on `reports.prediction_id`).
- **Resolved (`OD-09`):** Generated PDFs (`ReportLab`) and CSVs are **generated and streamed on demand** (`reports.file_path` stays `NULL` in MVP).
- **Still Open (Dataset / Pilot Related):** Final `column_mapping` / `severity_mapping` JSON contents depend on `OD-01` and `OD-10` once the accident dataset is inspected.
- **Deferred (Not Needed for MVP):** `PostGIS` is not required for the Hyderabad pilot; standard latitude/longitude columns with B-tree indexes are simpler for beginners.
