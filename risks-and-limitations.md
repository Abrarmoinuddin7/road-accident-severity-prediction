# Risks, Ethical Considerations & Limitations

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 1 — Planning & Documentation  
**Pilot Region:** Hyderabad, Telangana, India

> **Related Documents:**  
> [Requirements](./requirements.md) · [System Architecture](./system-architecture.md) · [Database Design](./database-design.md) · [ML Workflow](./ml-workflow.md) · [API Design](./api-design.md) · [Development Roadmap](./development-roadmap.md)

---

## 1. Risk Register

Risk ratings (`Low`, `Medium`, `High`) are qualitative planning estimates to help beginners focus attention early.

| ID | Category | Risk Description | Likelihood | Impact | Beginner-Friendly Mitigation Plan | Phase to Address |
| :--- | :--- | :--- | :---: | :---: | :--- | :---: |
| `R-01` | **Data** | **Lack of rich public row-level Indian accident CSV** (many government releases are yearly city totals, not individual crashes with weather/speed/coordinates) | High | High | Evaluate Indian portals first in Phase 2; keep documented fallback (e.g., UK STATS19 / US Accidents) ready, and disclose any geographic mismatch clearly | Phase 2 |
| `R-02` | **Data / ML** | **Severe class imbalance** (`Fatal` cases much rarer than `Slight`), causing misleading accuracy and missed serious crashes | High | High | Use stratified splits, `class_weight='balanced'`, optional train-only resampling, and rank models by **Macro F1 & Fatal Recall**—not Accuracy alone | Phase 3 |
| `R-03` | **Data / ML** | **Data leakage** (accidentally keeping post-crash columns or fitting scalers before splitting) | Medium | High | Explicitly drop post-accident attributes; split train/val/test first; wrap preprocessing inside Scikit-learn `Pipeline` | Phase 3 |
| `R-04` | **Hospital Data** | **Incomplete, outdated, or inaccurate Hyderabad hospital metadata** (wrong coordinates, unverified emergency/trauma tags) | Medium | High | Manually cross-check curated CSV coordinates on OpenStreetMap; store `data_source` & `last_verified_date`; use `NULL` for unverified flags; support dry-run admin import | Phase 2 / 4 |
| `R-05` | **ML / DL** | **SHAP slowness or TensorFlow version conflicts** (especially `DeepExplainer` / `KernelExplainer` on CPU) | Medium | Medium | Pin tested versions in Phase 2; subsample small background dataset for SHAP; keep permutation/built-in feature importance as reliable fallback | Phase 2 / 3 |
| `R-06` | **Hardware / Perf** | **Slow training on student laptops** (Keras MLP, KNN prediction, or huge CSVs exceeding RAM) | Medium | Medium | Run training asynchronously in background; sample large CSVs responsibly if needed; keep dataset size reasonable for local dev | Phase 3 / 4 |
| `R-07` | **External Dependency** | **OpenStreetMap tile loading blocked or rate-limited** (e.g., offline viva room or heavy tile requests) | Low–Med | Medium | Display proper attribution; avoid bulk tile prefetching; test internet connectivity before viva and keep table view working even if map tiles fail | Phase 5 / 7 |
| `R-08` | **ML Quality** | **Overfitting on Decision Tree, Random Forest, or Neural Network** | Medium | Medium | Tune depth/regularization/dropout; use Early Stopping on Keras; compare train vs. validation scores | Phase 3 |
| `R-09` | **Security** | **Unsafe CSV upload or Excel formula injection on CSV export** | Low–Med | High | Strict file type/size checks, UUID storage filenames outside web root, sanitize cells starting with `= + - @` on export | Phase 4 / 6 |
| `R-10` | **Security** | **Broken access control** (hiding admin UI in React without protecting FastAPI routes) | Medium | High | Enforce JWT + `role == "admin"` checks in FastAPI dependencies and test negative cases with `pytest` | Phase 4 / 7 |
| `R-11` | **Scope Creep** | Trying to build live beds, CCTV vision, ambulance routing, or mobile apps before MVP works | High | High | Stick strictly to the Phase 1 approved scope; log extra ideas under "Future Work" in the final academic report | All Phases |
| `R-12` | **UX / Misuse** | **Users mistaking predictions for guaranteed emergency/medical advice** | Medium | High | Show persistent, plain-language disclaimers on predictions, hospital popups, and PDF reports directing real emergencies to 108 / 112 | Phase 5 / 6 |

---

## 2. Known System Limitations (Be Honest in Report & Viva)

1. **No Live Hospital Availability:** The system uses a **curated static CSV** stored in PostgreSQL. It cannot know real-time ICU beds, vacant beds, on-duty trauma surgeons, blood bank stock, or ambulance availability.
2. **Approximate Straight-Line Distance:** Using the **Haversine formula** computes straight-line distance ("as the crow flies"), ignoring Hyderabad road networks, flyovers, one-way lanes, water bodies (e.g., Hussain Sagar), and peak-hour traffic congestion. A hospital that looks closer in a straight line may take longer by road.
3. **Dataset Domain Gap (If Fallback Used):** If a non-Hyderabad or international public dataset is selected due to limited row-level Indian data, the severity model will reflect that region's road design, climate, vehicle mix (e.g., cars vs. two-wheelers/auto-rickshaws), and traffic rules—not necessarily Hyderabad's conditions.
4. **Static Historical Patterns:** Models learn patterns from historical snapshots and cannot automatically account for new highways, changed speed limits, festivals, or sudden extreme weather events unless retrained on updated data.
5. **Correlation, Not Causation (SHAP Caveat):** Local SHAP explanations show how features influenced *the trained model's mathematical prediction*, not proven real-world cause-and-effect for an individual crash.
6. **Single-Record Input Dependence:** Predictions are only as reliable as the inputs entered by the user; missing or guessed speeds/conditions reduce reliability.
7. **Academic Prototype Scale:** Designed for single-server local demonstration rather than city-wide production emergency dispatch with high-availability SLAs.

---

## 3. Ethical & Responsible AI Considerations

- **Decision-Support Only:** Clearly position the app as an **educational, analytical, and decision-support prototype**, never a replacement for trained first responders, doctors, police, or emergency dispatch services (`108` / `112` in India).
- **Avoid False Confidence:** Displaying **class probabilities** and **confusion matrices** (especially missed `Fatal` cases) prevents presenting an uncertain prediction as absolute fact.
- **Geographic & Socioeconomic Bias:** Accident reporting databases often under-report minor incidents and can skew toward specific urban corridors; highlight reporting bias when interpreting dataset hotspot charts.
- **Privacy Awareness:** User accounts store minimal personal data (`name`, `email`, hashed password). Users should avoid entering personally identifiable victim details (names, license plates, phone numbers) into free-text labels.
- **Attribution & Licensing:** Properly credit every public dataset, OpenStreetMap (`© OpenStreetMap contributors`), and open-source library used in later phases.

---

## 4. Explicit Out-of-Scope Boundaries

The following features are **intentionally excluded** from this project:
- Real-time hospital bed, ICU, ventilator, or emergency-room queue tracking.
- Live ambulance dispatch, GPS tracking, SMS/email emergency alerts, or 108/112 integration.
- Live CCTV/image-based crash detection or IoT vehicle telemetry ingestion.
- Automated scraping of private or restricted hospital websites.
- Medical triage diagnosis, treatment recommendations, or insurance/legal liability claims.
- Paid external APIs (e.g., Google Maps Directions, paid LLM APIs for explanations).

---

## 5. Decisions Tracker (Consolidated)

### 5.1 Approved Pre-Phase 2 Defaults (Resolved)

| ID | Decision | Relevant Doc | Approved Default |
| :--- | :--- | :--- | :--- |
| `OD-02` | Public vs. login-required predictions | [requirements.md](./requirements.md) | **Login required for all predictions**, history, recommendations, and reports |
| `OD-03` | Public landing page hospital map | [api-design.md](./api-design.md) | **Limited static Hyderabad hospital preview** on the public landing page |
| `OD-04` | Hospital ranking & capability flags | [system-architecture.md](./system-architecture.md) | **Distance-first ranking**; only **verified** emergency/trauma flags may be used as optional filters |
| `OD-05` | User prediction history deletion policy | [database-design.md](./database-design.md) | **Hard delete** user-owned prediction history, with safe handling of related records (`ON DELETE CASCADE` / `ON DELETE SET NULL`) |
| `OD-06` | Distance calculation method | [system-architecture.md](./system-architecture.md) | **Haversine straight-line distance** for the MVP |
| `OD-07` | PDF generation library | [system-architecture.md](./system-architecture.md) | **ReportLab** for PDF generation |
| `OD-09` | Report generation & delivery | [database-design.md](./database-design.md) | **Generate and stream reports on demand** (no permanent disk cache required) |

### 5.2 Still Unresolved Decisions (Keep Open Until Data Inspection)

| ID | Unresolved Decision | Relevant Doc | Next Action |
| :--- | :--- | :--- | :--- |
| `OD-01` | Exact public Indian dataset(s) selected — or documented fallback dataset if Indian CSVs lack sufficient row-level features | [ml-workflow.md](./ml-workflow.md) | Inspect candidate datasets in Phase 2; only expose verified features in the prediction form |
| `OD-08` | Exact Hyderabad pilot bounding-box coordinates (min/max lat & lng) | [system-architecture.md](./system-architecture.md) | Define once the curated Hyderabad hospital CSV is compiled and verified |
| `OD-10` | Final severity class count/mapping if the selected dataset cannot cleanly support `Slight` / `Serious` / `Fatal` | [ml-workflow.md](./ml-workflow.md) | Inspect target labels in Phase 2 and document the final class mapping |

---

## 6. Phase 1 Completion Check

- No application code, package installations, dataset downloads, scaffolding, or Git configuration were created in Phase 1.
- No model accuracy scores, hospital bed counts, or unverified dataset claims were invented.
