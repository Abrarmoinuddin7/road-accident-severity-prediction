"""Dataset metadata management service (respects uq_datasets_single_active and RESTRICT FKs)."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.dataset import Dataset
from app.models.model_run import ModelRun
from app.models.user import User
from app.schemas.dataset import DatasetCreateRequest, DatasetMappingUpdateRequest
from app.services.audit_service import record_audit_log


def list_datasets(
    session: Session, *, page: int, page_size: int
) -> tuple[list[Dataset], int]:
    total = int(session.execute(select(func.count(Dataset.id))).scalar_one())
    items = (
        session.execute(
            select(Dataset)
            .order_by(Dataset.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def get_dataset_or_404(session: Session, dataset_id: uuid.UUID) -> Dataset:
    ds = session.get(Dataset, dataset_id)
    if ds is None:
        raise NotFoundError("Dataset not found.")
    return ds


def create_dataset(
    session: Session, *, actor: User, payload: DatasetCreateRequest
) -> Dataset:
    ds = Dataset(
        id=uuid.uuid4(),
        **payload.model_dump(),
        is_active=False,
        uploaded_by=actor.id,
    )
    session.add(ds)
    session.flush()
    record_audit_log(
        session,
        actor_user_id=actor.id,
        action_type="DATASET_CREATED",
        target_entity="datasets",
        target_id=ds.id,
        details={"name": ds.name, "status": ds.status},
    )
    session.commit()
    session.refresh(ds)
    return ds


def update_dataset_mapping(
    session: Session,
    *,
    actor: User,
    dataset_id: uuid.UUID,
    payload: DatasetMappingUpdateRequest,
) -> Dataset:
    ds = get_dataset_or_404(session, dataset_id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(ds, field, value)
    if updates:
        record_audit_log(
            session,
            actor_user_id=actor.id,
            action_type="DATASET_MAPPING_UPDATED",
            target_entity="datasets",
            target_id=ds.id,
            details={"fields": sorted(updates.keys())},
        )
        session.commit()
        session.refresh(ds)
    return ds


def activate_dataset(
    session: Session, *, actor: User, dataset_id: uuid.UUID
) -> Dataset:
    """Atomically deactivate the previous active dataset and activate the chosen one."""
    ds = get_dataset_or_404(session, dataset_id)
    if ds.status == "archived":
        raise ConflictError("Archived datasets cannot be activated.")
    session.execute(
        update(Dataset).where(Dataset.is_active.is_(True)).values(is_active=False)
    )
    session.flush()
    ds.is_active = True
    record_audit_log(
        session,
        actor_user_id=actor.id,
        action_type="DATASET_ACTIVATED",
        target_entity="datasets",
        target_id=ds.id,
        details={"name": ds.name},
    )
    session.commit()
    session.refresh(ds)
    return ds


def archive_dataset(
    session: Session, *, actor: User, dataset_id: uuid.UUID
) -> Dataset:
    """Soft-archive a dataset unless it backs the currently active model."""
    ds = get_dataset_or_404(session, dataset_id)
    active_model = session.execute(
        select(ModelRun.id)
        .where(ModelRun.dataset_id == ds.id, ModelRun.is_active_model.is_(True))
        .limit(1)
    ).scalar_one_or_none()
    if active_model is not None:
        raise ConflictError("Cannot archive a dataset linked to the active model.")
    ds.status = "archived"
    ds.is_active = False
    record_audit_log(
        session,
        actor_user_id=actor.id,
        action_type="DATASET_ARCHIVED",
        target_entity="datasets",
        target_id=ds.id,
        details={"name": ds.name},
    )
    session.commit()
    session.refresh(ds)
    return ds
