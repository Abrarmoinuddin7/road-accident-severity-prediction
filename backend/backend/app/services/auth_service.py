"""Authentication, user profile, and admin user-management service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    NotFoundError,
    UnauthorizedError,
)
from app.core.security import (
    create_access_token,
    hash_password,
    token_denylist,
    verify_password,
)
from app.models.user import User
from app.services.audit_service import record_audit_log


def normalize_email(email: str) -> str:
    return email.strip().lower()


def register_user(
    session: Session,
    *,
    full_name: str,
    email: str,
    password: str,
) -> tuple[User, str, int]:
    """Create a standard user account (always role='user') and issue an access token."""
    clean_name = full_name.strip()
    if not clean_name:
        raise BadRequestError("Full name cannot be empty.")
    norm_email = normalize_email(email)

    existing = session.execute(
        select(User.id).where(func.lower(User.email) == norm_email).limit(1)
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError("An account with this email already exists.")

    user = User(
        id=uuid.uuid4(),
        full_name=clean_name,
        email=norm_email,
        password_hash=hash_password(password),
        role="user",  # Never allow public signup to assign admin
        is_active=True,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("An account with this email already exists.") from exc
    session.refresh(user)
    token, expires_in, _ = create_access_token(subject=str(user.id), role=user.role)
    return user, token, expires_in


def authenticate_user(
    session: Session,
    *,
    email: str,
    password: str,
) -> tuple[User, str, int]:
    """Validate credentials and active status, returning (user, access_token, expires_in)."""
    norm_email = normalize_email(email)
    user = session.execute(
        select(User).where(func.lower(User.email) == norm_email).limit(1)
    ).scalar_one_or_none()

    if user is None or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated.", code="ACCOUNT_INACTIVE")

    token, expires_in, _ = create_access_token(subject=str(user.id), role=user.role)
    return user, token, expires_in


def revoke_token_payload(payload: dict[str, object]) -> None:
    """Revoke the JWT jti for the remainder of its lifetime (process-local denylist)."""
    jti = str(payload.get("jti", ""))
    exp = payload.get("exp")
    if isinstance(exp, (int, float)):
        token_denylist.revoke(jti, float(exp))


def update_profile(session: Session, *, user: User, full_name: str) -> User:
    clean_name = full_name.strip()
    if not clean_name:
        raise BadRequestError("Full name cannot be empty.")
    user.full_name = clean_name
    user.updated_at = datetime.now(UTC)
    session.commit()
    session.refresh(user)
    return user


def change_password(
    session: Session,
    *,
    user: User,
    current_password: str,
    new_password: str,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise UnauthorizedError("Current password is incorrect.")
    if verify_password(new_password, user.password_hash):
        raise BadRequestError("New password must differ from current password.")
    user.password_hash = hash_password(new_password)
    user.updated_at = datetime.now(UTC)
    session.commit()


def deactivate_account(session: Session, *, user: User) -> User:
    """Soft-deactivate account (`is_active=False`) to preserve RESTRICT FK history."""
    if user.role == "admin":
        active_admins = int(
            session.execute(
                select(func.count(User.id)).where(
                    User.role == "admin", User.is_active.is_(True)
                )
            ).scalar_one()
        )
        if active_admins <= 1:
            raise BadRequestError("Cannot deactivate the last active administrator account.")
    user.is_active = False
    user.updated_at = datetime.now(UTC)
    session.commit()
    session.refresh(user)
    return user


def list_users(
    session: Session,
    *,
    page: int,
    page_size: int,
    role: str | None = None,
    is_active: bool | None = None,
) -> tuple[list[User], int]:
    stmt = select(User)
    count_stmt = select(func.count(User.id))
    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    if is_active is not None:
        stmt = stmt.where(User.is_active.is_(is_active))
        count_stmt = count_stmt.where(User.is_active.is_(is_active))
    total = int(session.execute(count_stmt).scalar_one())
    items = (
        session.execute(
            stmt.order_by(User.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return list(items), total


def get_user_or_404(session: Session, user_id: uuid.UUID) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise NotFoundError("User not found.")
    return user


def admin_update_user(
    session: Session,
    *,
    actor: User,
    target_user_id: uuid.UUID,
    full_name: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
) -> User:
    """Update a user account as admin, guarding against removing the last active admin."""
    target = get_user_or_404(session, target_user_id)

    demoting_admin = target.role == "admin" and role == "user"
    deactivating_admin = target.role == "admin" and target.is_active and is_active is False
    if demoting_admin or deactivating_admin:
        active_admins = int(
            session.execute(
                select(func.count(User.id)).where(
                    User.role == "admin", User.is_active.is_(True)
                )
            ).scalar_one()
        )
        if active_admins <= 1:
            raise BadRequestError(
                "Cannot demote or deactivate the last active administrator account."
            )

    changed: dict[str, object] = {}
    if full_name is not None:
        clean_name = full_name.strip()
        if not clean_name:
            raise BadRequestError("Full name cannot be empty.")
        target.full_name = clean_name
        changed["full_name_updated"] = True
    if role is not None and role != target.role:
        changed["old_role"] = target.role
        changed["new_role"] = role
        target.role = role
    if is_active is not None and is_active != target.is_active:
        changed["is_active"] = is_active
        target.is_active = is_active

    if changed:
        target.updated_at = datetime.now(UTC)
        record_audit_log(
            session,
            actor_user_id=actor.id,
            action_type="USER_UPDATED",
            target_entity="users",
            target_id=target.id,
            details=changed,
        )
        session.commit()
        session.refresh(target)
    return target
