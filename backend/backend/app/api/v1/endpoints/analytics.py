"""User-scoped and admin-only analytics summary endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.database import get_db
from app.models.user import User
from app.services.analytics_service import get_admin_overview, get_user_summary

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/user/summary")
def user_analytics_summary(
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    """Return prediction and report counts scoped strictly to the authenticated user."""
    return get_user_summary(session, current_user.id)


@router.get("/admin/overview")
def admin_analytics_overview(
    _admin: Annotated[User, Depends(require_admin)],
    session: Annotated[Session, Depends(get_db)],
) -> dict[str, Any]:
    """Return system-wide entity counts from PostgreSQL (admin only)."""
    return get_admin_overview(session)
