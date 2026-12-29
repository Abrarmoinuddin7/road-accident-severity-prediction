"""Reproducible Phase 4 training, evaluation, SHAP explainability, and artifact saver."""

from __future__ import annotations

import json
import os
import random
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shap
import tensorflow as tf
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.utils.class_weight import compute_class_weight

from .data import (
    CATEGORICAL_FEATURES,
    CLASS_LABELS,
    CORE_FEATURES,
    INDEX_TO_CLASS_LABEL,
    NUMERIC_FEATURES,
    PROJECT_ROOT,
    build_feature_matrix_and_target,
    load_config,
    split_stratified_70_15_15,
    validate_and_load_raw,
)
from .eda import run_eda
from .preprocessing import build_preprocessor


def set_all_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    tf.keras.utils.set_random_seed(seed)


def evaluate_predictions(
    y_true: np.ndarray, y_pred: np.ndarray, y_proba: np.ndarray | None
) -> dict[str, Any]:
    """Compute complete multi-class metrics with per-class precision/recall/F1."""
    report = classification_report(
        y_true,
        y_pred,
        labels=[0, 1, 2],
        target_names=list(CLASS_LABELS),
        output_dict=True,
        zero_division=0,
    )
    metrics: dict[str, Any] = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision_macro": round(
            float(precision_score(y_true, y_pred, average="macro", zero_division=0)), 4
        ),
        "recall_macro": round(
            float(recall_score(y_true, y_pred, average="macro", zero_division=0)), 4
        ),
        "f1_macro": round(
            float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4
        ),
        "f1_weighted": round(
            float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4
        ),
        "roc_auc_ovr": None,
        "per_class": {
            lbl: {
                "precision": round(float(report[lbl]["precision"]), 4),
                "recall": round(float(report[lbl]["recall"]), 4),
                "f1": round(float(report[lbl]["f1-score"]), 4),
                "support": int(report[lbl]["support"]),
            }
            for lbl in CLASS_LABELS
        },
        "confusion_matrix": {
            "labels": list(CLASS_LABELS),
            "matrix": confusion_matrix(y_true, y_pred, labels=[0, 1, 2]).tolist(),
        },
    }
    if y_proba is not None and y_proba.shape[1] == 3:
        try:
            metrics["roc_auc_ovr"] = round(
                float(roc_auc_score(y_true, y_proba, multi_class="ovr", average="macro")),
                4,
            )
        except ValueError:
            metrics["roc_auc_ovr"] = None
    return metrics


def build_keras_mlp(input_dim: int, seed: int) -> tf.keras.Model:
    """Build CPU-friendly regularized tabular MLP with 3-class softmax output."""
    tf.keras.utils.set_random_seed(seed)
    reg = tf.keras.regularizers.l2(1e-4)
    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(input_dim,), name="core_features"),
            tf.keras.layers.Dense(128, activation="relu", kernel_regularizer=reg),
            tf.keras.layers.Dropout(0.30),
            tf.keras.layers.Dense(64, activation="relu", kernel_regularizer=reg),
            tf.keras.layers.Dropout(0.25),
            tf.keras.layers.Dense(32, activation="relu"),
            tf.keras.layers.Dense(3, activation="softmax", name="severity_probs"),
        ],
        name="stats19_tabular_mlp",
    )
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def _plot_comparison_and_cms(
    test_results: dict[str, dict[str, Any]], reports_dir: Path
) -> None:
    names = list(test_results.keys())
    f1_macro = [test_results[n]["f1_macro"] for n in names]
    fatal_rec = [test_results[n]["per_class"]["Fatal"]["recall"] for n in names]
    serious_rec = [test_results[n]["per_class"]["Serious"]["recall"] for n in names]
    acc = [test_results[n]["accuracy"] for n in names]

    x = np.arange(len(names))
    w = 0.20
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.bar(x - 1.5 * w, f1_macro, w, label="Macro F1", color="#2c3e50")
    ax.bar(x - 0.5 * w, fatal_rec, w, label="Fatal Recall", color="#c0392b")
    ax.bar(x + 0.5 * w, serious_rec, w, label="Serious Recall", color="#e67e22")
    ax.bar(x + 1.5 * w, acc, w, label="Accuracy", color="#3498db")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right")
    ax.set_ylim(0, 1.0)
    ax.set_ylabel("Score")
    ax.set_title("Model Comparison on Untouched Test Set (UK STATS19 2022, n=15,901)")
    ax.legend()
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports_dir / "model_comparison.png", dpi=140)
    plt.close(fig)

    # Confusion matrices grid
    cols = 3
    rows = 2
    fig, axes = plt.subplots(rows, cols, figsize=(12.5, 7.6))
    axes_flat = axes.ravel()
    for ax_i, name in zip(axes_flat, names, strict=False):
        cm = np.array(test_results[name]["confusion_matrix"]["matrix"])
        im = ax_i.imshow(cm, cmap="Blues")
        ax_i.set_title(name, fontsize=10, fontweight="bold")
        ax_i.set_xticks([0, 1, 2])
        ax_i.set_yticks([0, 1, 2])
        ax_i.set_xticklabels(CLASS_LABELS, fontsize=8)
        ax_i.set_yticklabels(CLASS_LABELS, fontsize=8)
        ax_i.set_xlabel("Predicted", fontsize=8)
        ax_i.set_ylabel("Actual", fontsize=8)
        for r_idx in range(3):
            for c_idx in range(3):
                ax_i.text(
                    c_idx,
                    r_idx,
                    f"{cm[r_idx, c_idx]:,}",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="white" if cm[r_idx, c_idx] > cm.max() * 0.55 else "black",
                )
        fig.colorbar(im, ax=ax_i, fraction=0.046, pad=0.04)
    for ax_unused in axes_flat[len(names) :]:
        ax_unused.axis("off")
    fig.suptitle("Confusion Matrices — Untouched Test Set (Fatal / Serious / Slight)")
    fig.tight_layout()
    fig.savefig(reports_dir / "confusion_matrices.png", dpi=140)
    plt.close(fig)


def run_shap_analysis(
    *,
    selected_name: str,
    selected_model: Any,
    selected_family: str,
    X_train_t: np.ndarray,
    X_test_t: np.ndarray,
    feature_names: list[str],
    reports_dir: Path,
    shap_dir: Path,
    seed: int,
) -> dict[str, Any]:
    """Compute global & summary SHAP values using an explainer suited to the winning model."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    shap_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    bg_idx = rng.choice(len(X_train_t), size=min(100, len(X_train_t)), replace=False)
    sample_idx = rng.choice(len(X_test_t), size=min(300, len(X_test_t)), replace=False)
    X_bg = X_train_t[bg_idx]
    X_sample = X_test_t[sample_idx]

    explainer_name = ""
    if selected_name == "Random Forest":
        explainer = shap.TreeExplainer(selected_model)
        sv = explainer.shap_values(X_sample)
        explainer_name = "TreeExplainer"
    elif selected_name == "Logistic Regression":
        explainer = shap.LinearExplainer(selected_model, X_bg)
        sv = explainer.shap_values(X_sample)
        explainer_name = "LinearExplainer"
    elif selected_name == "HistGradientBoosting":
        # TreeExplainer supports sklearn HistGradientBoostingClassifier cleanly on multi-class;
        # fall back to PermutationExplainer if version raises.
        try:
            explainer = shap.TreeExplainer(selected_model)
            sv = explainer.shap_values(X_sample)
            explainer_name = "TreeExplainer"
        except (TypeError, ValueError, RuntimeError):
            explainer = shap.Explainer(selected_model.predict_proba, X_bg)
            sv = explainer(X_sample[:120]).values
            X_sample = X_sample[:120]
            explainer_name = "PermutationExplainer"
    else:
        # Keras MLP fallback
        explainer = shap.KernelExplainer(selected_model.predict, X_bg[:50])
        sv = explainer.shap_values(X_sample[:80], nsamples=100)
        X_sample = X_sample[:80]
        explainer_name = "KernelExplainer"

    # Normalize shape to list of 3 arrays [n_samples, n_features]
    if isinstance(sv, list):
        per_class_sv = [np.asarray(arr) for arr in sv]
    else:
        arr = np.asarray(sv)
        if arr.ndim == 3:  # (n_samples, n_features, n_classes)
            per_class_sv = [arr[:, :, c] for c in range(arr.shape[2])]
        else:
            raise ValueError(f"Unexpected SHAP values shape: {arr.shape}")

    mean_abs_overall = np.mean(
        [np.mean(np.abs(per_class_sv[c]), axis=0) for c in range(len(per_class_sv))],
        axis=0,
    )
    order = np.argsort(mean_abs_overall)[::-1]
    top_features = [
        {
            "feature": feature_names[i],
            "mean_abs_shap": round(float(mean_abs_overall[i]), 5),
            "mean_abs_shap_by_class": {
                CLASS_LABELS[c]: round(float(np.mean(np.abs(per_class_sv[c][:, i]))), 5)
                for c in range(len(per_class_sv))
            },
        }
        for i in order[:20]
    ]

    # Chart: Global top-15 SHAP importance
    top15 = top_features[:15][::-1]
    fig, ax = plt.subplots(figsize=(8.8, 5.4))
    ax.barh([d["feature"] for d in top15], [d["mean_abs_shap"] for d in top15], color="#2c3e50")
    ax.set_xlabel("Mean |SHAP value| (averaged across Fatal, Serious, Slight)")
    ax.set_title(f"Global Feature Importance (SHAP {explainer_name} — {selected_name})")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports_dir / "shap_global_importance.png", dpi=140)
    plt.close(fig)

    # Chart: Summary beeswarm plots for Fatal (class 0) and Serious (class 1)
    for class_idx, fname in [(0, "shap_summary_fatal.png"), (1, "shap_summary_serious.png")]:
        plt.figure(figsize=(9, 5.2))
        shap.summary_plot(
            per_class_sv[class_idx],
            X_sample,
            feature_names=feature_names,
            max_display=15,
            show=False,
        )
        plt.title(f"SHAP Summary — {CLASS_LABELS[class_idx]} Class ({selected_name})")
        plt.tight_layout()
        plt.savefig(reports_dir / fname, dpi=140, bbox_inches="tight")
        plt.close()

    # Single-row local explanation sample (first test row in subsample)
    row_contributions = sorted(
        [
            {"feature": feature_names[i], "shap_value": round(float(per_class_sv[0][0, i]), 5)}
            for i in range(len(feature_names))
        ],
        key=lambda d: abs(d["shap_value"]),
        reverse=True,
    )[:8]

    # Save compact SHAP background subset for future local explanations
    joblib.dump(
        {"background": X_bg, "feature_names": feature_names, "explainer_type": explainer_name},
        shap_dir / "shap_background_v1.joblib",
    )

    shap_meta = {
        "selected_model": selected_name,
        "selected_family": selected_family,
        "explainer_type": explainer_name,
        "background_rows": len(X_bg),
        "explained_test_sample_rows": len(X_sample),
        "top_features": top_features,
        "sample_local_explanation_fatal_class": row_contributions,
        "charts": [
            "ml/reports/shap_global_importance.png",
            "ml/reports/shap_summary_fatal.png",
            "ml/reports/shap_summary_serious.png",
        ],
        "limitation": (
            "SHAP values explain how input features influenced the trained UK STATS19 "
            "model's mathematical output on a stratified sample — they indicate "
            "correlation within the model, NOT real-world crash causation."
        ),
    }
    (reports_dir / "shap_summary.json").write_text(json.dumps(shap_meta, indent=2), encoding="utf-8")
    return shap_meta


def main() -> None:
    config = load_config()
    seed = int(config["random_seed"])
    set_all_seeds(seed)

    artifacts_dir = PROJECT_ROOT / config["artifacts_dir"]
    reports_dir = PROJECT_ROOT / config["reports_dir"]
    shap_dir = PROJECT_ROOT / config["shap_dir"]
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)
    shap_dir.mkdir(parents=True, exist_ok=True)

    print("=== STEP 1: DATASET VALIDATION ===")
    raw_df, validation_audit = validate_and_load_raw(config)
    print(f"Validated {validation_audit['rows']:,} rows x {validation_audit['columns']} cols (SHA-256 OK)")

    X, y = build_feature_matrix_and_target(raw_df, config["excluded_leakage_columns"])
    print(f"Derived X={X.shape}, y={y.shape} (strictly 12 core features, 0 leakage cols)")

    print("=== STEP 2: EDA ===")
    eda_summary = run_eda(raw_df, X, y, validation_audit, reports_dir)
    print(f"Generated 4 EDA charts + report (imbalance ratio: {eda_summary['imbalance_ratio_slight_to_fatal']}:1)")

    print("=== STEP 3: SPLIT & TRAIN-ONLY PREPROCESSING ===")
    X_train, X_val, X_test, y_train, y_val, y_test = split_stratified_70_15_15(X, y, seed=seed)
    preprocessor = build_preprocessor()
    X_train_t = preprocessor.fit_transform(X_train)
    X_val_t = preprocessor.transform(X_val)
    X_test_t = preprocessor.transform(X_test)
    feature_names = [str(f) for f in preprocessor.get_feature_names_out()]
    print(
        f"Split: train={len(X_train):,}, val={len(X_val):,}, test={len(X_test):,} | "
        f"transformed_features={len(feature_names)}"
    )

    joblib.dump(preprocessor, artifacts_dir / "preprocessor.joblib")

    # Compute balanced class weights strictly from y_train
    classes = np.array([0, 1, 2])
    cw_vals = compute_class_weight(class_weight="balanced", classes=classes, y=y_train.to_numpy())
    class_weight_dict = {int(c): float(w) for c, w in zip(classes, cw_vals, strict=True)}
    print(f"Train class weights (balanced): { {CLASS_LABELS[k]: round(v, 3) for k, v in class_weight_dict.items()} }")

    models_spec: dict[str, tuple[str, Any, str]] = {
        "Dummy Baseline": (
            "sklearn",
            DummyClassifier(strategy="most_frequent"),
            "dummy_classifier.joblib",
        ),
        "Logistic Regression": (
            "sklearn",
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=seed),
            "logistic_regression.joblib",
        ),
        "Random Forest": (
            "sklearn",
            RandomForestClassifier(
                n_estimators=200,
                max_depth=14,
                min_samples_leaf=10,
                class_weight="balanced_subsample",
                random_state=seed,
                n_jobs=-1,
            ),
            "random_forest.joblib",
        ),
        "HistGradientBoosting": (
            "sklearn",
            HistGradientBoostingClassifier(
                max_iter=200,
                learning_rate=0.08,
                max_depth=8,
                min_samples_leaf=30,
                class_weight="balanced",
                random_state=seed,
            ),
            "hist_gradient_boosting.joblib",
        ),
    }

    trained_models: dict[str, tuple[str, Any, str]] = {}
    val_metrics_all: dict[str, dict[str, Any]] = {}
    test_metrics_all: dict[str, dict[str, Any]] = {}
    timings: dict[str, float] = {}

    print("\n=== STEP 4: CLASSICAL ML TRAINING ===")
    y_train_np = y_train.to_numpy()
    y_val_np = y_val.to_numpy()
    y_test_np = y_test.to_numpy()

    for name, (family, model, fname) in models_spec.items():
        t0 = time.perf_counter()
        model.fit(X_train_t, y_train_np)
        dur = round(time.perf_counter() - t0, 2)
        timings[name] = dur

        val_pred = model.predict(X_val_t)
        val_proba = model.predict_proba(X_val_t)
        val_metrics_all[name] = evaluate_predictions(y_val_np, val_pred, val_proba)

        test_pred = model.predict(X_test_t)
        test_proba = model.predict_proba(X_test_t)
        test_metrics_all[name] = evaluate_predictions(y_test_np, test_pred, test_proba)

        joblib.dump(model, artifacts_dir / fname)
        trained_models[name] = (family, model, fname)
        print(
            f"  {name:22s} | {dur:6.2f}s | val_f1_macro={val_metrics_all[name]['f1_macro']:.4f} "
            f"| test_f1_macro={test_metrics_all[name]['f1_macro']:.4f} "
            f"| fatal_rec={test_metrics_all[name]['per_class']['Fatal']['recall']:.4f} "
            f"| serious_rec={test_metrics_all[name]['per_class']['Serious']['recall']:.4f} "
            f"| acc={test_metrics_all[name]['accuracy']:.4f}"
        )

    print("\n=== STEP 5: DEEP LEARNING (KERAS TABULAR MLP, CPU) ===")
    mlp_devices = [d.device_type for d in tf.config.list_physical_devices()]
    print(f"Detected TF physical devices: {mlp_devices}")
    mlp = build_keras_mlp(X_train_t.shape[1], seed=seed)
    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss", patience=4, restore_best_weights=True
        )
    ]
    t0 = time.perf_counter()
    history = mlp.fit(
        X_train_t.astype("float32"),
        y_train_np,
        validation_data=(X_val_t.astype("float32"), y_val_np),
        epochs=25,
        batch_size=256,
        class_weight=class_weight_dict,
        callbacks=callbacks,
        verbose=0,
    )
    mlp_dur = round(time.perf_counter() - t0, 2)
    timings["Keras MLP"] = mlp_dur
    mlp_epochs = len(history.history["loss"])

    val_proba_mlp = mlp.predict(X_val_t.astype("float32"), verbose=0)
    val_pred_mlp = np.argmax(val_proba_mlp, axis=1)
    val_metrics_all["Keras MLP"] = evaluate_predictions(y_val_np, val_pred_mlp, val_proba_mlp)

    test_proba_mlp = mlp.predict(X_test_t.astype("float32"), verbose=0)
    test_pred_mlp = np.argmax(test_proba_mlp, axis=1)
    test_metrics_all["Keras MLP"] = evaluate_predictions(y_test_np, test_pred_mlp, test_proba_mlp)

    mlp_file = "keras_mlp.keras"
    mlp.save(artifacts_dir / mlp_file)
    trained_models["Keras MLP"] = ("tensorflow", mlp, mlp_file)
    print(
        f"  {'Keras MLP':22s} | {mlp_dur:6.2f}s (epochs={mlp_epochs}) "
        f"| val_f1_macro={val_metrics_all['Keras MLP']['f1_macro']:.4f} "
        f"| test_f1_macro={test_metrics_all['Keras MLP']['f1_macro']:.4f} "
        f"| fatal_rec={test_metrics_all['Keras MLP']['per_class']['Fatal']['recall']:.4f} "
        f"| serious_rec={test_metrics_all['Keras MLP']['per_class']['Serious']['recall']:.4f} "
        f"| acc={test_metrics_all['Keras MLP']['accuracy']:.4f}"
    )

    # Select best model strictly on VALIDATION Macro F1 (never peek at test set for selection!)
    non_dummy = [n for n in trained_models if n != "Dummy Baseline"]
    selected_name = max(non_dummy, key=lambda n: val_metrics_all[n]["f1_macro"])
    selected_family, selected_model, selected_file = trained_models[selected_name]
    print(
        f"\n=== STEP 6: SELECTED MODEL (by Validation Macro F1) ===\n"
        f"Selected: {selected_name} ({selected_family}) -> {selected_file} "
        f"(val_f1_macro={val_metrics_all[selected_name]['f1_macro']:.4f}, "
        f"test_f1_macro={test_metrics_all[selected_name]['f1_macro']:.4f})"
    )

    _plot_comparison_and_cms(test_metrics_all, reports_dir)

    print("\n=== STEP 7: SHAP EXPLAINABILITY ===")
    shap_meta = run_shap_analysis(
        selected_name=selected_name,
        selected_model=selected_model,
        selected_family=selected_family,
        X_train_t=X_train_t,
        X_test_t=X_test_t,
        feature_names=feature_names,
        reports_dir=reports_dir,
        shap_dir=shap_dir,
        seed=seed,
    )
    print(f"SHAP explainer={shap_meta['explainer_type']} | top feature={shap_meta['top_features'][0]['feature']}")

    # --- STEP 8: SAVE VERSIONED ARTIFACTS (NO SECRETS) ---
    feature_schema_payload = {
        "schema_version": "stats19-2022-core-12",
        "core_features": list(CORE_FEATURES),
        "numeric_features": list(NUMERIC_FEATURES),
        "categorical_features": list(CATEGORICAL_FEATURES),
        "transformed_feature_names": feature_names,
        "transformed_feature_count": len(feature_names),
    }
    class_mapping_payload = {
        "target_column": "collision_severity",
        "raw_target_to_index": {"1": 0, "2": 1, "3": 2},
        "index_to_label": {str(k): v for k, v in INDEX_TO_CLASS_LABEL.items()},
        "ordered_labels": list(CLASS_LABELS),
    }
    evaluation_payload = {
        "split_sizes": {
            "train": len(X_train),
            "val": len(X_val),
            "test": len(X_test),
        },
        "train_class_weights": {CLASS_LABELS[k]: round(v, 4) for k, v in class_weight_dict.items()},
        "training_duration_sec": timings,
        "keras_epochs_run": mlp_epochs,
        "keras_devices": mlp_devices,
        "validation_metrics": val_metrics_all,
        "test_metrics": test_metrics_all,
        "selected_model": selected_name,
        "selection_criterion": "highest_validation_f1_macro_excluding_dummy",
    }
    metadata_payload = {
        "version": config["version"],
        "trained_at_utc": datetime.now(UTC).isoformat(),
        "random_seed": seed,
        "dataset_path": config["dataset_path"],
        "dataset_sha256": validation_audit["sha256"],
        "selected_model_name": selected_name,
        "selected_model_family": selected_family,
        "selected_model_file": selected_file,
        "preprocessor_file": "preprocessor.joblib",
        "feature_schema_file": "feature_schema.json",
        "class_mapping_file": "class_mapping.json",
        "evaluation_metrics_file": "evaluation_metrics.json",
        "shap_explainer_type": shap_meta["explainer_type"],
        "geographic_limitation": config["geographic_limitation"],
        "validated_for_india": False,
    }

    (artifacts_dir / "feature_schema.json").write_text(
        json.dumps(feature_schema_payload, indent=2), encoding="utf-8"
    )
    (artifacts_dir / "class_mapping.json").write_text(
        json.dumps(class_mapping_payload, indent=2), encoding="utf-8"
    )
    (artifacts_dir / "training_config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    (artifacts_dir / "evaluation_metrics.json").write_text(
        json.dumps(evaluation_payload, indent=2), encoding="utf-8"
    )
    (artifacts_dir / "model_metadata.json").write_text(
        json.dumps(metadata_payload, indent=2), encoding="utf-8"
    )
    (reports_dir / "evaluation_metrics.json").write_text(
        json.dumps(evaluation_payload, indent=2), encoding="utf-8"
    )
    print(f"\nALL ARTIFACTS SAVED CLEANLY TO: {artifacts_dir}")


if __name__ == "__main__":
    main()
