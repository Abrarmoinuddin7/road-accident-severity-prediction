# Road Accident Severity Prediction and Hospital Recommendation System
## 🚀 Live Demo

**Try the project:** [Road Accident Severity Prediction – Live Application](YOUR_DEPLOYED_PROJECT_LINK)

Academic decision-support web application combining **Machine Learning (Scikit-learn)**, **Deep Learning (TensorFlow/Keras)**, **local offline Explainable AI (SHAP)**, and **interactive hospital mapping (OpenStreetMap + Leaflet)** for the **Greater Hyderabad, Telangana, India** pilot region.

> **Important Disclaimer:** This project is a research and educational prototype. It must **not** be used for real emergency, medical, or operational decisions. Predictions are statistical estimates trained on Great Britain collision data—not guarantees—and are **not** validated for India or Hyderabad. Hospital recommendations use static, curated metadata and do **not** verify live bed, ICU, ambulance, traffic, or doctor availability. **In a real emergency, call `108` or `112`.**

---

## Project Status (Through Phase 7C)

- **Phase 1 (Planning & Documentation):** Completed — 7 approved planning and design documents in `docs/`.
- **Phase 2 (Environment, Schema & Data Sourcing):** Completed — Python `3.12.10`, Node.js `26.14.0`, modular dependency files, UK STATS19 2022 audit (`OD-01`, `OD-10`), `OD-08` Greater Hyderabad pilot rectangle, SQLAlchemy 2.0 ORM models, Alembic migration `0001_initial_schema` (default-deny RLS on all 8 tables), Supabase PostgreSQL setup, 32 curated Hyderabad hospitals imported, and CLI-seeded admin account.
- **Phase 3 (FastAPI Backend):** Completed — app factory, CORS, secret-redacting structured logging, standard error envelope, Argon2id + JWT authentication (process-local `jti` revocation on logout), server-side RBAC & ownership guards, hospital Haversine ranking, 12-feature prediction API, on-demand streamed ReportLab PDF / formula-safe CSV exports (`OD-07`, `OD-09`), analytics summaries, and admin governance APIs.
- **Phase 4 (ML/DL Training, Evaluation & SHAP):** Completed — validated UK DfT STATS19 2022 (`106,004 × 44`), EDA report and charts (`ml/reports/`), leak-free 70/15/15 stratified split with train-only preprocessing (`56` transformed features), trained 5 candidate models (`Dummy Baseline`, `Logistic Regression`, `Random Forest`, `HistGradientBoosting`, CPU `Keras MLP`), and generated SHAP `TreeExplainer` explanations.
- **Phase 5 (React Frontend):** Completed — React 19 + Vite + TypeScript dashboard with light/dark themes, responsive desktop/mobile layouts, public landing & limitations pages, auth/profile flows, dynamic 12-feature prediction form, prediction history & PDF/CSV exports, Leaflet + OSM Hospital Finder, Plotly.js analytics (lazy-loaded), and tabbed Admin Panel.
- **Phase 6 (Full-Stack Integration & Readiness):** Completed — verified frontend/OpenAPI contract parity, hardened local artifact loader (`storage/models/` confinement + manifest/schema validation), read-only Supabase audit, route-level code splitting & lazy Plotly loading (~90% smaller initial JS bundle), and automated integration tests.
- **Phase 7A–7C (Controlled Activation & End-to-End Testing):** Completed —
  - The **UK DfT STATS19 Collisions 2022** dataset is registered and active in Supabase (`dataset_id: 6268af39-03da-484c-bbee-eecdbe345170`).
  - **Random Forest `v1`** (`sklearn`, `model_run_id: e6a7b242-d872-4100-b873-90f87cd461d2`) is the **only** registered and active model in Supabase.
  - The other four candidate models (`Dummy Baseline`, `Logistic Regression`, `HistGradientBoosting`, `Keras MLP`) remain **unregistered**.
  - Live end-to-end API testing (against Supabase + active Random Forest `v1`) and 14-step desktop/mobile browser testing passed, with all temporary test users and records cleaned up afterward.
  - Automated checks: `50/50` pytest tests passed (backend, ML, integration), `9/9` frontend Node.js tests passed, `ruff` 0 errors, `tsc` 0 errors, `eslint` 0 errors, and Vite production build succeeded.

---

## Model & Dataset Limitations

- **Training Dataset:** UK Department for Transport (DfT) STATS19 2022 collision-level data (`106,004` police-reported personal-injury collisions on public roads in Great Britain).
- **Not Validated for India or Hyderabad:** Traffic rules, road geometry, vehicle mix, driving conditions, lighting, weather, and reporting practices in India differ substantially from Great Britain. The trained model has **not** been validated for India or Hyderabad.
- **Research & Educational Prototype Only:** Outputs must **not** be used for real emergency, medical, triage, routing, or operational decision-making.
- **Modest Metrics & Low Fatal-Class Precision:** Class imbalance in STATS19 is severe (`Fatal`: `1.51%`, `Serious`: `22.01%`, `Slight`: `76.48%`). The selected Random Forest `v1` achieved modest untouched test metrics (`macro F1: 0.3489`, `accuracy: 0.5528`, `ROC-AUC OvR: 0.6227`, `Fatal recall: 0.5145`), and **Fatal-class precision is very low (`0.0454`)**.
- **Estimates, Not Guarantees:** Class probabilities reflect statistical patterns in the 2022 Great Britain training dataset—never deterministic or guaranteed outcomes for any real-world incident.
- **Separation of Coordinates:** Hyderabad map coordinates are used **exclusively** for straight-line hospital ranking and are **never** passed into the UK-trained severity model.

### Dataset Attribution

> Contains public sector information licensed under the Open Government Licence v3.0.

- **Official Source:** [UK DfT Road Safety Open Data](https://www.gov.uk/government/statistical-data-sets/road-safety-open-data)
- **Raw File (kept local, not published):** `dft-road-casualty-statistics-collision-2022.csv`

---

## Hospital Recommendation Limitations

- **Static Curated Metadata:** Hyderabad hospital details (`32` curated Group A records in the pilot directory) are static snapshots and do **not** reflect real-time status.
- **Distance Ranking:** Hospitals are ranked strictly distance-first using approximate **Haversine straight-line** distance—not road-network routing or travel time.
- **No Live Availability:** Live bed, ICU, emergency room queue, ambulance, traffic, and doctor availability are **not** verified or tracked.
- **Pilot Coverage Only:** Initial coverage is limited to the approved `OD-08` Greater Hyderabad pilot rectangle (`min_latitude: 17.18`, `max_latitude: 17.62`, `min_longitude: 78.22`, `max_longitude: 78.68`), **not** full metropolitan or ORR coverage.
- **Unknown Flags Preserved:** Missing emergency/trauma evidence is stored as `NULL` and displayed as **Unknown** (never converted to `true` or `false`).
- **Emergency Guidance:** In any real emergency, call **`108`** or **`112`**.

---

## Approved Project Decisions

- `OD-01`: **Approved** — UK DfT STATS19 2022 collision-level dataset (Great Britain, OGL v3.0) as primary ML/DL dataset.
- `OD-08`: **Approved / Locked** — Greater Hyderabad pilot rectangle (`lat 17.18–17.62`, `lng 78.22–78.68`).
- `OD-10`: **Approved** — Native three-class collision-level target (`collision_severity`): `Fatal (1)`, `Serious (2)`, `Slight (3)` with no class merging.

---

## Technology Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend** | React 19, Vite, TypeScript, React Router, Axios |
| **Backend** | Python (`3.12.10`), FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0, Alembic |
| **Database** | Supabase PostgreSQL (South Asia, Mumbai) over TLS (`sslmode=require`) |
| **ML / DL** | Scikit-learn (`Random Forest`, `Logistic Regression`, `HistGradientBoosting`, `Dummy Baseline`), TensorFlow/Keras (CPU tabular MLP), Pandas, NumPy |
| **Explainability** | SHAP (`TreeExplainer`) |
| **Maps** | OpenStreetMap, Leaflet, React Leaflet |
| **Analytics** | Plotly.js (lazy-loaded) |
| **Reports** | ReportLab (on-demand streamed PDF) & formula-safe CSV exports |

---

## Publishable Project Structure

```text
road-accident-severity-prediction/
├── docs/                  # Approved Phase 1–2 planning, schema, API & risk docs
├── frontend/              # React 19 + Vite + TypeScript source, tests & configs
│   ├── src/
│   ├── tests/
│   ├── .env.example
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.ts
├── backend/               # FastAPI source, SQLAlchemy models, Alembic migrations
│   ├── app/
│   ├── alembic/
│   ├── alembic.ini
│   ├── .env.example
│   └── requirements*.txt
├── ml/                    # Offline EDA, preprocessing, training code & reports
│   ├── configs/
│   ├── reports/
│   └── src/
├── tests/                 # Backend, ML, and full-stack integration test suites
├── .gitignore             # Excludes secrets, virtual envs, raw data & binaries
├── pytest.ini             # Pytest discovery & marker configuration
└── README.md
```

*(Intentionally excluded from GitHub: `backend/.env`, `frontend/.env`, `.venv/`, `frontend/node_modules/`, `frontend/dist/`, `data/raw/`, `data/processed/`, `storage/`, and Python/tool caches.)*

---

## Local Setup & Verification Commands

Run from the repository root using relative paths (on Windows PowerShell, use `npm.cmd` because `npm.ps1` may be blocked by execution policy).

### Backend

```powershell
# Copy example env template locally (never commit backend/.env)
Copy-Item "backend/.env.example" "backend/.env"

# Install dependencies in a Python 3.12 virtual environment
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt

# Optional: ML dependencies (kept separate)
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-ml.txt

# Start API server (from backend/)
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Frontend

```powershell
# Optional: configure public API base URL (never put secrets in frontend/.env)
Copy-Item "frontend/.env.example" "frontend/.env"

Set-Location frontend
npm.cmd install
npm.cmd run dev

# Quality & build checks
.\node_modules\.bin\tsc.cmd -p tsconfig.app.json --noEmit
npm.cmd run lint
node --test tests/frontend.test.mjs
npm.cmd run build
```

### Automated Tests & Code Quality (Backend, ML & Integration)

```powershell
.\.venv\Scripts\python.exe -m compileall -q backend/app ml/src
.\.venv\Scripts\python.exe -m ruff check backend/app ml/src tests
.\.venv\Scripts\python.exe -m pytest tests/backend tests/ml tests/integration -v
```

---

## Security Rules

1. **Secrets stay local:** Never commit or upload `backend/.env`, `frontend/.env`, database URLs, JWT secrets, passwords, or API keys. Only `.env.example` templates are published.
2. **Database role permissions & RLS:** Supabase Row Level Security (RLS) is enabled with zero permissive policies on all 8 tables to block public Data API access. Because the backend connects through a role with `BYPASSRLS`, **all authorization, role, and ownership checks are enforced explicitly in FastAPI**.
3. **Browser upload reminder:** Because the GitHub website uploader does not enforce `.gitignore` automatically, upload only the approved source directories and never upload `.env`, `.venv/`, `node_modules/`, `frontend/dist/`, `data/raw/`, `data/processed/`, or `storage/`.

---

## Documentation Index

- [Requirements Specification](./docs/requirements.md)
- [System Architecture](./docs/system-architecture.md)
- [Database Design](./docs/database-design.md)
- [Feature Schema](./docs/feature-schema.md)
- [ML & DL Workflow](./docs/ml-workflow.md)
- [REST API Design](./docs/api-design.md)
- [Development Roadmap & Testing](./docs/development-roadmap.md)
- [Risks, Ethics & Limitations](./docs/risks-and-limitations.md)
