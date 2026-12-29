"""Audit logging service (never records passwords, hashes, or tokens)."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog

_SENSITIVE_KEYS = frozenset({"password", "password_hash", "token", "secret", "authorization"})


def _sanitize_details(details: dict[str, Any] | None) -> dict[str, Any] | None:
    if details is None:
        return None
    cleaned: dict[str, Any] = {}
    for key, value in details.items():
        if key.lower() in _SENSITIVE_KEYS:
            cleaned[key] = "[REDACTED]"
        else:
            cleaned[key] = value
    return cleaned


def record_audit_log(
    session: Session,
    *,
    actor_user_id: uuid.UUID | None,
    action_type: str,
    target_entity: str,
    target_id: uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
) -> AuditLog:
    """Add an append-only audit log entry within the caller's transaction."""
    entry = AuditLog(
        actor_user_id=actor_user_id,
        action_type=action_type,
        target_entity=target_entity,
        target_id=target_id,
        details=_sanitize_details(details),
    )
    session.add(entry)
    return entry


def list_audit_logs(
    session: Session,
    *,
    page: int,
    page_size: int,
    action_type: str | None = None,
    actor_user_id: uuid.UUID | None = None,
) -> tuple[list[AuditLog], int]:
    """Return paginated audit log rows ordered newest first."""
    stmt = select(AuditLog)
    count_stmt = select(func.count(AuditLog.id))
    if action_type:
        stmt = stmt.where(AuditLog.action_type == action_type)
        count_stmt = count_stmt.where(AuditLog.action_type == action_type)
    if actor_user_id:
        stmt = stmt.where(AuditLog.actor_user_id == actor_user_id)
        count_stmt = count_stmt.where(AuditLog.actor_user_id == actor_user_id)

    total = session.execute(count_stmt).scalar_one()
    items = (
        session.execute(
            stmt.order_by(AuditLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return list(items), int(total)
