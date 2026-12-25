# System Architecture

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 1 — Planning & Documentation  
**Pilot Region:** Hyderabad, Telangana, India

> **Related Documents:**  
> [Requirements](./requirements.md) · [Database Design](./database-design.md) · [ML Workflow](./ml-workflow.md) · [API Design](./api-design.md) · [Development Roadmap](./development-roadmap.md) · [Risks & Limitations](./risks-and-limitations.md)

---

## 1. Architectural Overview (Beginner Explanation)

The system follows a **Modular Three-Tier Client-Server Architecture**—a clean, widely taught pattern where each layer has one clear responsibility:

1. **Presentation Layer (Frontend — `React.js + Vite`)**  
   What users see in the browser: the public landing page, login/signup pages, User Dashboard, Admin Dashboard, prediction forms, **Plotly** charts, and **OpenStreetMap + Leaflet** maps.
2. **Application & Intelligence Layer (Backend — `Python + FastAPI`)**  
   The "brain" behind the scenes. It validates requests, checks login roles, runs the **Scikit-learn / TensorFlow** models, computes **SHAP** explanations, calculates distances to nearby hospitals, and generates **PDF/CSV** reports.
3. **Data & Storage Layer (`PostgreSQL` + Local Artifact Folder)**  
   Stores structured records (users, datasets metadata, model runs, predictions, curated hospitals, recommendations, audit logs) in **PostgreSQL**, while large binary files (uploaded raw CSV datasets and trained model artifacts) live in organized local server folders referenced by path in the database.

> **Why keep ML/DL inside FastAPI instead of a separate microservice?**  
> For an academic project, running FastAPI directly with Scikit-learn, TensorFlow, Pandas, NumPy, and SHAP keeps setup simple, avoids managing multiple servers, and reduces debugging complexity—while still keeping the code cleanly separated into internal Python service modules so it *could* be split later if needed.

---

## 2. High-Level Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Presentation Layer (Browser)"]
        UI["React.js + Vite Web App"]
        PUB["Public Landing Page"]
        USR["User Dashboard"]
        ADM["Admin Dashboard"]
        MAP["OpenStreetMap + Leaflet Map"]
        PLT["Plotly Charts"]
        UI --> PUB
        UI --> USR
        UI --> ADM
        USR --> MAP
        USR --> PLT
        ADM --> PLT
    end

    subgraph External["External Map Tiles (Read-Only)"]
        OSM["OpenStreetMap Tile Server"]
    end

    subgraph Server["Application Layer (Python + FastAPI)"]
        API["FastAPI REST Layer (/api/v1)"]
        AUTH["Auth & RBAC Middleware (JWT)"]
        PRED["Prediction Service"]
        XAI["Explainability Service (SHAP / Feature Importance)"]
        HOSP["Hospital Recommendation Service (Haversine)"]
        DATA["Dataset Manager & Validation Service"]
        TRAIN["ML/DL Training & Evaluation Service"]
        RPT["Report Generator (PDF / CSV)"]
        ANLY["Analytics Aggregation Service"]

        API --> AUTH
        AUTH --> PRED
        AUTH --> HOSP
        AUTH --> DATA
        AUTH --> TRAIN
        AUTH --> RPT
        AUTH --> ANLY
        PRED --> XAI
        PRED --> HOSP
    end

    subgraph Storage["Data & Artifact Layer"]
        DB["PostgreSQL Database"]
        FILES["Local File Storage (CSVs, Model Artifacts, Temp Reports)"]
    end

    UI -- "HTTPS / JSON (Bearer JWT)" --> API
    MAP -- "Map Tiles Only" --> OSM
    PRED --> FILES
    TRAIN --> FILES
    DATA --> FILES
    RPT --> FILES
    DATA --> DB
    TRAIN --> DB
    PRED --> DB
    HOSP --> DB
    AUTH --> DB
    ANLY --> DB
    RPT --> DB
```

---

## 3. Core Request Flows

### 3.1 User Prediction + Explanation + Hospital Recommendation Flow

```mermaid
sequenceDiagram
    actor User as Registered User
    participant FE as React.js + Leaflet
    participant API as FastAPI Backend
    participant ML as Active ML/DL Model + SHAP
    participant HR as Hospital Recommender
    participant DB as PostgreSQL

    User->>FE: Fill conditions + pick accident location on map
    FE->>API: POST /api/v1/predictions (JWT + inputs)
    API->>API: Validate JWT, role & input ranges
    API->>ML: Preprocess input using saved transformer
    ML-->>API: Severity class + probabilities
    API->>ML: Compute local SHAP / feature importance
    ML-->>API: Top contributing factors + summary text
    API->>HR: Calculate Haversine distance to Hyderabad hospitals
    HR->>DB: Query curated hospitals & apply filters
    DB-->>HR: Candidate hospitals
    HR-->>API: Ranked nearby hospitals (no live bed data)
    API->>DB: Save prediction & recommendation links
    DB-->>API: Saved prediction ID
    API-->>FE: JSON response (prediction + explanation + hospitals)
    FE-->>User: Show result card, Plotly XAI chart & Leaflet map
```

### 3.2 Admin Dataset Upload & Model Training Flow

```mermaid
sequenceDiagram
    actor Admin as Administrator
    participant FE as Admin Dashboard
    participant API as FastAPI Backend
    participant DS as Dataset Service
    participant TR as Training Service
    participant DB as PostgreSQL
    participant FS as Local Artifact Storage

    Admin->>FE: Upload accident CSV file
    FE->>API: POST /api/v1/admin/datasets (multipart CSV)
    API->>DS: Validate file type, size, columns & encoding
    DS->>FS: Save raw CSV with unique filename
    DS->>DB: Insert dataset metadata & audit log
    DB-->>API: Dataset summary
    API-->>FE: Preview + missing-value report

    Admin->>FE: Confirm column mapping & trigger training
    FE->>API: POST /api/v1/admin/models/train
    API->>TR: Start background training job
    API-->>FE: Job accepted (status: queued/running)
    TR->>FS: Load dataset, split, fit 5 ML + 1 NN models
    TR->>FS: Save fitted preprocessors & model artifacts
    TR->>DB: Save metrics, confusion matrices & artifact paths
    Admin->>FE: Compare metrics in Plotly & promote best model
    FE->>API: POST /api/v1/admin/models/{id}/activate
    API->>DB: Mark selected model active + write audit log
```

---

## 4. Module Breakdown

Splitting the system into logical modules keeps responsibilities isolated and makes testing much easier for beginners.

### 4.1 Frontend Modules (`React.js + Vite`)

| Module | Audience | Responsibilities | Key Libraries |
| :--- | :--- | :--- | :--- |
| **Public Landing Module** | Everyone | Project overview, Hyderabad pilot description, disclaimers, **limited static Hyderabad hospital preview map** (`OD-03`), login/signup links | React + Leaflet |
| **Authentication Module** | Everyone | Login, registration, token handling, route guards, role-based redirects | React Router |
| **Prediction Workspace** | User / Admin | Dynamic input form built **strictly from the active model's verified feature schema** (no unverified fields), location picker, results card | React + Leaflet |
| **Explainability View** | User / Admin | Feature contribution bar/waterfall view, plain-language explanation text | Plotly |
| **Hospital Map Module** | User / Admin | Interactive Hyderabad map, accident pin, radius overlay, hospital markers, filters, popups | OpenStreetMap + Leaflet |
| **User Dashboard & History** | User | Personal prediction stats, searchable history table, detail drawer, delete option | React + Plotly |
| **Report Export UI** | User / Admin | Trigger PDF/CSV downloads for predictions, history, or admin comparison reports | Browser download handler |
| **Admin Dataset Manager** | Admin | CSV upload, schema preview, missing-value diagnostics, severity label mapping, hospital CSV import | React |
| **Admin Model Lab** | Admin | Trigger training jobs, view progress/status, compare 6 models side-by-side, activate active model | React + Plotly |
| **Admin Audit & System View** | Admin | System-wide analytics, active dataset/model indicator, audit log viewer | React + Plotly |

### 4.2 Backend Modules (`Python + FastAPI`)

| Module | Responsibilities | Key Libraries |
| :--- | :--- | :--- |
| **API Router Layer** | Defines `/api/v1` endpoints, validates HTTP payloads, maps errors to clean status codes | FastAPI, Pydantic |
| **Auth & RBAC Service** | Password hashing, JWT creation/verification, `user` vs. `admin` access guards | JWT library, bcrypt/Argon2 |
| **Dataset Management Service** | Safe CSV upload handling, schema inspection, missing-value summaries, severity mapping persistence | Pandas |
| **Preprocessing & Feature Pipeline** | Consistent train/test splitting, imputation, encoding, scaling, imbalance handling, serializer persistence | Pandas, NumPy, Scikit-learn |
| **ML/DL Training & Evaluation Service** | Runs Decision Tree, Random Forest, AdaBoost, KNN, Naive Bayes, and Keras MLP; computes metrics and confusion matrices | Scikit-learn, TensorFlow/Keras |
| **Model Registry & Inference Loader** | Tracks active model version in PostgreSQL, loads artifacts into memory, runs single-row inference safely | joblib / Keras format |
| **Explainability Service** | Computes local SHAP explanations (and fallback feature importance), builds plain-language explanation summaries | SHAP, NumPy |
| **Hospital Recommendation Service** | Validates coordinates, runs Haversine distance calculations, applies static filters and ranking rules | Python math / NumPy |
| **Analytics Service** | Aggregates prediction counts, severity trends, dataset summaries, and model metric comparisons | SQLAlchemy / SQL + Pandas |
| **Report Export Service** | Generates and **streams PDF and CSV reports on demand** from verified database records (`OD-07`, `OD-09`) | ReportLab, Python CSV |
| **Audit Logging Service** | Records admin actions (who, what, when, target entity) in PostgreSQL | SQLAlchemy |

---

## 5. Hospital Recommendation Engine Design

The Hyderabad pilot uses a **curated static CSV** imported into PostgreSQL—**not** live hospital feeds. This keeps the recommendation logic transparent, testable, and honest.

### 5.1 Input & Geographic Reference
- **Accident Location:** Latitude and longitude chosen by clicking the Leaflet map, typing coordinates, or selecting a predefined Hyderabad locality/landmark centroid.
- **Pilot Bounding Box Check:** Inputs outside a configurable Hyderabad bounding box trigger a clear warning (because curated hospital records cover the Hyderabad pilot area only). Exact bounding coordinates will be finalized when the curated CSV is compiled in Phase 2/3.

### 5.2 Distance Calculation
Because the system starts without a paid routing API, it uses the **Haversine Formula** to compute great-circle (straight-line) distance between the accident point and each hospital:
- Distance is reported in **kilometers (`km`)**, rounded sensibly for readability (e.g., 1–2 decimal places).
- The UI and PDF reports **must explicitly label it "Approximate straight-line distance"** so users understand it does not reflect road turns, one-way streets, or live traffic delays.

*(Approved MVP baseline — `OD-06`: **Haversine straight-line distance** is used for the MVP. Open-source road-network routing such as OSRM is deferred to potential post-MVP work.)*

### 5.3 Filtering & Ranking Rules
1. **Candidate Selection:** Fetch active, verified hospital records from the `hospitals` table in PostgreSQL (skipping archived or invalid rows missing coordinates).
2. **Optional User Filters:**
   - Maximum radius (e.g., 5 km, 10 km, 20 km — default configurable).
   - Hospital category/type (e.g., Government, Private, Trust — *only if populated reliably in the curated CSV*).
   - Documented emergency/trauma flag (*only if verified in the curated CSV; never guessed*).
3. **Distance-First Ranking (`OD-04` Approved):**
   - Rank active candidate hospitals strictly by ascending **Haversine straight-line distance** (`km`) from the accident point.
   - Only **verified** static `has_emergency_flag` / `has_trauma_flag` attributes (`true` in the curated CSV; never `NULL`/unknown) may be applied as **optional user filters**—not hidden weighted bonuses or unverified severity heuristics.
   - If a user turns on an optional emergency/trauma filter and no verified matches exist within the chosen radius, display a clear empty-state message suggesting widening the radius or clearing the filter.
4. **Output Returned:** Top *N* hospitals (e.g., default 5–10) including name, address/area, straight-line distance, coordinates, phone (if verified), static capability tags, data source/last-verified date, and the mandatory disclaimer: *"Hospital metadata is static and does not reflect live bed, ICU, or doctor availability. In a real emergency, call local emergency services (e.g., 108 / 112)."*

### 5.4 Interactive Map Visualization (`OpenStreetMap + Leaflet`)
- **Base Map:** OpenStreetMap standard tiles centered initially on Hyderabad.
- **Markers:** Distinct icons for the accident location, recommended hospitals (numbered/ranked), and optional search-radius circle.
- **Popups:** Clicking a hospital marker opens summary details and a "View in table" highlight sync.
- **Attribution & Rate Limits:** Respect OpenStreetMap tile usage policies by keeping tile attribution visible and avoiding bulk tile downloads.

---

## 6. Security Architecture

Even for an academic project, practicing sound security habits protects user data and earns strong evaluation feedback.

| Security Area | Planned Control | Beginner Explanation |
| :--- | :--- | :--- |
| **Password Storage** | Salted adaptive hashing (`bcrypt` or `Argon2`) | Passwords are never stored as readable text; even if the database leaks, raw passwords remain hidden. |
| **Authentication** | Signed JWT access tokens with expiration (`exp` claim) | After login, the browser sends a digitally signed badge on each request so the server knows who is calling. |
| **Authorization (RBAC)** | FastAPI dependency guards checking `role == "admin"` on all `/admin/*` routes | Stopping admin buttons in React is not enough; the backend must block unauthorized API calls directly. |
| **Admin Provisioning** | No public endpoint can create an `admin` account | Prevents random visitors from registering themselves as administrators. |
| **SQL Injection Prevention** | ORM / parameterized SQL queries only (no string concatenation) | Treats user input strictly as data, never as database commands. |
| **Input Validation** | Strict Pydantic request schemas & range checks | Rejects malformed numbers, bad coordinates, unexpected strings, or missing required fields early. |
| **CSV Upload Safety** | Extension & MIME checks, max file size limit, UUID-renamed server storage outside web root, CSV formula-injection neutralization on export | Prevents malicious file uploads, path traversal (`../`), disk exhaustion, and unsafe Excel formula execution when exporting CSVs. |
| **Cross-Origin Policy (CORS)** | Restrict allowed origins to configured frontend URL(s) | Stops unrelated websites from making unwanted browser requests to your API. |
| **Secrets Management** | `.env` file loaded via config settings; never hardcode JWT secret or DB passwords; add `.env` to `.gitignore` when Git is initialized later | Keeps credentials out of source code and Git history. |
| **Frontend Safety (XSS)** | Rely on React's default escaping; avoid unsafe raw HTML injection (`dangerouslySetInnerHTML`) | Stops attacker-supplied strings (e.g., dataset names) from running scripts in another user's browser. |
| **Error Handling** | Return clean user-friendly error JSON; keep stack traces in server logs only | Helps users without exposing internal file paths or database details. |
| **Audit Logging** | Record admin dataset uploads, hospital imports, training runs, and model activations | Creates accountability and helps trace what changed if a prediction behaves unexpectedly. |

> **Note on HTTPS:** Local development typically runs on `http://localhost`, while any public academic demo deployment must sit behind HTTPS (TLS) so login credentials and JWT tokens are encrypted in transit.

---

## 7. Deployment Concept (Academic Context)

| Environment | Purpose | Typical Setup |
| :--- | :--- | :--- |
| **Local Development** | Building, training ML/DL models, testing & viva demo | Vite dev server (React) + Uvicorn (FastAPI) + local PostgreSQL + local `storage/` folders |
| **Optional Demo Deployment** | Sharing a live link with reviewers | Frontend static build hosted on a static host, FastAPI + DB hosted on a small cloud VM/container with persistent disk for model artifacts *(no deployment configured in Phase 1)* |

> **Beginner Tip:** Training TensorFlow/Keras models usually takes more memory/CPU than serving predictions. Running training locally and keeping artifacts persisted keeps cloud costs low or free if you ever decide to deploy later.

---

## 8. Key Architectural Decisions & Trade-Offs

| Decision | Chosen Option | Alternative Considered | Why Chosen |
| :--- | :--- | :--- | :--- |
| **App Architecture** | Single FastAPI backend with modular services | Separate ML microservice + Node backend | Simpler for a beginner; shared Python ecosystem; easy to maintain |
| **Hospital Storage** | Curated static CSV imported to PostgreSQL | Live OpenStreetMap Overpass API calls per prediction | Faster, repeatable, avoids API rate limits, verifiable offline |
| **Distance Metric** | Haversine straight-line distance (Phase 1 baseline) | Paid Google Directions API | Zero billing requirements; honest and simple baseline |
| **Artifact Storage** | Local disk path referenced from PostgreSQL | Storing large binary models inside PostgreSQL `BYTEA` | Keeps PostgreSQL lightweight, fast, and easy to back up |
| **Long-Running Training** | Background task / job status polling | Blocking HTTP request until all 6 models finish | Prevents browser timeouts and provides clean progress feedback |
