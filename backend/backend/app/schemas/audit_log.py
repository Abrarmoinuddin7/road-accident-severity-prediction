"""Admin audit log response schema."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action_type: str
    target_entity: str
    target_id: uuid.UUID | None
    details: dict[str, Any] | None
    created_at: datetime
