"""Authentication, profile, password-change, deactivation, and logout endpoints."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_token_payload
from app.core.database import get_db
from app.core.rate_limit import client_key, login_limiter, register_limiter
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    PasswordChangeRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services.auth_service import (
    authenticate_user,
    change_password,
    deactivate_account,
    register_user,
    revoke_token_payload,
    update_profile,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    request: Request,
    payload: RegisterRequest,
    session: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Public signup — always assigns role='user' and rejects extra fields."""
    register_limiter.check(client_key(request, "register"))
    user, token, expires_in = register_user(
        session,
        full_name=payload.full_name,
        email=payload.email,
        password=payload.password,
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    request: Request,
    payload: LoginRequest,
    session: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    """Authenticate an active user with Argon2id and return a signed JWT access token."""
    login_limiter.check(client_key(request, "login"))
    user, token, expires_in = authenticate_user(
        session,
        email=payload.email,
        password=payload.password,
    )
    return TokenResponse(
        access_token=token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    payload: Annotated[dict[str, Any], Depends(get_token_payload)],
) -> MessageResponse:
    """Revoke the current JWT `jti` on the running server process (in-memory denylist).

    Clients must also discard the stored token. Multi-worker deployments should
    move revocation state to a shared store (e.g., Redis or PostgreSQL).
    """
    revoke_token_payload(payload)
    return MessageResponse(
        message=(
            "Logged out. Token revoked on this server instance; "
            "please discard the token on the client."
        )
    )


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: Annotated[User, Depends(get_current_user)],
) -> UserResponse:
    """Return the authenticated user's profile (never includes password_hash)."""
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
def patch_me(
    payload: ProfileUpdateRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    session: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    """Update permitted self-profile fields (`full_name` only)."""
    updated = update_profile(session, user=current_user, full_name=payload.full_name)
    return UserResponse.model_validate(updated)


@router.post("/change-password", response_model=MessageResponse)
def post_change_password(
    payload: PasswordChangeRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    token_payload: Annotated[dict[str, Any], Depends(get_token_payload)],
    session: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    """Verify current password, store new Argon2id hash, and revoke the current token."""
    change_password(
        session,
        user=current_user,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )
    revoke_token_payload(token_payload)
    return MessageResponse(message="Password updated. Please log in again with your new password.")


@router.post("/deactivate", response_model=MessageResponse)
def post_deactivate_me(
    current_user: Annotated[User, Depends(get_current_user)],
    token_payload: Annotated[dict[str, Any], Depends(get_token_payload)],
    session: Annotated[Session, Depends(get_db)],
) -> MessageResponse:
    """Soft-deactivate the authenticated account and revoke its active token."""
    deactivate_account(session, user=current_user)
    revoke_token_payload(token_payload)
    return MessageResponse(message="Account deactivated successfully.")
