# Development Roadmap & Testing Strategy

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 1 — Planning & Documentation  
**Status:** Planning Complete (Implementation Phases 2–7 Have Not Started)

> **Related Documents:**  
> [Requirements](./requirements.md) · [System Architecture](./system-architecture.md) · [Database Design](./database-design.md) · [ML Workflow](./ml-workflow.md) · [API Design](./api-design.md) · [Risks & Limitations](./risks-and-limitations.md)

---

## 1. Phased Build Roadmap

Building everything at once overwhelms beginners. This roadmap breaks the project into **seven sequential phases**, where each phase ends with a clear **Definition of Done** before moving forward.

```mermaid
flowchart LR
    P1["Phase 1: Planning & Docs (Current)"] --> P2["Phase 2: Environment, DB & Curated Data"]
    P2 --> P3["Phase 3: EDA, ML/DL Pipeline & SHAP"]
    P3 --> P4["Phase 4: FastAPI Backend & Auth"]
    P4 --> P5["Phase 5: React UI, Dashboards & Map"]
    P5 --> P6["Phase 6: Explainability UI & PDF/CSV Reports"]
    P6 --> P7["Phase 7: Testing, Polish & Viva Prep"]
```

### Phase-by-Phase Deliverables

| Phase | Goal | Key Deliverables | Definition of Done |
| :--- | :--- | :--- | :--- |
| **Phase 1: Planning & Documentation** *(Current)* | Lock scope, architecture, schemas, ML plan, API plan, and risks | The 7 Markdown files in `docs/` | All 7 docs reviewed and approved; **no app code/packages/Git yet** |
| **Phase 2: Environment, DB & Data Sourcing** | Set up project tooling, PostgreSQL, and gather real data | Initialize Git (when ready), create backend/frontend folders, install deps, configure `.env`, PostgreSQL schema + migrations, source & inspect public Indian accident datasets (or documented fallback), compile curated Hyderabad hospitals CSV, finalize `OD-01`, `OD-08`, and `OD-10` | DB connects cleanly; selected accident dataset inspected with verified feature list and severity mapping; curated hospitals CSV verified with lat/lng, bounding box & sources |
| **Phase 3: EDA, ML/DL Training & SHAP** | Build reproducible ML/DL workflow offline first | Exploratory data analysis charts, leakage-free preprocessing pipeline, train & compare 5 Scikit-learn models + Keras MLP, save artifacts, verify local SHAP/feature importance | All 6 models run cleanly on identical stratified splits with **real** metrics recorded (no placeholders); artifacts reload cleanly on sample row |
| **Phase 4: FastAPI Backend & API Integration** | Expose functionality via secure REST endpoints | Auth + RBAC (`user`/`admin`), public hospital preview endpoint (`OD-03`), dataset upload/preview/mapping APIs, async training job API, prediction + SHAP + Haversine distance-first hospital API (`OD-04`, `OD-06`), hard-delete history (`OD-05`), analytics & audit log APIs | All core endpoints testable via FastAPI `/docs`; RBAC blocks `user` from `/admin/*`; prediction saves to PostgreSQL |
| **Phase 5: React.js Frontend & Interactive Map** | Build clean UI for visitors, users, and admins | Public landing page with limited static Hyderabad hospital preview (`OD-03`), login/signup, User Dashboard & dynamic Prediction Workspace (driven strictly by verified active-model schema), **OpenStreetMap + Leaflet** hospital map, **Plotly** analytics, Admin Dataset & Model Lab | Full user flow and admin flow work end-to-end in the browser with clear loading/error states and disclaimers |
| **Phase 6: Explainability UI & Report Exports** | Complete XAI storytelling and downloadable exports | Local SHAP Plotly bar/waterfall charts, plain-language template summaries, on-demand streamed **ReportLab PDF** (`OD-07`, `OD-09`) and **CSV** exporters (user + admin), CSV dry-run hospital importer | PDF and CSV files stream and open cleanly, match displayed numbers, leave no stray temp files, and include academic disclaimers |
| **Phase 7: Testing, Hardening & Academic Submission** | Verify reliability, fix bugs, prepare demo & final report | Automated unit/API tests, end-to-end walkthrough, UI polish, security sanity check, screenshots, final academic dissertation/slides, viva Q&A notes | All critical tests pass; clean local setup instructions verified; presentation demo rehearsed |

> **Beginner Tip:** Notice **Phase 3 happens before Phase 4/5**. Getting your dataset, preprocessing, and ML/DL models working reliably in Python *first* prevents rebuilding the frontend form three times if dataset columns change!

---

## 2. Suggested Milestone Checkpoints (Flexible Order)

Exact calendar durations depend on semester schedule and team size, so track progress by **milestone completion** rather than rigid dates:

1. **M1 — Docs Approved:** Phase 1 complete (`docs/` finalized, unresolved decisions listed).
2. **M2 — Data Ready:** Chosen accident CSV documented + severity mapping confirmed + Hyderabad hospital CSV validated.
3. **M3 — First Working Baseline:** One Scikit-learn model + preprocessing pipeline produces reproducible test metrics and local SHAP output.
4. **M4 — Full Model Comparison:** All 5 classical ML models + Keras Neural Network evaluated on the same splits.
5. **M5 — API Complete:** Predictions, explanations, hospital recommendations, auth, and admin endpoints running against PostgreSQL.
6. **M6 — Full-Stack MVP:** User can register, predict, inspect SHAP explanation, see Hyderabad hospitals on Leaflet map, and export PDF/CSV.
7. **M7 — Release & Viva Ready:** Admin upload/retrain workflow tested, bugs resolved, final report populated with *real* verified results.

---

## 3. Comprehensive Testing Strategy

Testing ensures every requirement from [requirements.md](./requirements.md) actually works—not just on the "happy path," but also when users enter unexpected data.

### 3.1 Testing Layers

| Test Layer | What It Checks | Example Test Cases | Suggested Tooling *(Phase 2+)* |
| :--- | :--- | :--- | :--- |
| **Unit Tests (Backend & ML)** | Small isolated Python functions | Haversine distance matches known coordinate pairs; severity label mapper handles all raw classes; password hashing & JWT expiration work; CSV formula sanitizer prefixes dangerous cells | `pytest` |
| **ML Pipeline & Data Quality Tests** | Prevents silent ML mistakes | Verify zero target-leakage columns enter feature matrix; stratified split keeps all classes present; preprocessor transforms unseen categories safely; probabilities sum to `~1.0`; re-run with same seed yields consistent metrics | `pytest` + Pandas checks |
| **API / Integration Tests** | FastAPI endpoints + real/test PostgreSQL DB | Register → login → create prediction → read history → **hard delete** (verify recommendation rows cascade & linked `reports.prediction_id` becomes `NULL`); public `/public/hospitals/preview` works without auth while `/predictions` requires auth (`401`); `user` receives `403` on `/admin/*`; distance-first hospital ranking & verified emergency/trauma flag filter; oversized/non-CSV upload rejected; `POST /predictions` returns `503` if no active model exists; `ReportLab` PDF/CSV endpoints stream valid files; `dry_run=true` hospital import does not modify DB | `pytest` + FastAPI TestClient / `httpx` |
| **Frontend Component & UI Tests** | React forms, charts, map states | Prediction form renders **only** fields from `GET /predictions/form-schema` (no unverified inputs); form validation blocks out-of-range values/coordinates; loading spinner appears during requests; Leaflet renders markers & popup disclaimers; Plotly renders empty-state message when no predictions exist | Manual checklist + optional `Vitest` / React Testing Library |
| **End-to-End (User & Admin) Tests** | Full user journeys in browser | **User flow:** landing page → signup → login → predict → view SHAP chart & Hyderabad hospitals → download PDF & CSV. **Admin flow:** login → upload CSV → map columns → train batch → compare metrics → activate model → check audit log | Manual scripted checklist (optional Playwright later) |
| **Security Sanity Checks** | Basic protection against common flaws | Test SQL-like strings in search fields; verify XSS strings render as plain text; confirm passwords never appear in API responses/logs; confirm `.env` is excluded from Git | Manual + code review |
| **Performance Sanity Checks** | Responsiveness on typical student hardware | Measure cold vs. warm single-prediction + SHAP + hospital lookup time; verify background training job keeps API responsive to health/dashboard requests | Timing logs / browser DevTools |

### 3.2 Requirement-to-Test Traceability (Sample Mapping)

| Requirement Group | Key Verification Focus |
| :--- | :--- |
| `FR-AUTH-*` | Public landing page & limited static hospital preview accessible; login required for all predictions; signup assigns `user` role only; role boundaries strictly enforced |
| `FR-PRED-*` | Form matches active model's verified features only; preprocessor applied consistently; prediction persisted with `model_run_id`; hard delete safely handles linked records |
| `FR-XAI-*` | Local SHAP/feature-importance chart & template summary render offline without external LLM APIs |
| `FR-HOSP-*` | Correct Haversine distances, distance-first ranking, optional verified emergency/trauma flag filters, static-data disclaimers, popup-table sync |
| `FR-ANLY-*` / `FR-RPT-*` | Plotly charts reflect DB values; `ReportLab` PDF & CSV stream on demand, open cleanly, escape CSV formulas & match UI |
| `FR-DATA-*` / `FR-ML-*` | Malformed CSV rejected safely; training stores real metrics & switches active model atomically |

---

## 4. Academic Presentation & Documentation Checklist (Phase 7)

When preparing the final university report and viva demo, make sure to include:
- Exact citation, license, date, and row count of the chosen accident dataset(s) and curated Hyderabad hospitals CSV.
- Explicit disclosure if a fallback dataset outside Hyderabad/India was used for ML training.
- Real confusion matrices, Macro/Weighted F1-scores, Recall on `Serious`/`Fatal`, and training times generated by the actual code.
- Side-by-side screenshots: Landing Page, User Prediction + SHAP + Leaflet Map, User History/PDF, Admin Dataset Upload, Admin Model Comparison.
- Honest **Limitations** slide covering static hospital data, no live bed availability, Haversine distance, and dataset bias.
