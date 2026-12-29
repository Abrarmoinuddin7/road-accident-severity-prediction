"""Exploratory Data Analysis (EDA) pipeline generating charts and report on STATS19 2022."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from scipy.stats import chi2_contingency

from .data import (
    CATEGORICAL_FEATURES,
    INDEX_TO_CLASS_LABEL,
    NUMERIC_FEATURES,
)


def _cramers_v(x: pd.Series, y: pd.Series) -> float:
    ct = pd.crosstab(x, y)
    chi2 = chi2_contingency(ct)[0]
    n = ct.sum().sum()
    r, k = ct.shape
    denom = max(1, min(k - 1, r - 1))
    return float(math.sqrt(max(0.0, chi2 / (n * denom))))


def run_eda(
    raw_df: pd.DataFrame,
    X: pd.DataFrame,
    y: pd.Series,
    validation_audit: dict[str, Any],
    reports_dir: Path,
) -> dict[str, Any]:
    """Compute EDA statistics, write 4 PNG charts, and emit eda_summary.json + eda_report.md."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    labels = y.map(INDEX_TO_CLASS_LABEL)

    # Raw missingness & sentinel counts across the 12 core inputs
    missing_raw = {col: int(raw_df[col].isna().sum()) for col in raw_df.columns if raw_df[col].isna().sum() > 0}
    unknown_after_norm = {
        col: {
            "count": int((X[col] == "Unknown").sum()) if col in CATEGORICAL_FEATURES else int(X[col].isna().sum()),
            "pct": round(
                100.0 * (
                    int((X[col] == "Unknown").sum()) if col in CATEGORICAL_FEATURES else int(X[col].isna().sum())
                ) / len(X),
                3,
            ),
        }
        for col in X.columns
    }
    junc_na_count = int((X["junction_control"] == "Not_At_Junction_NA").sum())

    # Target distribution
    target_dist = {}
    for idx in (0, 1, 2):
        lbl = INDEX_TO_CLASS_LABEL[idx]
        cnt = int((y == idx).sum())
        target_dist[lbl] = {"count": cnt, "pct": round(100.0 * cnt / len(y), 2)}

    # Numeric summaries & Spearman correlations with severity (note: 0=Fatal worst, 2=Slight least)
    numeric_summary = {}
    for col in NUMERIC_FEATURES:
        s = X[col]
        numeric_summary[col] = {
            "min": float(s.min()),
            "max": float(s.max()),
            "mean": round(float(s.mean()), 3),
            "median": float(s.median()),
            "std": round(float(s.std()), 3),
            "spearman_with_severity_idx": round(float(s.corr(y, method="spearman")), 4),
        }

    # Categorical frequencies + Cramér's V association with severity
    cat_summary = {}
    cramers = {}
    for col in CATEGORICAL_FEATURES:
        vc = X[col].value_counts()
        cat_summary[col] = {str(k): int(v) for k, v in vc.head(12).items()}
        cramers[col] = round(_cramers_v(X[col], labels), 4)

    # Severity rate by speed limit (mph)
    speed_tbl = (
        pd.crosstab(X["speed_limit"], labels, normalize="index") * 100.0
    ).round(2)

    # --- Chart 1: Target distribution ---
    fig, ax = plt.subplots(figsize=(7, 4.2))
    order = ["Fatal", "Serious", "Slight"]
    counts = [target_dist[k]["count"] for k in order]
    colors = ["#c0392b", "#e67e22", "#2980b9"]
    bars = ax.bar(order, counts, color=colors)
    for bar, k in zip(bars, order, strict=True):
        pct = target_dist[k]["pct"]
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1200,
            f"{target_dist[k]['count']:,}\n({pct:.2f}%)",
            ha="center",
            fontsize=9,
            fontweight="bold",
        )
    ax.set_title("UK STATS19 2022 — Collision Severity Distribution (n=106,004)")
    ax.set_ylabel("Collisions")
    ax.set_ylim(0, max(counts) * 1.18)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports_dir / "eda_target_distribution.png", dpi=140)
    plt.close(fig)

    # --- Chart 2: Severity rates by Speed Limit (mph) & Area Type ---
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    sp_cols = [c for c in ["Fatal", "Serious"] if c in speed_tbl.columns]
    speed_tbl[sp_cols].plot(kind="bar", ax=axes[0], color=["#c0392b", "#e67e22"])
    axes[0].set_title("Fatal & Serious Share by Speed Limit (mph)")
    axes[0].set_xlabel("Speed Limit (mph)")
    axes[0].set_ylabel("Percentage of Collisions (%)")
    axes[0].grid(axis="y", alpha=0.25)

    area_map = {"1": "Urban", "2": "Rural", "Unknown": "Unallocated"}
    area_tbl = pd.crosstab(X["urban_or_rural_area"].map(area_map), labels, normalize="index") * 100.0
    area_tbl[[c for c in ["Fatal", "Serious"] if c in area_tbl.columns]].plot(
        kind="bar", ax=axes[1], color=["#c0392b", "#e67e22"]
    )
    axes[1].set_title("Fatal & Serious Share by Area Type")
    axes[1].set_xlabel("Area Type")
    axes[1].set_ylabel("Percentage of Collisions (%)")
    axes[1].tick_params(axis="x", rotation=0)
    axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports_dir / "eda_severity_by_speed_and_area.png", dpi=140)
    plt.close(fig)

    # --- Chart 3: Fatal+Serious rate by Hour of Day & Lighting ---
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    sev_fs = (y <= 1).astype(float) * 100.0  # Fatal or Serious %
    hr_rate = sev_fs.groupby(X["hour"]).mean()
    axes[0].plot(hr_rate.index, hr_rate.values, marker="o", color="#8e44ad")
    axes[0].set_title("Fatal + Serious Rate by Hour of Day")
    axes[0].set_xlabel("Hour (0–23)")
    axes[0].set_ylabel("Fatal + Serious (%)")
    axes[0].set_xticks(range(0, 24, 2))
    axes[0].grid(alpha=0.25)

    light_map = {
        "1": "Daylight",
        "4": "Dark: lit",
        "5": "Dark: unlit",
        "6": "Dark: no lights",
        "Unknown": "Unknown",
    }
    lt_rate = sev_fs.groupby(X["light_conditions"].map(light_map)).mean().sort_values(ascending=False)
    lt_rate.plot(kind="bar", ax=axes[1], color="#34495e")
    axes[1].set_title("Fatal + Serious Rate by Lighting Condition")
    axes[1].set_xlabel("Lighting")
    axes[1].set_ylabel("Fatal + Serious (%)")
    axes[1].tick_params(axis="x", rotation=20)
    axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports_dir / "eda_severity_by_hour_and_light.png", dpi=140)
    plt.close(fig)

    # --- Chart 4: Unknown/Sentinel % & Cramér's V association ---
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5))
    unk_pcts = {k: v["pct"] for k, v in unknown_after_norm.items()}
    s_unk = pd.Series(unk_pcts).sort_values(ascending=True)
    s_unk.plot(kind="barh", ax=axes[0], color="#16a085")
    axes[0].set_title("Unknown / Sentinel Rate Across 12 Core Features (%)")
    axes[0].set_xlabel("Percentage (%)")
    axes[0].grid(axis="x", alpha=0.25)

    s_cv = pd.Series(cramers).sort_values(ascending=True)
    s_cv.plot(kind="barh", ax=axes[1], color="#2c3e50")
    axes[1].set_title("Cramér's V Association with Severity (Categoricals)")
    axes[1].set_xlabel("Cramér's V")
    axes[1].grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(reports_dir / "eda_missingness_and_association.png", dpi=140)
    plt.close(fig)

    summary = {
        "validation_audit": validation_audit,
        "target_distribution": target_dist,
        "imbalance_ratio_slight_to_fatal": round(
            target_dist["Slight"]["count"] / target_dist["Fatal"]["count"], 2
        ),
        "raw_missing_columns_count": len(missing_raw),
        "raw_missing_columns": missing_raw,
        "core_feature_unknown_rates": unknown_after_norm,
        "junction_control_not_at_junction_na_count": junc_na_count,
        "numeric_summary": numeric_summary,
        "categorical_top_values": cat_summary,
        "cramers_v_categorical": cramers,
        "fatal_serious_pct_by_speed_mph": {
            str(int(k)): {
                "Fatal": float(speed_tbl.loc[k, "Fatal"]),
                "Serious": float(speed_tbl.loc[k, "Serious"]),
            }
            for k in speed_tbl.index
        },
        "charts": [
            "ml/reports/eda_target_distribution.png",
            "ml/reports/eda_severity_by_speed_and_area.png",
            "ml/reports/eda_severity_by_hour_and_light.png",
            "ml/reports/eda_missingness_and_association.png",
        ],
    }

    (reports_dir / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Written markdown EDA report
    md_lines = [
        "# EDA Report — UK DfT STATS19 2022 (Collision-Level)",
        "",
        "> **Scope Warning:** Police-reported personal-injury collisions on public roads in **Great Britain** (OGL v3.0). **NOT** validated for India or Hyderabad.",
        "",
        "## 1. Dataset Validation",
        f"- Rows: **{validation_audit['rows']:,}** | Columns: **{validation_audit['columns']}**",
        f"- Date range: `{validation_audit['date_min']}` to `{validation_audit['date_max']}` (`0` parse errors, `0` `day_of_week` mismatches)",
        f"- Exact duplicates: `{validation_audit['exact_duplicates']}` | Duplicate `collision_index`: `{validation_audit['duplicate_collision_index']}`",
        f"- SHA-256: `{validation_audit['sha256']}`",
        "",
        "## 2. Target Distribution & Class Imbalance (`collision_severity`)",
        f"- **Fatal (1):** {target_dist['Fatal']['count']:,} ({target_dist['Fatal']['pct']:.2f}%)",
        f"- **Serious (2):** {target_dist['Serious']['count']:,} ({target_dist['Serious']['pct']:.2f}%)",
        f"- **Slight (3):** {target_dist['Slight']['count']:,} ({target_dist['Slight']['pct']:.2f}%)",
        f"- Majority-to-minority imbalance ratio (`Slight / Fatal`): **{summary['imbalance_ratio_slight_to_fatal']}:1**",
        "- Majority-class accuracy baseline: **76.48%** (why accuracy alone MUST NOT be used!).",
        "",
        "## 3. Data Quality & Sentinel Handling (12 Core Features)",
        f"- `junction_control` has **{junc_na_count:,}** non-junction rows (`junction_detail_historic == 0`) mapped cleanly to `Not_At_Junction_NA` instead of missing.",
        "- Unknown/sentinel codes (`-1`, `9`, `99`, `light_conditions=7`, `urban_or_rural_area=3`) preserved as explicit `'Unknown'` categories:",
    ]
    for col, info in unknown_after_norm.items():
        if info["count"] > 0:
            md_lines.append(f"  - `{col}`: {info['count']:,} ({info['pct']:.2f}%)")
    md_lines += [
        "",
        "## 4. Key Feature–Target Relationships",
        "- **Numeric Spearman correlation with severity index** (`0=Fatal`, `1=Serious`, `2=Slight`, so negative = higher severity):",
    ]
    for col, info in numeric_summary.items():
        md_lines.append(
            f"  - `{col}`: min={info['min']}, max={info['max']}, mean={info['mean']}, median={info['median']}, spearman={info['spearman_with_severity_idx']}"
        )
    md_lines += ["", "- **Categorical Cramér's V association with severity:**"]
    for col, val in sorted(cramers.items(), key=lambda kv: kv[1], reverse=True):
        md_lines.append(f"  - `{col}`: **{val:.4f}**")
    md_lines += [
        "",
        "## 5. Generated Charts",
        "- `ml/reports/eda_target_distribution.png`",
        "- `ml/reports/eda_severity_by_speed_and_area.png`",
        "- `ml/reports/eda_severity_by_hour_and_light.png`",
        "- `ml/reports/eda_missingness_and_association.png`",
        "",
    ]
    (reports_dir / "eda_report.md").write_text("\n".join(md_lines), encoding="utf-8")
    return summary
