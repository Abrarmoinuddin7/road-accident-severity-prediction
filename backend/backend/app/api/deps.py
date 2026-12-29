"""Reusable authentication, RBAC, ownership, and pagination dependencies.

IMPORTANT: The Supabase `postgres` role has BYPASSRLS=True. FastAPI MUST always
enforce authentication, active-account status, role authorization, and record
ownership here — never rely on PostgreSQL RLS alone.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any

import jwt
from fastapi import Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.constants import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models.user import User

_bearer_scheme = HTTPBearer(auto_error=False)


def get_token_payload(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> dict[str, Any]:
    """Extract and verify the Bearer JWT access token (including revocation check)."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError("Missing Bearer authentication token.")
    try:
        return decode_access_token(credentials.credentials)
    except (jwt.PyJWTError, ValueError) as exc:
        raise UnauthorizedError("Invalid, expired, or revoked authentication token.") from exc


def get_current_user(
    payload: Annotated[dict[str, Any], Depends(get_token_payload)],
    session: Annotated[Session, Depends(get_db)],
) -> User:
    """Load the authenticated user from PostgreSQL and enforce is_active=True."""
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError("Malformed authentication token subject.") from exc

    user = session.get(User, user_id)
    if user is None:
        raise UnauthorizedError("Authenticated user no longer exists.")
    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated.", code="ACCOUNT_INACTIVE")
    return user


def require_admin(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Restrict access strictly to active administrator accounts."""
    if current_user.role != "admin":
        raise ForbiddenError("Administrator privileges are required.")
    return current_user


def assert_owner_or_admin(owner_user_id: uuid.UUID, current_user: User) -> None:
    """Ensure the caller owns the record or is an active administrator."""
    if current_user.role != "admin" and owner_user_id != current_user.id:
        raise ForbiddenError("You do not have permission to access this resource.")


class PaginationQuery:
    """Bounded pagination parameters shared across list endpoints."""

    def __init__(
        self,
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    ) -> None:
        self.page = page
        self.page_size = page_size
