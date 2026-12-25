# Project Requirements Specification

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 1 — Planning & Documentation  
**Pilot Region:** Hyderabad, Telangana, India  
**Status:** Draft (Pending Phase 2 Dataset Verification)

> **Related Documents:**  
> [System Architecture](./system-architecture.md) · [Database Design](./database-design.md) · [ML Workflow](./ml-workflow.md) · [API Design](./api-design.md) · [Development Roadmap](./development-roadmap.md) · [Risks & Limitations](./risks-and-limitations.md)

---

## 1. Abstract

Road traffic accidents represent a significant public safety and public health challenge in rapidly growing urban regions such as Hyderabad, India. After an incident occurs—or when planners analyze high-risk road conditions—two urgent questions arise: *how severe is the accident likely to be given the surrounding conditions*, and *which nearby hospitals are best positioned to respond based on location and static facility metadata*?

This academic project proposes an integrated web-based decision-support system that combines **Machine Learning (ML)**, **Deep Learning (DL)**, **Local Explainable AI (XAI)**, and **Geospatial Visualization**. Using historical accident data (prioritizing public Indian road accident datasets, with fallback public datasets if feature coverage proves insufficient), the system will train, evaluate, and compare five classical Scikit-learn models—**Decision Tree**, **Random Forest**, **AdaBoost**, **K-Nearest Neighbors (KNN)**, and **Naive Bayes**—alongside a **TensorFlow/Keras Tabular Neural Network**.

To support transparency, predictions will be paired with local, offline **feature importance and SHAP explanations**. For emergency orientation within the Hyderabad pilot area, the platform will recommend nearby hospitals stored in a curated static CSV loaded into **PostgreSQL** and display them interactively on **OpenStreetMap + Leaflet** maps using calculated geographic distance. Distinct **User** and **Admin** dashboards will support predictions, analytics, **PDF/CSV report exports**, dataset management, and model lifecycle oversight.

> **Important Scope Clarification:** This system is an **academic decision-support tool**. It does **not** connect to live hospital bed availability, ambulance dispatch systems, or real-time emergency sensors, and no accuracy or performance results exist yet because model training belongs to a later phase.

---

## 2. Project Scope & Approved Decisions

The table below records the baseline decisions approved for Phase 1 so that every team member understands the boundaries before implementation begins.

| Area | Approved Phase 1 Decision | Beginner-Friendly Rationale |
| :--- | :--- | :--- |
| **Target Region** | India — **Hyderabad pilot area** | Narrowing the map and hospital records to one metropolitan area keeps the data manageable, verifiable, and locally relevant. |
| **Dataset Priority** | Evaluate **public Indian datasets first**; consider other public datasets (e.g., UK/US) only if Indian datasets lack needed features or row quality. | Indian data better reflects local road/traffic patterns, while keeping a fallback avoids blocking the ML phase if public local CSVs are incomplete or aggregated. |
| **Severity Classes** | Prefer **Slight**, **Serious**, and **Fatal** where supported by the chosen dataset. | Three classes are intuitive for emergency prioritization and common in road safety reporting, while exact mapping depends on the final dataset schema. |
| **Hospital Data** | **Curated static CSV** stored in PostgreSQL; **OpenStreetMap + Leaflet** for map display. | Avoids unreliable external API rate limits and prevents making false assumptions about live hospital bed counts. |
| **Explainability** | **Local/offline** feature importance and **SHAP**. | Runs locally without paid external LLM API keys, preserves data privacy, and directly aligns with academic ML evaluation standards. |
| **Report Exports** | **PDF and CSV** formats. | PDF is readable for presentations and sharing; CSV lets users/instructors inspect or re-analyze raw tabular outputs in Excel or Python. |
| **Access Control** | **Public landing page**; login required for prediction history and personalized features. | Allows reviewers and visitors to immediately understand the app while keeping user-specific history, reports, and admin actions protected. |

---

## 3. Problem Statement

Urban accident management and academic road safety studies face several connected gaps:

1. **Fragmented Risk Estimation:** Road severity factors—weather, road surface, lighting, traffic density, speed, time of day, and location—are often analyzed separately in spreadsheets or static government summaries rather than through interactive predictive tools.
2. **Opaque Predictions ("Black Box" Models):** Many ML projects output a class label (e.g., *Serious*) without explaining *which input conditions drove that prediction*, limiting trust for both technical reviewers and non-technical users.
3. **Disconnected Location Support:** Knowing an accident is likely *Serious* or *Fatal* does not help locate nearby medical facilities unless severity prediction is integrated with hospital mapping and distance calculation.
4. **Lack of Structured Model Comparison:** Academic prototypes frequently test only a single algorithm without a repeatable pipeline for comparing classical ML models against a neural network on the exact same train/test splits and metrics.
5. **Limited Reusability & Governance:** Hardcoded Jupyter notebooks do not allow administrators to upload updated datasets, track training runs, compare experiments, or export clean analytical reports.

---

## 4. Project Objectives Mapping

Each of the eight project objectives maps directly to planned Phase 1–7 components:

| # | Project Objective | Planned System Component | Primary Documentation |
| :-: | :--- | :--- | :--- |
| 1 | Predict accident severity using weather, road conditions, traffic, speed, time, and location | Preprocessing pipeline + prediction form + FastAPI inference endpoint | [ml-workflow.md](./ml-workflow.md), [api-design.md](./api-design.md) |
| 2 | Recommend suitable nearby hospitals based on accident location and distance | Curated Hyderabad hospitals table + Haversine distance & filtering service | [system-architecture.md](./system-architecture.md), [database-design.md](./database-design.md) |
| 3 | Separate user and admin dashboards | Role-based React.js views and protected FastAPI routes | [system-architecture.md](./system-architecture.md), [api-design.md](./api-design.md) |
| 4 | Dataset upload, management, and preprocessing | Admin dataset manager + CSV validation + preprocessing pipeline | [ml-workflow.md](./ml-workflow.md), [database-design.md](./database-design.md) |
| 5 | Compare Decision Tree, Random Forest, AdaBoost, KNN, and Naive Bayes | Unified Scikit-learn training & evaluation runner | [ml-workflow.md](./ml-workflow.md) |
| 6 | Evaluate an additional neural network model | TensorFlow/Keras tabular MLP evaluated on identical splits/metrics | [ml-workflow.md](./ml-workflow.md) |
| 7 | AI-powered prediction explanations, analytics, and downloadable reports | Offline feature importance + SHAP + Plotly charts + PDF/CSV exporters | [ml-workflow.md](./ml-workflow.md), [api-design.md](./api-design.md) |
| 8 | Interactive hospital map | OpenStreetMap tiles rendered with Leaflet in React.js | [system-architecture.md](./system-architecture.md) |

---

## 5. Existing Systems vs. Proposed System

### 5.1 Limitations of Existing Approaches

| Approach | Typical Capabilities | Key Limitations |
| :--- | :--- | :--- |
| **Static Government Reports** (e.g., annual road accident summaries) | Historical aggregate counts by city, month, or cause | Not interactive; cannot predict severity for a specific scenario or link to nearby hospitals |
| **Standalone ML Notebooks** | Offline training and charts for a single static CSV | No user/admin UI, no persistent history, no dataset upload workflow, hard for non-programmers to use |
| **Generic Map Applications** | Search nearby hospitals by text and route | No accident severity prediction, no structured accident analytics, no model comparison or custom reporting |
| **Single-Algorithm Prediction Demos** | Simple web form tied to one hardcoded model | No side-by-side ML vs. DL comparison, rarely provides SHAP explanations, no hospital integration |

### 5.2 Proposed System Advantages

| Capability | How the Proposed System Addresses It |
| :--- | :--- |
| **Unified Decision-Support Workflow** | Combines severity prediction, SHAP explanation, hospital distance ranking, and interactive mapping in one interface |
| **Fair Multi-Model Comparison** | Evaluates 5 Scikit-learn algorithms + 1 Keras Neural Network on shared preprocessing rules and identical stratified splits |
| **Beginner-Friendly Transparency** | Displays plain-language local explanations derived from offline feature importance and SHAP values |
| **Role-Based Web Platform** | Separates public discovery, registered user dashboards, and admin dataset/model management |
| **Honest Data Boundaries** | Explicitly relies on static curated hospital CSV metadata and clearly labels distance as straight-line (Haversine) unless road-routing is added later |
| **Portable Reporting** | Exports prediction summaries and analytics in both PDF and CSV formats |

---

## 6. Technology Stack Rationale (Beginner Overview)

| Layer | Technology | Why It Was Chosen |
| :--- | :--- | :--- |
| **Frontend UI** | `React.js + Vite` | React builds reusable dashboard components cleanly; Vite provides fast local development and simple bundling. |
| **Backend API** | `Python + FastAPI` | Uses Python—the same language as the ML/DL libraries—so models can run directly inside the backend without complex bridges. FastAPI also auto-generates interactive API documentation. |
| **Database** | `PostgreSQL` | Reliable relational database ideal for structured links between users, datasets, model runs, predictions, and hospitals. |
| **Classical ML** | `Scikit-learn` | Industry-standard library offering all five required algorithms (Decision Tree, Random Forest, AdaBoost, KNN, Naive Bayes) with consistent APIs. |
| **Deep Learning** | `TensorFlow / Keras` | High-level API for building, training, and saving a tabular neural network cleanly. |
| **Data Processing** | `Pandas & NumPy` | Essential Python tools for reading CSV files, cleaning missing data, and performing fast numerical calculations. |
| **Mapping** | `OpenStreetMap + Leaflet` | Free, open-source interactive map stack requiring no paid Google Maps billing account for an academic project. |
| **Charts & Analytics** | `Plotly` | Interactive browser charts (hover tooltips, zoom, legends) well suited for severity distributions and model comparison graphs. |

---

## 7. User Roles & Permissions

The system uses **Role-Based Access Control (RBAC)** with three access levels:

| Capability | Public Visitor (Not Logged In) | Registered User (`user`) | Administrator (`admin`) |
| :--- | :---: | :---: | :---: |
| View public landing page, project overview & disclaimers | Yes | Yes | Yes |
| Browse limited static Hyderabad hospital preview map | Yes (limited preview) | Yes | Yes |
| Register & log in / log out | Yes | Yes | Yes |
| Submit accident severity prediction form | No (login required) | Yes | Yes |
| View SHAP & feature-importance explanation for predictions | No | Yes | Yes |
| View personalized hospital recommendations & distance rankings | No | Yes | Yes |
| View personal prediction history & saved details | No | Yes | Yes |
| View analytics dashboards (Plotly) | Limited summary (optional) | Yes | Yes |
| Download personal PDF & CSV reports | No | Yes | Yes |
| Upload, validate, preview, activate, or archive datasets | No | No | Yes |
| Trigger preprocessing, ML/DL training & model comparison | No | No | Yes |
| Select active production model used for predictions | No | No | Yes |
| Import / edit curated Hyderabad hospital CSV records | No | No | Yes |
| View system-wide analytics & audit logs | No | No | Yes |

> **Beginner Note:** Separating `Public`, `User`, and `Admin` ensures that ordinary users cannot accidentally overwrite datasets or trigger heavy neural network retraining jobs, while public visitors can still explore the project on the landing page.

---

## 8. Functional Requirements

Requirements use unique IDs (`FR-*`) so they can be traced to API endpoints, UI screens, and test cases during later phases.

### 8.1 Authentication & Access (`FR-AUTH`)
- **FR-AUTH-01:** The system shall display a public landing page explaining project purpose, workflow, disclaimers, and Hyderabad pilot scope without requiring login.
- **FR-AUTH-02:** Visitors shall be able to register a new `user` account using name, email, and password.
- **FR-AUTH-03:** Registered users and admins shall be able to log in securely and receive a session token (JWT).
- **FR-AUTH-04:** Users shall be able to log out and view/update basic profile fields.
- **FR-AUTH-05:** Protected endpoints and dashboard routes shall reject unauthenticated requests and block `user` accounts from accessing `admin` operations.
- **FR-AUTH-06:** Admin accounts shall **not** be freely self-registered through the public signup form (seeded or promoted by an existing admin).

### 8.2 Severity Prediction (`FR-PRED`)
- **FR-PRED-01:** Authenticated users shall be able to submit accident scenario inputs **containing only the features verified in the selected dataset and supported by the active trained model** (do **not** assume weather, speed, traffic, or other columns exist until dataset inspection confirms them), plus accident latitude/longitude (or Hyderabad zone/landmark) for hospital lookup.
- **FR-PRED-02:** Input forms shall dynamically follow the active model's feature schema and validate data ranges (e.g., valid coordinate bounds, warnings if outside the Hyderabad pilot area once `OD-08` is set, valid numeric ranges and dropdown values).
- **FR-PRED-03:** The backend shall preprocess the input using the exact fitted transformer associated with the currently active model.
- **FR-PRED-04:** The system shall return the predicted severity class (`Slight`, `Serious`, or `Fatal` where supported, per `OD-10`), class probability scores (where supported by the model), timestamp, and active model version.
- **FR-PRED-05:** Each prediction submitted by a logged-in user shall be saved to PostgreSQL and visible in their personal Prediction History.
- **FR-PRED-06:** Users shall be able to inspect a past prediction or **hard-delete** their own history record, with safe handling of linked records (cascading removal of its saved hospital recommendations and nulling `reports.prediction_id` where applicable).

### 8.3 Explainability (`FR-XAI`)
- **FR-XAI-01:** For each prediction, the system shall provide a local, offline explanation highlighting the top contributing input features (using SHAP values where compatible and fallback/global feature importance where needed).
- **FR-XAI-02:** The UI shall visualize positive/negative feature contributions clearly using Plotly charts.
- **FR-XAI-03:** The system shall accompany numeric contribution values with simple, beginner-friendly plain-language summary text (generated from deterministic templates, not unverified external AI calls).
- **FR-XAI-04:** Global feature importance shall be viewable on the Admin model comparison page for models that support it.

### 8.4 Hospital Recommendation & Interactive Map (`FR-HOSP`)
- **FR-HOSP-01:** Given an accident location (latitude/longitude selected via map click, coordinate entry, or Hyderabad area selector), the system shall retrieve candidate hospitals from PostgreSQL.
- **FR-HOSP-02:** The system shall compute approximate straight-line geographic distance using the **Haversine formula** (in kilometers) between the accident point and each candidate hospital for the MVP.
- **FR-HOSP-03:** The system shall rank nearby hospitals **distance-first** without assuming live bed availability; only verified static emergency/trauma flags may be used as optional user filters.
- **FR-HOSP-04:** Users shall be able to filter recommendations by maximum radius, hospital category (e.g., Government/Private if populated), or documented emergency capability flag.
- **FR-HOSP-05:** The frontend shall render an interactive **OpenStreetMap + Leaflet** map showing the accident marker, radius circle, and ranked hospital markers with clickable popups (name, distance, address, phone if verified, static tags, disclaimer).
- **FR-HOSP-06:** Recommended hospitals linked to a saved prediction shall be stored so historical prediction details remain reproducible.

### 8.5 Analytics & Reporting (`FR-ANLY`, `FR-RPT`)
- **FR-ANLY-01:** The User Dashboard shall display personal prediction summaries (counts by severity, recent predictions, common risk factors) using Plotly.
- **FR-ANLY-02:** The Admin Dashboard shall display dataset-level analytics (severity distribution, weather/road/time patterns, hotspot density inside the pilot dataset) using Plotly.
- **FR-ANLY-03:** The Admin Dashboard shall display side-by-side model comparison charts (Accuracy, Precision, Recall, F1-score, Confusion Matrix, training duration) for all evaluated models.
- **FR-RPT-01:** Authenticated users shall be able to download a single prediction report as **PDF** (generated and streamed on demand via **ReportLab**; includes inputs, predicted severity, class probabilities, explanation chart/summary, recommended hospitals, disclaimers).
- **FR-RPT-02:** Authenticated users shall be able to download filtered prediction history or recommendation tables as **CSV** (generated and streamed on demand).
- **FR-RPT-03:** Admins shall be able to export model comparison summaries and dataset EDA summaries as **PDF** (`ReportLab`) and/or **CSV** streamed on demand.

### 8.6 Admin Dataset & Model Management (`FR-DATA`, `FR-ML`)
- **FR-DATA-01:** Admins shall be able to upload CSV datasets with file type, size, and encoding checks.
- **FR-DATA-02:** The system shall inspect uploaded CSVs and store metadata (row count, column names, missing-value counts, detected target column candidates, uploader, timestamp).
- **FR-DATA-03:** Admins shall be able to define or confirm column mapping (including mapping raw severity labels to `Slight`, `Serious`, `Fatal` where applicable).
- **FR-DATA-04:** Admins shall be able to preview dataset samples, run validation/preprocessing checks, activate a dataset for training, or archive old datasets.
- **FR-DATA-05:** Admins shall be able to upload/update the curated Hyderabad hospitals CSV and preview validation errors before committing changes.
- **FR-ML-01:** Admins shall be able to run a training and evaluation job comparing Decision Tree, Random Forest, AdaBoost, KNN, Naive Bayes, and the TensorFlow/Keras Neural Network.
- **FR-ML-02:** The system shall record training parameters, preprocessing configuration, evaluation metrics, confusion matrices, and artifact file paths in PostgreSQL.
- **FR-ML-03:** Admins shall be able to inspect results and explicitly promote one trained model version as the **Active Model** used for live predictions.
- **FR-ML-04:** Admins shall be able to view an audit log of key administrative actions (dataset upload, hospital import, model training, model activation).

---

## 9. Non-Functional Requirements

These are **design targets** to guide implementation and testing—not measured results.

| Category | Requirement ID | Target / Expectation | How It Will Be Verified |
| :--- | :--- | :--- | :--- |
| **Performance** | `NFR-PERF-01` | Standard single-prediction API requests (inference + nearby hospital lookup) should feel responsive on a typical student laptop (target: under a few seconds once models are loaded in memory). | Local timing benchmarks during Phase 7 testing |
| **Performance** | `NFR-PERF-02` | Heavy tasks (ML/DL training, full CSV ingestion) should run asynchronously/non-blockingly or show clear progress states so the UI does not freeze. | Manual & integration testing |
| **Usability** | `NFR-USE-01` | Beginner-friendly forms with dropdowns, clear units (km/h, km), tooltips, and mobile-responsive layouts. | Manual UI walkthrough & peer feedback |
| **Reliability** | `NFR-REL-01` | Malformed CSV uploads, missing input fields, or unloaded model artifacts must return helpful error messages rather than crashing the server. | Negative API/unit tests |
| **Reproducibility** | `NFR-REP-01` | Training runs must record random seed, dataset version, preprocessing config, and model version so results can be replicated. | Re-running pipeline with same seed/dataset |
| **Security** | `NFR-SEC-01` | Passwords hashed securely (e.g., bcrypt/Argon2), JWT auth, role checks, parameterized DB queries, and upload validation. | Code review & negative auth tests |
| **Maintainability** | `NFR-MNT-01` | Modular separation between UI, API routes, business services, ML pipeline, and DB layer with clear `.env` configuration. | Folder/module review |
| **Transparency** | `NFR-TRN-01` | Every prediction screen, hospital popup, and PDF report must show clear academic/data disclaimers (e.g., static hospital metadata, straight-line distance, no live bed status). | UI & PDF inspection |
| **Portability** | `NFR-PRT-01` | Project runs locally on Windows/Linux/macOS with standard Python and Node.js setups using open-source packages only. | Clean-environment setup check |

---

## 10. Explicit Assumptions & Out-of-Scope Items

### Assumptions
1. Internet access is available during browser use only to load **OpenStreetMap** map tiles (the ML models, SHAP explanations, database, and PDF/CSV generation run locally).
2. A single active model serves predictions at a time, while previous runs remain archived for comparison.
3. Hospital records are manually curated and verified to the extent permitted by public sources before loading into PostgreSQL.

### Out of Scope (Not Built in This Project)
- Live hospital bed, ICU, ventilator, or doctor availability tracking.
- Real-time ambulance dispatch, SMS/phone alerting, or integration with emergency services (e.g., 108 / 112).
- Live traffic camera / CCTV computer vision or IoT crash-sensor ingestion.
- Medical diagnosis, triage guarantees, or legally binding liability/insurance scoring.
- Automated scraping of restricted or proprietary hospital portals.

---

## 11. Decision Status Tracker

### 11.1 Approved Pre-Phase 2 Defaults

| ID | Topic | Approved Default |
| :--- | :--- | :--- |
| `OD-02` | Public vs. login predictions | **Login required for all predictions**, history, recommendations, and reports |
| `OD-03` | Landing page hospital map | **Limited static Hyderabad hospital preview** on the public landing page |
| `OD-04` | Hospital ranking rule | **Distance-first ranking**; only **verified** emergency/trauma flags may be used as optional filters |
| `OD-05` | History deletion policy | **Hard delete** user-owned prediction history, with safe handling of related records |
| `OD-06` | Distance calculation | **Haversine straight-line distance** for the MVP |
| `OD-07` | PDF generation library | **ReportLab** for PDF generation |
| `OD-09` | Report delivery strategy | **Generate and stream reports on demand** (no permanent disk cache required) |

### 11.2 Still Unresolved Decisions (Inspect Data in Phase 2)

| ID | Decision Needed | Why It Matters | Status |
| :--- | :--- | :--- | :--- |
| `OD-01` | Exact public Indian dataset(s) to adopt (or fallback dataset if Indian datasets lack sufficient row-level features) | Determines exact verified features for the prediction form and preprocessing pipeline | **Open** — pending dataset inspection |
| `OD-08` | Exact Hyderabad pilot bounding-box coordinates (min/max lat & lng) | Defines out-of-bounds warning checks for accident coordinates | **Open** — pending hospital CSV inspection |
| `OD-10` | Final severity class count/mapping if the selected dataset cannot cleanly support `Slight` / `Serious` / `Fatal` | Determines target encoding, evaluation matrix, and UI labels | **Open** — pending dataset inspection |
