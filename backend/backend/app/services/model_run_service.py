"""Model run registry service (respects uq_model_runs_single_active)."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.model_run import ModelRun
from app.models.user import User
from app.schemas.model_run import ModelRunCreateRequest, ModelRunUpdateRequest
from app.services.audit_service import record_audit_log
from app.services.dataset_service import get_dataset_or_404


def list_model_runs(
    session: Session,
    *,
    page: int,
    page_size: int,
    training_batch_id: uuid.UUID | None = None,
) -> tuple[list[ModelRun], int]:
    stmt = select(ModelRun)
    count_stmt = select(func.count(ModelRun.id))
    if training_batch_id is not None:
        stmt = stmt.where(ModelRun.training_batch_id == training_batch_id)
        count_stmt = count_stmt.where(ModelRun.training_batch_id == training_batch_id)
    total = int(session.execute(count_stmt).scalar_one())
    items = (
        session.execute(
            stmt.order_by(ModelRun.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def get_model_run_or_404(session: Session, model_run_id: uuid.UUID) -> ModelRun:
    run = session.get(ModelRun, model_run_id)
    if run is None:
        raise NotFoundError("Model run not found.")
    return run


def get_active_model_run(session: Session) -> ModelRun | None:
    return session.execute(
        select(ModelRun)
        .where(ModelRun.is_active_model.is_(True), ModelRun.status == "completed")
        .limit(1)
    ).scalar_one_or_none()


def create_model_run(
    session: Session, *, actor: User, payload: ModelRunCreateRequest
) -> ModelRun:
    # Verify referenced dataset exists cleanly (respects RESTRICT FK)
    get_dataset_or_404(session, payload.dataset_id)
    run = ModelRun(
        id=uuid.uuid4(),
        **payload.model_dump(),
        is_active_model=False,
        trained_by=actor.id,
    )
    session.add(run)
    session.flush()
    record_audit_log(
        session,
        actor_user_id=actor.id,
        action_type="MODEL_RUN_CREATED",
        target_entity="model_runs",
        target_id=run.id,
        details={"model_name": run.model_name, "version_label": run.version_label},
    )
    session.commit()
    session.refresh(run)
    return run


def update_model_run(
    session: Session,
    *,
    actor: User,
    model_run_id: uuid.UUID,
    payload: ModelRunUpdateRequest,
) -> ModelRun:
    run = get_model_run_or_404(session, model_run_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(run, field, value)
    if updates:
        record_audit_log(
            session,
            actor_user_id=actor.id,
            action_type="MODEL_RUN_UPDATED",
            target_entity="model_runs",
            target_id=run.id,
            details={"fields": sorted(updates.keys())},
        )
        session.commit()
        session.refresh(run)
    return run


def activate_model_run(
    session: Session, *, actor: User, model_run_id: uuid.UUID
) -> ModelRun:
    """Promote a completed model run atomically to the single active model."""
    run = get_model_run_or_404(session, model_run_id)
    if run.status != "completed":
        raise ConflictError("Only completed model runs can be activated.")
    if not run.artifact_path or not run.preprocessor_path:
        raise ConflictError(
            "Cannot activate a model run without saved artifact_path and preprocessor_path."
        )

    session.execute(
        update(ModelRun)
        .where(ModelRun.is_active_model.is_(True))
        .values(is_active_model=False)
    )
    session.flush()
    run.is_active_model = True
    record_audit_log(
        session,
        actor_user_id=actor.id,
        action_type="MODEL_ACTIVATED",
        target_entity="model_runs",
        target_id=run.id,
        details={"model_name": run.model_name, "version_label": run.version_label},
    )
    session.commit()
    session.refresh(run)
    return run
