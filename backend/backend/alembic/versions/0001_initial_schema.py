"""Create initial eight application tables with constraints, indexes, and RLS.

Revision ID: 0001_initial_schema
Revises: None
Create Date: 2026-12-26

Security notes:
- Enables PostgreSQL Row Level Security (RLS) on all eight application tables
  with NO permissive policies for Supabase `anon` or `authenticated` roles
  (default-deny through the public Data API).
- Does NOT use FORCE ROW LEVEL SECURITY.
- Database-owner / BYPASSRLS connections can bypass RLS; FastAPI must enforce
  authentication, role-based authorization, and record ownership checks.
- Does NOT seed users, datasets, model runs, or hospitals.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_APP_TABLES_CREATION_ORDER: tuple[str, ...] = (
    "users",
    "datasets",
    "model_runs",
    "hospitals",
    "predictions",
    "prediction_hospital_recommendations",
    "reports",
    "audit_logs",
)


def upgrade() -> None:
    """Create all eight application tables, constraints, indexes, and enable RLS."""
    # 1. users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_users_role"),
    )
    op.create_index(
        "uq_users_email_lower", "users", [sa.text("LOWER(email)")], unique=True
    )
    op.create_index("ix_users_role", "users", ["role"], unique=False)

    # 2. datasets
    op.create_table(
        "datasets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source_region", sa.String(length=100), nullable=True),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_file_path", sa.String(length=500), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("column_count", sa.Integer(), nullable=True),
        sa.Column("schema_summary", postgresql.JSONB(), nullable=True),
        sa.Column("column_mapping", postgresql.JSONB(), nullable=True),
        sa.Column("severity_mapping", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("uploaded_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by"],
            ["users.id"],
            name="fk_datasets_uploaded_by_users",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "status IN ('uploaded', 'validated', 'ready', 'error', 'archived')",
            name="ck_datasets_status",
        ),
        sa.CheckConstraint(
            "file_size_bytes >= 0", name="ck_datasets_file_size_nonneg"
        ),
        sa.CheckConstraint(
            "row_count IS NULL OR row_count >= 0",
            name="ck_datasets_row_count_nonneg",
        ),
        sa.CheckConstraint(
            "column_count IS NULL OR column_count >= 0",
            name="ck_datasets_column_count_nonneg",
        ),
    )
    op.create_index(
        "uq_datasets_single_active",
        "datasets",
        ["is_active"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
    )
    op.create_index("ix_datasets_uploaded_by", "datasets", ["uploaded_by"], unique=False)

    # 3. model_runs
    op.create_table(
        "model_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("training_batch_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_name", sa.String(length=60), nullable=False),
        sa.Column("model_family", sa.String(length=30), nullable=False),
        sa.Column("version_label", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=25), nullable=False),
        sa.Column("random_seed", sa.Integer(), nullable=False),
        sa.Column("hyperparameters", postgresql.JSONB(), nullable=True),
        sa.Column("preprocessing_config", postgresql.JSONB(), nullable=True),
        sa.Column("evaluation_metrics", postgresql.JSONB(), nullable=True),
        sa.Column("confusion_matrix", postgresql.JSONB(), nullable=True),
        sa.Column("global_feature_importance", postgresql.JSONB(), nullable=True),
        sa.Column("training_duration_sec", postgresql.REAL(), nullable=True),
        sa.Column("artifact_path", sa.String(length=500), nullable=True),
        sa.Column("preprocessor_path", sa.String(length=500), nullable=True),
        sa.Column(
            "is_active_model",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("trained_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["dataset_id"],
            ["datasets.id"],
            name="fk_model_runs_dataset_id_datasets",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["trained_by"],
            ["users.id"],
            name="fk_model_runs_trained_by_users",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "model_family IN ('sklearn', 'tensorflow')",
            name="ck_model_runs_model_family",
        ),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'completed', 'failed')",
            name="ck_model_runs_status",
        ),
    )
    op.create_index(
        "uq_model_runs_single_active",
        "model_runs",
        ["is_active_model"],
        unique=True,
        postgresql_where=sa.text("is_active_model = true"),
    )
    op.create_index(
        "ix_model_runs_dataset_id", "model_runs", ["dataset_id"], unique=False
    )
    op.create_index(
        "ix_model_runs_training_batch_id",
        "model_runs",
        ["training_batch_id"],
        unique=False,
    )
    op.create_index(
        "ix_model_runs_trained_by", "model_runs", ["trained_by"], unique=False
    )

    # 4. hospitals (static curated metadata only; no live bed/ICU/ambulance columns)
    op.create_table(
        "hospitals",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("hospital_slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("hospital_type", sa.String(length=60), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("locality", sa.String(length=120), nullable=True),
        sa.Column(
            "city",
            sa.String(length=80),
            nullable=False,
            server_default=sa.text("'Hyderabad'"),
        ),
        sa.Column(
            "state",
            sa.String(length=80),
            nullable=False,
            server_default=sa.text("'Telangana'"),
        ),
        sa.Column("pincode", sa.String(length=15), nullable=True),
        sa.Column("latitude", sa.Double(), nullable=False),
        sa.Column("longitude", sa.Double(), nullable=False),
        sa.Column("phone", sa.String(length=40), nullable=True),
        sa.Column("has_emergency_flag", sa.Boolean(), nullable=True),
        sa.Column("has_trauma_flag", sa.Boolean(), nullable=True),
        sa.Column("data_source", sa.String(length=200), nullable=False),
        sa.Column("last_verified_date", sa.Date(), nullable=True),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by"],
            ["users.id"],
            name="fk_hospitals_updated_by_users",
            ondelete="SET NULL",
        ),
        sa.UniqueConstraint("hospital_slug", name="uq_hospitals_hospital_slug"),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90", name="ck_hospitals_latitude_range"
        ),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180", name="ck_hospitals_longitude_range"
        ),
    )
    op.create_index(
        "ix_hospitals_lat_lng", "hospitals", ["latitude", "longitude"], unique=False
    )
    op.create_index(
        "ix_hospitals_active_type",
        "hospitals",
        ["is_active", "hospital_type"],
        unique=False,
    )
    op.create_index(
        "ix_hospitals_updated_by", "hospitals", ["updated_by"], unique=False
    )

    # 5. predictions
    op.create_table(
        "predictions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_run_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("input_features", postgresql.JSONB(), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=False),
        sa.Column("longitude", sa.Double(), nullable=False),
        sa.Column("location_label", sa.String(length=150), nullable=True),
        sa.Column("predicted_severity", sa.String(length=30), nullable=False),
        sa.Column("class_probabilities", postgresql.JSONB(), nullable=True),
        sa.Column("explanation_payload", postgresql.JSONB(), nullable=True),
        sa.Column("explanation_summary", sa.Text(), nullable=True),
        sa.Column("within_pilot_bounds", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_predictions_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["model_run_id"],
            ["model_runs.id"],
            name="fk_predictions_model_run_id_model_runs",
            ondelete="RESTRICT",
        ),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90", name="ck_predictions_latitude_range"
        ),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180", name="ck_predictions_longitude_range"
        ),
        sa.CheckConstraint(
            "predicted_severity IN ('Slight', 'Serious', 'Fatal')",
            name="ck_predictions_predicted_severity",
        ),
    )
    op.create_index(
        "ix_predictions_user_created_at",
        "predictions",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ix_predictions_model_run_id", "predictions", ["model_run_id"], unique=False
    )
    op.create_index(
        "ix_predictions_predicted_severity",
        "predictions",
        ["predicted_severity"],
        unique=False,
    )

    # 6. prediction_hospital_recommendations
    op.create_table(
        "prediction_hospital_recommendations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("prediction_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("hospital_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rank_order", sa.Integer(), nullable=False),
        sa.Column("distance_km", postgresql.REAL(), nullable=False),
        sa.Column("distance_method", sa.String(length=30), nullable=False),
        sa.Column("ranking_score", postgresql.REAL(), nullable=True),
        sa.Column("filter_snapshot", sa.String(length=255), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["prediction_id"],
            ["predictions.id"],
            name="fk_pred_hosp_rec_prediction_id_predictions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["hospital_id"],
            ["hospitals.id"],
            name="fk_pred_hosp_rec_hospital_id_hospitals",
            ondelete="RESTRICT",
        ),
        sa.UniqueConstraint(
            "prediction_id", "rank_order", name="uq_pred_hosp_rec_rank"
        ),
        sa.UniqueConstraint(
            "prediction_id", "hospital_id", name="uq_pred_hosp_rec_hospital"
        ),
        sa.CheckConstraint("rank_order >= 1", name="ck_pred_hosp_rec_rank_order_pos"),
        sa.CheckConstraint("distance_km >= 0", name="ck_pred_hosp_rec_distance_nonneg"),
    )
    op.create_index(
        "ix_pred_hosp_rec_hospital_id",
        "prediction_hospital_recommendations",
        ["hospital_id"],
        unique=False,
    )

    # 7. reports (OD-05: deliberately NO CHECK requiring prediction_id NOT NULL for single_prediction)
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("report_type", sa.String(length=40), nullable=False),
        sa.Column("format", sa.String(length=10), nullable=False),
        sa.Column("prediction_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("filter_params", postgresql.JSONB(), nullable=True),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_reports_user_id_users",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["prediction_id"],
            ["predictions.id"],
            name="fk_reports_prediction_id_predictions",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "report_type IN ('single_prediction', 'prediction_history', "
            "'model_comparison', 'dataset_summary')",
            name="ck_reports_report_type",
        ),
        sa.CheckConstraint("format IN ('pdf', 'csv')", name="ck_reports_format"),
    )
    op.create_index(
        "ix_reports_user_created_at",
        "reports",
        ["user_id", sa.text("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ix_reports_prediction_id", "reports", ["prediction_id"], unique=False
    )

    # 8. audit_logs
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action_type", sa.String(length=60), nullable=False),
        sa.Column("target_entity", sa.String(length=50), nullable=False),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("details", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name="fk_audit_logs_actor_user_id_users",
            ondelete="SET NULL",
        ),
    )
    op.create_index(
        "ix_audit_logs_actor_created_at",
        "audit_logs",
        ["actor_user_id", sa.text("created_at DESC")],
        unique=False,
    )

    # Enable Row Level Security (default-deny: zero permissive policies for anon/authenticated).
    # Do NOT use FORCE ROW LEVEL SECURITY. FastAPI enforces auth, RBAC, and ownership.
    for table_name in _APP_TABLES_CREATION_ORDER:
        op.execute(sa.text(f"ALTER TABLE {table_name} ENABLE ROW LEVEL SECURITY"))


def downgrade() -> None:
    """Disable RLS and drop indexes and tables in safe reverse dependency order."""
    for table_name in reversed(_APP_TABLES_CREATION_ORDER):
        op.execute(sa.text(f"ALTER TABLE {table_name} DISABLE ROW LEVEL SECURITY"))

    # 8. audit_logs
    op.drop_index("ix_audit_logs_actor_created_at", table_name="audit_logs")
    op.drop_table("audit_logs")

    # 7. reports
    op.drop_index("ix_reports_prediction_id", table_name="reports")
    op.drop_index("ix_reports_user_created_at", table_name="reports")
    op.drop_table("reports")

    # 6. prediction_hospital_recommendations
    op.drop_index(
        "ix_pred_hosp_rec_hospital_id",
        table_name="prediction_hospital_recommendations",
    )
    op.drop_table("prediction_hospital_recommendations")

    # 5. predictions
    op.drop_index("ix_predictions_predicted_severity", table_name="predictions")
    op.drop_index("ix_predictions_model_run_id", table_name="predictions")
    op.drop_index("ix_predictions_user_created_at", table_name="predictions")
    op.drop_table("predictions")

    # 4. hospitals
    op.drop_index("ix_hospitals_updated_by", table_name="hospitals")
    op.drop_index("ix_hospitals_active_type", table_name="hospitals")
    op.drop_index("ix_hospitals_lat_lng", table_name="hospitals")
    op.drop_table("hospitals")

    # 3. model_runs
    op.drop_index("ix_model_runs_trained_by", table_name="model_runs")
    op.drop_index("ix_model_runs_training_batch_id", table_name="model_runs")
    op.drop_index("ix_model_runs_dataset_id", table_name="model_runs")
    op.drop_index("uq_model_runs_single_active", table_name="model_runs")
    op.drop_table("model_runs")

    # 2. datasets
    op.drop_index("ix_datasets_uploaded_by", table_name="datasets")
    op.drop_index("uq_datasets_single_active", table_name="datasets")
    op.drop_table("datasets")

    # 1. users
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("uq_users_email_lower", table_name="users")
    op.drop_table("users")
