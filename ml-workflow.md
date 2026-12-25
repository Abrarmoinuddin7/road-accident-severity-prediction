# Machine Learning & Deep Learning Workflow

**Project Title:** Road Accident Severity Prediction and Hospital Recommendation Using Machine Learning and Deep Learning  
**Phase:** Phase 1 — Planning & Documentation  
**Pilot Region:** Hyderabad, Telangana, India  
**Status:** Design Specification (**No datasets downloaded, no models trained, and no accuracy/metrics reported yet.**)

> **Related Documents:**  
> [Requirements](./requirements.md) · [System Architecture](./system-architecture.md) · [Database Design](./database-design.md) · [API Design](./api-design.md) · [Risks & Limitations](./risks-and-limitations.md)

---

## 1. End-to-End ML/DL Pipeline Overview

```mermaid
flowchart TD
    A["1. Dataset Acquisition & Review (India first; fallback if needed)"] --> B["2. Schema Inspection & Data Quality Checks"]
    B --> C["3. Severity Label Mapping (Prefer: Slight / Serious / Fatal)"]
    C --> D["4. Stratified Train / Validation / Test Split (Prevent Data Leakage)"]
    D --> E["5. Preprocessing Fit on Train Set Only (Impute, Encode, Scale)"]
    E --> F["6. Class Imbalance Handling (Train Set Only)"]
    F --> G1["Scikit-learn Models: DT, RF, AdaBoost, KNN, Naive Bayes"]
    F --> G2["TensorFlow/Keras: Tabular Neural Network (MLP)"]
    G1 --> H["7. Evaluation on Held-Out Test Set (Shared Metrics & Confusion Matrix)"]
    G2 --> H
    H --> I["8. Explainability (Global Importance & Local SHAP)"]
    I --> J["9. Artifact Serialization & Admin Active Model Selection"]
    J --> K["10. Live Prediction API + Plain-Language Explanation"]
```

---

## 2. Dataset Strategy (India First, Fallback Allowed)

Per the approved Phase 1 decision, the team will **evaluate public Indian road accident datasets first** and consider other public international datasets only if Indian sources lack sufficient row-level features to meaningfully support Project Objective 1 (evaluating candidate attributes such as weather, road conditions, traffic, speed, time, and location—**without assuming any specific column exists until inspected**).

### 2.1 Candidate Dataset Evaluation Checklist

Before selecting a final dataset in Phase 2/3, every candidate CSV must be checked against these criteria:

| Criterion | Why It Matters |
| :--- | :--- |
| **Row-level records** (not just yearly city totals) | ML models need individual accident instances, not summary tables |
| **Target severity label** | Must cleanly map to `Slight`, `Serious`, and `Fatal` (or clearly documented alternative) |
| **Feature coverage** | Presence of weather, road condition, lighting, traffic/road type, speed limit, time/date, and location |
| **Geographic relevance** | Hyderabad / Telangana / India preferred; note domain gap if using non-Indian fallback |
| **Sample size & class counts** | Enough `Fatal` and `Serious` samples for reliable stratified splitting |
| **Missingness & data quality** | Acceptable missing-value percentage without heavy fabrication |
| **License & citation clarity** | Publicly accessible and permitted for academic use |

### 2.2 Public Dataset Categories to Investigate in Phase 2/3

> **Important Honesty Note:** No datasets have been downloaded or inspected yet in Phase 1. Final row counts, exact column names, and suitability must be verified directly after download—never assumed.

| Priority | Source Category | Typical Notes to Verify | Possible Limitations |
| :-: | :--- | :--- | :--- |
| **1 (Primary)** | **Public Indian Government Portals** (e.g., Open Government Data Platform `data.gov.in`, Telangana Open Data Portal, MoRTH published reports) | Check whether downloadable CSVs contain *incident-level* records or *state/city aggregates*; check Hyderabad coverage | Many official Indian releases are yearly/monthly aggregated summaries rather than row-level ML datasets |
| **1 (Primary)** | **Academic / Community Indian Datasets** (e.g., Kaggle / research repositories hosting Indian or city-level road accident CSVs) | Verify original source, license, collection year, missing values, and whether values are real vs. synthetic | Some community CSVs lack coordinates, speed, or traffic features, or are synthetically generated (must flag clearly if used!) |
| **2 (Fallback)** | **Well-Known International Public Datasets** (e.g., UK DfT Road Safety / STATS19, US Accidents) | Strong row-level granularity with weather, road surface, lighting, speed limit, time, coordinates, and severity | **Geographic transfer limitation:** UK/US road conditions, vehicle mix, and traffic laws differ significantly from Hyderabad, India — must be explicitly disclosed if used as fallback |

### 2.3 Hybrid Note on Hyderabad Pilot Location
If an international fallback dataset or non-Hyderabad Indian dataset is selected for ML training because no rich Hyderabad row-level CSV exists publicly, the project **must**:
1. Document clearly in the UI and final report that the **severity model** was trained on the verified dataset's region while the **hospital map** demonstrates the **Hyderabad pilot area**.
2. Avoid claiming local Hyderabad predictive validity without local Hyderabad training data.

---

## 3. Target Severity Label Mapping

The preferred target schema has **three ordered severity classes**:

| Canonical Class | Meaning | Typical Raw Labels to Map *(Example Patterns — Verify Against Actual CSV)* |
| :--- | :--- | :--- |
| **`Slight`** | Minor injury or property-damage/minor incident | `Slight`, `Minor`, `Minor Injury`, `Low`, `Level 1`, `Damage Only` *(check carefully whether property-damage-only should merge or be separate)* |
| **`Serious`** | Hospitalization or severe non-fatal injury | `Serious`, `Grievous`, `Grievous Injury`, `Major`, `Moderate-High`, `Level 2–3` |
| **`Fatal`** | Accident resulting in fatality | `Fatal`, `Killed`, `Death`, `Severe/Fatal` |

**Rules for Mapping:**
- Never silently merge incompatible labels; store the exact mapping dictionary inside `datasets.severity_mapping` in PostgreSQL.
- If a dataset only supports **binary** labels (e.g., Minor vs. Severe) or **4-class** labels (e.g., US severity 1–4), document the exact mapping choice and rationale before training.
- Always inspect class distribution **before** deciding whether to merge very rare classes.

---

## 4. Data Preprocessing & Feature Engineering

### 4.1 Candidate Feature Groups (Verify Against Selected Dataset)

> **Strict Form & Feature Rule:** The groups below are **candidate examples only**. Do **not** assume `weather`, `speed`, `traffic`, `lighting`, or any specific column exists until the selected dataset is inspected in Phase 2 (`OD-01`). The frontend prediction form must render **only the verified features actually present in the selected dataset and used by the active trained model**.

| Feature Group | Examples *(Include Only If Verified in Dataset)* | Preprocessing Plan |
| :--- | :--- | :--- |
| **Weather** | Clear, Rain, Fog, Haze, Humidity, Visibility | Categorical: impute missing with `"Unknown"` or mode → One-Hot Encoding; Numeric: median imputation → scaling |
| **Road Conditions** | Surface (Dry/Wet), Road Type, Junction/Intersection, Surface Quality | Categorical: imputation + One-Hot Encoding (handle unseen categories safely with `ignore`) |
| **Lighting / Environment** | Daylight, Darkness (lit/unlit), Dawn/Dusk | Categorical: imputation + One-Hot Encoding |
| **Traffic & Speed** | Traffic density/level, Speed limit, Vehicle count | Numeric: median imputation, outlier sanity checks (flag impossible speeds), scaling |
| **Time & Calendar** | Hour of day, Day of week, Month, Weekend flag | Extract hour/day/month; consider cyclical encoding (`sin`/`cos`) for hour/month or readable time buckets (Morning, Afternoon, Evening, Night) |
| **Location** | Latitude, Longitude, Urban/Rural, Zone/Area | Validate coordinates; avoid memorizing exact rare addresses (risk of overfitting). Consider clustering/zones or keeping coordinates only if evaluated carefully |

### 4.2 Data Leakage Prevention (Crucial Beginner Rule)
**Data leakage** happens when information from the test set accidentally sneaks into training, producing misleadingly high scores. To prevent it:
1. **Drop post-accident columns** that would *never* be known before predicting severity (e.g., `number_of_fatalities`, `ambulance_response_time`, `hospital_name`, `police_case_outcome`).
2. **Split FIRST, preprocess SECOND:** Divide data into Train / Validation / Test sets *before* computing means, medians, scalers, encoders, or resampling.
3. **Fit transformers ONLY on the training set** using a Scikit-learn `Pipeline` / `ColumnTransformer`; call `.transform()` (not `.fit_transform()`) on validation and test sets.
4. **Never resample the test set:** Keep validation and test sets representative of the real-world class distribution.

### 4.3 Train / Validation / Test Split Strategy
- Use **stratified splitting** so `Slight`, `Serious`, and `Fatal` keep the same percentage in every split.
- **Suggested baseline split:** `70%` Train / `15%` Validation / `15%` Test (or `80%` Train / `20%` Test with stratified k-fold cross-validation for classical ML, plus a held-out validation slice during Keras neural network early stopping).
- Save a fixed `random_seed` (e.g., recorded in `model_runs.random_seed`) so all 6 models are trained and evaluated on the **exact same splits**.

### 4.4 Handling Class Imbalance
Real-world accident datasets almost always have far more `Slight` accidents than `Fatal` accidents. A lazy model could predict `Slight` every time and still get a high raw accuracy—while missing fatal crashes completely!

Planned strategies to test *on the training set only*:
1. **Class Weights (`class_weight='balanced'`)** — Penalizes mistakes on rare classes (`Fatal`/`Serious`) more heavily during training. Simple, fast, and avoids inventing synthetic rows.
2. **Optional SMOTE / Oversampling** — Compare against class weights if minority recall stays weak (never apply to validation/test sets; be careful when mixing numeric and One-Hot categorical features—e.g., consider `SMOTE-NC` if needed).
3. **Threshold / Metric Focus** — Prioritize **Macro F1-score** and **Recall on `Serious`/`Fatal`** alongside overall Accuracy.

---

## 5. Model Comparison Plan

All six models will consume the same cleaned dataset splits and be saved into `model_runs` under a shared `training_batch_id`.

### 5.1 Classical Machine Learning (`Scikit-learn`)

| Model | Beginner-Friendly Explanation | Key Strengths | Key Limitations | Notable Tuning / Prep |
| :--- | :--- | :--- | :--- | :--- |
| **Decision Tree** | Learns a flowchart of if/else rules on features | Easy to interpret and visualize; handles nonlinear rules | Prone to overfitting without depth limits | Tune `max_depth`, `min_samples_split`, `class_weight` |
| **Random Forest** | Combines many Decision Trees and averages their votes | Strong tabular baseline; handles noise well; provides feature importance | Larger memory footprint; slower SHAP than single trees | Tune `n_estimators`, `max_depth`, `class_weight` |
| **AdaBoost** | Trains weak learners sequentially, focusing more on previously misclassified cases | Reduces bias; often strong on structured data | Sensitive to noisy labels/outliers | Tune `n_estimators`, `learning_rate`, base tree depth |
| **K-Nearest Neighbors (KNN)** | Predicts severity from the `k` most similar past accidents | Intuitive distance-based baseline | Slow at prediction time on big datasets; sensitive to feature scaling and high dimensions | Requires feature scaling; tune `n_neighbors`, `weights` |
| **Naive Bayes** | Applies probability theory assuming features act roughly independently | Extremely fast to train and infer; lightweight baseline | Independence assumption rarely holds strictly; mix of continuous/binary features needs care | Choose variant carefully (e.g., GaussianNB for continuous / ComplementNB or CategoricalNB after preprocessing) |

### 5.2 Deep Learning (`TensorFlow / Keras`)

| Aspect | Baseline Tabular Neural Network (MLP) Design |
| :--- | :--- |
| **Why an MLP?** | Multilayer Perceptron (dense neural network) is the standard deep learning architecture for tabular CSV features. (CNNs/RNNs are meant for images/sequences, not standalone road-condition rows.) |
| **Input Layer** | Matches preprocessed numeric + encoded feature vector length |
| **Hidden Layers** | Conceptual starter: 2–3 `Dense` layers (e.g., decreasing widths such as `128 → 64 → 32`) with `ReLU` activation |
| **Regularization** | `BatchNormalization` and/or `Dropout` to reduce overfitting on tabular data |
| **Output Layer** | `Softmax` with `num_classes` neurons (e.g., 3 for `Slight`, `Serious`, `Fatal`) |
| **Loss Function** | `sparse_categorical_crossentropy` (integer labels) or `categorical_crossentropy` (one-hot labels) with optional class weights |
| **Optimizer** | `Adam` (with configurable learning rate) |
| **Callbacks** | `EarlyStopping` (stop when validation loss stops improving, restore best weights) and optional `ReduceLROnPlateau` |
| **Scaling Requirement** | Strict numerical standardization (`StandardScaler`) on numeric inputs is essential for stable neural network training |

---

## 6. Evaluation Metrics & Comparison Template

> **No Fabricated Results:** The table below intentionally contains placeholders (`TBD`) because training has **not** occurred in Phase 1.

| Metric | Why It Matters for Accident Severity | Formula / Idea (Plain Language) |
| :--- | :--- | :--- |
| **Accuracy** | Overall % of correct predictions | Helpful for overview, *misleading alone* on imbalanced accident data |
| **Precision (Macro & Weighted)** | How often a predicted severity class is actually correct | Prevents false alarms for `Fatal`/`Serious` |
| **Recall (Macro & Per-Class)** | How many real `Fatal`/`Serious` accidents were caught | Critical safety metric—missing a `Fatal` case is costlier than over-estimating |
| **F1-Score (Macro & Weighted)** | Harmonic balance of Precision and Recall | **Primary ranking metric** (especially Macro F1, which gives equal weight to rare classes) |
| **Confusion Matrix** | Shows exact class-by-class mix-ups | Reveals whether `Fatal` cases are mistakenly predicted as `Slight` |
| **ROC-AUC (One-vs-Rest)** | Ranking quality across probability thresholds | Evaluated where calibrated class probabilities exist |
| **Training & Inference Time** | Practical usability on student hardware | Tracks how long training and single predictions take |

### Planned Comparison Matrix (Empty Template — Populate Only After Real Runs)

| Model | Accuracy | Precision (Macro) | Recall (Macro) | F1 (Macro) | F1 (Weighted) | Fatal Recall | ROC-AUC (OvR) | Train Time (s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Decision Tree | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| Random Forest | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| AdaBoost | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| KNN | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| Naive Bayes | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |
| Neural Network (Keras MLP) | TBD | TBD | TBD | TBD | TBD | TBD | TBD | TBD |

---

## 7. Local / Offline Explainability Plan (Feature Importance & SHAP)

Per the approved decision, explainability must work **locally and offline** using **feature importance** and **SHAP** (no external paid LLM APIs required).

### 7.1 What Are Feature Importance and SHAP? (Beginner Guide)
- **Global Feature Importance** answers: *"Across the entire dataset, which inputs generally matter most to the model?"* (e.g., native importance for Decision Tree/Random Forest/AdaBoost, or **permutation importance** for KNN, Naive Bayes, and Neural Networks).
- **SHAP (SHapley Additive exPlanations)** answers: *"For THIS specific accident input, which conditions pushed the prediction toward Serious/Fatal vs. Slight, and by how much?"*

### 7.2 Explainer Strategy by Model Family

| Model | Primary Local Explainer | Global Importance Method | Performance Note |
| :--- | :--- | :--- | :--- |
| **Decision Tree / Random Forest** | `shap.TreeExplainer` | Built-in feature importance / mean abs SHAP | Fast on CPU |
| **AdaBoost** | `shap.KernelExplainer` or `Permutation` fallback *(TreeExplainer support varies by sklearn version)* | Built-in feature importance | Subsample background dataset (e.g., 50–100 rows) to keep latency reasonable |
| **KNN / Naive Bayes** | `shap.KernelExplainer` (small background summary via k-means/sample) | Permutation importance | Keep background sample small so explanations return quickly |
| **Keras Neural Network (MLP)** | `shap.DeepExplainer` / `GradientExplainer` (or `KernelExplainer` fallback if version compatibility issues occur) | Permutation importance or mean abs SHAP | Verify TensorFlow + SHAP compatibility early in Phase 3 |

### 7.3 Plain-Language Explanation Templates
Because raw SHAP numbers (e.g., `+0.18` on `Weather_Fog`) can confuse beginners, the backend will translate the top 3–5 feature contributions into short, factual sentences using **deterministic templates**:
- Example *pattern* (illustrative format only, not a real output):  
  `"Top factors pushing the prediction toward [Predicted Class]: [Feature A = Value], [Feature B = Value]. Factors pulling away from it: [Feature C = Value]."`
- Note that SHAP shows **model correlation/contribution**, **not** real-world medical or legal causation.

---

## 8. Model Serialization, Versioning & Selection

- Save **every** model together with its **exact fitted preprocessor** (`ColumnTransformer` / `Pipeline`) so inference never mismatches column order or scaling.
- Recommended storage format:
  - Scikit-learn models & preprocessors: `joblib` inside `storage/models/<model_run_id>/`.
  - Keras Neural Network: native Keras format (`.keras`) inside `storage/models/<model_run_id>/`.
  - Background sample for SHAP (small compressed snapshot of train rows): saved per `training_batch_id`.
- Admin chooses which completed model run becomes `is_active_model = true` inside PostgreSQL. Model selection should consider **both** Macro F1 / Fatal Recall **and** interpretability/inference speed—not just accuracy alone.
- **Re-activating an older model** is supported safely because artifacts remain versioned by ID.

---

## 9. Planned ML Validation & Sanity Checks
Before any model is allowed to become active:
1. Confirm no `NaN`/infinite predictions on sample valid inputs.
2. Verify predicted probabilities sum to `~1.0` (for probabilistic models).
3. Verify deterministic reproducibility when re-run with the same `random_seed`.
4. Test edge-case inputs (extreme speeds, unseen categories, boundary coordinates).
5. Confirm preprocessing runs identically in batch evaluation and single-row API prediction.
6. Confirm the active model's exposed form schema (`GET /predictions/form-schema`) contains **only** features verified in the training dataset and actually consumed by the trained model (no unverified placeholder fields).
