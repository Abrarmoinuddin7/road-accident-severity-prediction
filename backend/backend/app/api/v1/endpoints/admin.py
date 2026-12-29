"""Admin-only endpoints for users, datasets, model runs, hospitals, and audit logs."""

from __future__ import annotations

import math
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import PaginationQuery, require_admin
from app.core.database import get_db
from app.models.user import User
from app.schemas.audit_log import AuditLogResponse
from app.schemas.auth import AdminUserUpdateRequest, UserResponse
from app.schemas.common import PaginatedResponse
from app.schemas.dataset import (
    DatasetCreateRequest,
    DatasetMappingUpdateRequest,
    DatasetResponse,
)
from app.schemas.hospital import (
    AdminHospitalCreateRequest,
    AdminHospitalUpdateRequest,
    HospitalResponse,
)
from app.schemas.model_run import (
    ModelRunCreateRequest,
    ModelRunResponse,
    ModelRunUpdateRequest,
)
from app.services.audit_service import list_audit_logs
from app.services.auth_service import admin_update_user, get_user_or_404, list_users
from app.services.dataset_service import (
    activate_dataset,
    archive_dataset,
    create_dataset,
    get_dataset_or_404,
    list_datasets,
    update_dataset_mapping,
)
from app.services.hospital_service import (
    archive_hospital,
    create_hospital,
    update_hospital,
)
from app.services.model_run_service import (
    activate_model_run,
    create_model_run,
    get_model_run_or_404,
    list_model_runs,
    update_model_run,
)

router = APIRouter(prefix="/admin", tags=["Admin"])


def _paginate(items: list[object], total: int, pagination: PaginationQuery) -> dict[str, object]:
    return {
        "items": items,
        "total": total,
        "page": pagination.page,
        "page_size": pagination.page_size,
        "total_pages": math.ceil(total / pagination.page_size) if total else 0,
    }


# --- Users ---
@router.get("/users", response_model=PaginatedResponse[UserResponse])
def admin_list_users(
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationQuery, Depends()],
    role: str | None = Query(default=None, pattern="^(user|admin)$"),
    is_active: bool | None = Query(default=None),
) -> dict[str, object]:
    items, total = list_users(
        session,
        page=pagination.page,
        page_size=pagination.page_size,
        role=role,
        is_active=is_active,
    )
    return _paginate([UserResponse.model_validate(u) for u in items], total, pagination)


@router.get("/users/{user_id}", response_model=UserResponse)
def admin_get_user(
    user_id: uuid.UUID,
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    return UserResponse.model_validate(get_user_or_404(session, user_id))


@router.patch("/users/{user_id}", response_model=UserResponse)
def admin_patch_user(
    user_id: uuid.UUID,
    payload: AdminUserUpdateRequest,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    updated = admin_update_user(
        session,
        actor=admin,
        target_user_id=user_id,
        full_name=payload.full_name,
        role=payload.role,
        is_active=payload.is_active,
    )
    return UserResponse.model_validate(updated)


# --- Datasets ---
@router.get("/datasets", response_model=PaginatedResponse[DatasetResponse])
def admin_list_datasets(
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationQuery, Depends()],
) -> dict[str, object]:
    items, total = list_datasets(
        session, page=pagination.page, page_size=pagination.page_size
    )
    return _paginate([DatasetResponse.model_validate(d) for d in items], total, pagination)


@router.get("/datasets/{dataset_id}", response_model=DatasetResponse)
def admin_get_dataset(
    dataset_id: uuid.UUID,
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> DatasetResponse:
    return DatasetResponse.model_validate(get_dataset_or_404(session, dataset_id))


@router.post("/datasets", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
def admin_create_dataset(
    payload: DatasetCreateRequest,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> DatasetResponse:
    ds = create_dataset(session, actor=admin, payload=payload)
    return DatasetResponse.model_validate(ds)


@router.patch("/datasets/{dataset_id}/mapping", response_model=DatasetResponse)
def admin_patch_dataset_mapping(
    dataset_id: uuid.UUID,
    payload: DatasetMappingUpdateRequest,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> DatasetResponse:
    ds = update_dataset_mapping(session, actor=admin, dataset_id=dataset_id, payload=payload)
    return DatasetResponse.model_validate(ds)


@router.post("/datasets/{dataset_id}/activate", response_model=DatasetResponse)
def admin_activate_dataset(
    dataset_id: uuid.UUID,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> DatasetResponse:
    ds = activate_dataset(session, actor=admin, dataset_id=dataset_id)
    return DatasetResponse.model_validate(ds)


@router.delete("/datasets/{dataset_id}", response_model=DatasetResponse)
def admin_archive_dataset(
    dataset_id: uuid.UUID,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> DatasetResponse:
    ds = archive_dataset(session, actor=admin, dataset_id=dataset_id)
    return DatasetResponse.model_validate(ds)


# --- Model Runs ---
@router.get("/models", response_model=PaginatedResponse[ModelRunResponse])
def admin_list_models(
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationQuery, Depends()],
    training_batch_id: Annotated[uuid.UUID | None, Query()] = None,
) -> dict[str, object]:
    items, total = list_model_runs(
        session,
        page=pagination.page,
        page_size=pagination.page_size,
        training_batch_id=training_batch_id,
    )
    return _paginate([ModelRunResponse.model_validate(m) for m in items], total, pagination)


@router.get("/models/{model_run_id}", response_model=ModelRunResponse)
def admin_get_model(
    model_run_id: uuid.UUID,
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> ModelRunResponse:
    return ModelRunResponse.model_validate(get_model_run_or_404(session, model_run_id))


@router.post("/models", response_model=ModelRunResponse, status_code=status.HTTP_201_CREATED)
def admin_create_model(
    payload: ModelRunCreateRequest,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> ModelRunResponse:
    run = create_model_run(session, actor=admin, payload=payload)
    return ModelRunResponse.model_validate(run)


@router.patch("/models/{model_run_id}", response_model=ModelRunResponse)
def admin_patch_model(
    model_run_id: uuid.UUID,
    payload: ModelRunUpdateRequest,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> ModelRunResponse:
    run = update_model_run(session, actor=admin, model_run_id=model_run_id, payload=payload)
    return ModelRunResponse.model_validate(run)


@router.post("/models/{model_run_id}/activate", response_model=ModelRunResponse)
def admin_activate_model(
    model_run_id: uuid.UUID,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> ModelRunResponse:
    run = activate_model_run(session, actor=admin, model_run_id=model_run_id)
    return ModelRunResponse.model_validate(run)


# --- Hospitals ---
@router.post("/hospitals", response_model=HospitalResponse, status_code=status.HTTP_201_CREATED)
def admin_create_hospital(
    payload: AdminHospitalCreateRequest,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> HospitalResponse:
    hospital = create_hospital(session, actor=admin, payload=payload)
    return HospitalResponse.model_validate(hospital)


@router.patch("/hospitals/{hospital_id}", response_model=HospitalResponse)
def admin_patch_hospital(
    hospital_id: uuid.UUID,
    payload: AdminHospitalUpdateRequest,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> HospitalResponse:
    hospital = update_hospital(
        session, actor=admin, hospital_id=hospital_id, payload=payload
    )
    return HospitalResponse.model_validate(hospital)


@router.delete("/hospitals/{hospital_id}", response_model=HospitalResponse)
def admin_archive_hospital(
    hospital_id: uuid.UUID,
    admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> HospitalResponse:
    hospital = archive_hospital(session, actor=admin, hospital_id=hospital_id)
    return HospitalResponse.model_validate(hospital)


# --- Audit Logs ---
@router.get("/audit-logs", response_model=PaginatedResponse[AuditLogResponse])
def admin_list_audit_logs(
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
    pagination: Annotated[PaginationQuery, Depends()],
    action_type: str | None = Query(default=None, max_length=60),
    actor_user_id: Annotated[uuid.UUID | None, Query()] = None,
) -> dict[str, object]:
    items, total = list_audit_logs(
        session,
        page=pagination.page,
        page_size=pagination.page_size,
        action_type=action_type,
        actor_user_id=actor_user_id,
    )
    return _paginate([AuditLogResponse.model_validate(a) for a in items], total, pagination)
