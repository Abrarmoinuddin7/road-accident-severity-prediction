"""One-time CLI-only script to create the initial administrator account.

SECURITY GUARANTEES:
- Strictly CLI-only (never imported by FastAPI, never exposed as an HTTP route).
- Never executes automatically during module import.
- Never accepts passwords via command-line arguments.
- Reads INITIAL_ADMIN_NAME and INITIAL_ADMIN_EMAIL from app settings without printing them.
- Prompts interactively for the password (with confirmation) via getpass.
- Hashes passwords with Argon2id via app.core.security.
- Aborts safely if an admin account or matching email already exists.
- Inserts the admin user and INITIAL_ADMIN_CREATED audit log entry in one atomic transaction.
- Never logs or prints passwords, hashes, emails, names, or database credentials.

Usage (from E:\\mini project\\backend):
    & "E:\\mini project\\.venv\\Scripts\\python.exe" -m app.scripts.seed_admin
"""

from __future__ import annotations

import getpass
import sys
import uuid
from collections.abc import Callable
from typing import Any

from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import ConfigurationError, get_settings
from app.core.database import dispose_engine, get_session_factory
from app.core.security import MIN_PASSWORD_LENGTH, hash_password
from app.models.audit_log import AuditLog
from app.models.user import User

_PLACEHOLDER_MARKERS = (
    "<",
    ">",
    "REPLACE_WITH",
    "YOUR_",
    "CHANGEME",
    "EXAMPLE",
)


class AdminSeedError(RuntimeError):
    """Raised when initial administrator creation cannot proceed safely."""


def _is_placeholder(value: str) -> bool:
    upper = value.strip().upper()
    return any(marker in upper for marker in _PLACEHOLDER_MARKERS)


def validate_admin_name(raw_name: str | None) -> str:
    """Validate INITIAL_ADMIN_NAME (1–120 chars, non-placeholder)."""
    if raw_name is None:
        raise AdminSeedError("INITIAL_ADMIN_NAME is missing from configuration.")
    name = raw_name.strip()
    if not name or _is_placeholder(name):
        raise AdminSeedError("INITIAL_ADMIN_NAME is empty or contains a placeholder.")
    if len(name) > 120:
        raise AdminSeedError("INITIAL_ADMIN_NAME must be between 1 and 120 characters.")
    return name


def validate_and_normalize_email(raw_email: str | None) -> str:
    """Validate INITIAL_ADMIN_EMAIL and return normalized lowercase email."""
    if raw_email is None:
        raise AdminSeedError("INITIAL_ADMIN_EMAIL is missing from configuration.")
    candidate = raw_email.strip()
    if not candidate or _is_placeholder(candidate):
        raise AdminSeedError("INITIAL_ADMIN_EMAIL is empty or contains a placeholder.")
    try:
        validated = validate_email(candidate, check_deliverability=False)
    except EmailNotValidError as exc:
        raise AdminSeedError("INITIAL_ADMIN_EMAIL is not a valid email address.") from exc
    normalized = validated.normalized.lower()
    if len(normalized) > 255:
        raise AdminSeedError("INITIAL_ADMIN_EMAIL exceeds 255 characters.")
    return normalized


def validate_admin_password(password: str, confirmation: str) -> str:
    """Validate password strength (>= 12 chars, non-placeholder) and confirmation."""
    if not password or not password.strip():
        raise AdminSeedError("Admin password cannot be empty or whitespace.")
    if _is_placeholder(password):
        raise AdminSeedError("Admin password cannot contain placeholder text.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AdminSeedError(
            f"Admin password must be at least {MIN_PASSWORD_LENGTH} characters long."
        )
    if password != confirmation:
        raise AdminSeedError("Password and confirmation do not match.")
    return password


def create_initial_admin(
    session: Session,
    *,
    full_name: str,
    normalized_email: str,
    plain_password: str,
) -> uuid.UUID:
    """Create the first admin user and audit log atomically inside one transaction.

    Aborts safely if any administrator account or matching email already exists.
    Never prints or logs personal information, passwords, or hashes.
    """
    existing_admin = session.execute(
        select(User.id).where(User.role == "admin").limit(1)
    ).scalar_one_or_none()
    if existing_admin is not None:
        raise AdminSeedError(
            "An administrator account already exists. Aborting without changes."
        )

    existing_email = session.execute(
        select(User.id).where(func.lower(User.email) == normalized_email).limit(1)
    ).scalar_one_or_none()
    if existing_email is not None:
        raise AdminSeedError(
            "An account with the configured email already exists. Aborting without changes."
        )

    admin_id = uuid.uuid4()
    password_hash = hash_password(plain_password)

    admin_user = User(
        id=admin_id,
        full_name=full_name,
        email=normalized_email,
        password_hash=password_hash,
        role="admin",
        is_active=True,
    )
    audit_entry = AuditLog(
        actor_user_id=admin_id,
        action_type="INITIAL_ADMIN_CREATED",
        target_entity="users",
        target_id=admin_id,
        details={"source": "cli_seed_script", "role": "admin"},
    )

    session.add(admin_user)
    session.flush()  # Ensure users.id exists before audit_logs.actor_user_id FK insert
    session.add(audit_entry)
    return admin_id


def run_cli(
    argv: list[str] | None = None,
    *,
    password_prompt: Callable[[str], str] = getpass.getpass,
    session_factory: Callable[[], Any] | None = None,
) -> int:
    """Run the interactive CLI workflow for first-admin creation."""
    args = sys.argv[1:] if argv is None else argv
    if args:
        print(
            "ERROR: This script accepts no command-line arguments. "
            "Passwords must never be passed on the command line.",
            file=sys.stderr,
        )
        return 2

    if not sys.stdin.isatty() and password_prompt is getpass.getpass:
        print(
            "ERROR: Interactive terminal required for secure password entry.",
            file=sys.stderr,
        )
        return 2

    try:
        settings = get_settings()
        settings.require_database_url()
        full_name = validate_admin_name(settings.INITIAL_ADMIN_NAME)
        normalized_email = validate_and_normalize_email(settings.INITIAL_ADMIN_EMAIL)

        password = password_prompt("Enter new initial admin password (min 12 chars): ")
        confirmation = password_prompt("Confirm initial admin password: ")
        validated_password = validate_admin_password(password, confirmation)

        factory = session_factory or get_session_factory()
        with factory() as session, session.begin():
            create_initial_admin(
                session,
                full_name=full_name,
                normalized_email=normalized_email,
                plain_password=validated_password,
            )

        print("SUCCESS: Initial administrator account and audit log entry created.")
        print("Verify account status read-only; never commit or share credentials.")
        return 0
    except IntegrityError:
        print(
            "ERROR: Duplicate account conflict detected. Transaction rolled back.",
            file=sys.stderr,
        )
        return 1
    except (AdminSeedError, ConfigurationError, ValueError) as exc:
        print(f"ABORTED: {exc}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nABORTED: Cancelled by user. No database changes made.", file=sys.stderr)
        return 130
    finally:
        if session_factory is None:
            dispose_engine()


def main() -> int:
    return run_cli()


if __name__ == "__main__":
    raise SystemExit(main())
