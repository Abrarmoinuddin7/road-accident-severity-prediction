"""Dataset management schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

DatasetStatus = Literal["uploaded", "validated", "ready", "error", "archived"]


class DatasetCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    source_region: str | None = Field(default=None, max_length=100)
    original_filename: str = Field(min_length=1, max_length=255)
    stored_file_path: str = Field(min_length=1, max_length=500)
    file_size_bytes: int = Field(ge=0)
    row_count: int | None = Field(default=None, ge=0)
    column_count: int | None = Field(default=None, ge=0)
    schema_summary: dict[str, Any] | None = None
    column_mapping: dict[str, Any] | None = None
    severity_mapping: dict[str, Any] | None = None
    status: DatasetStatus = "uploaded"


class DatasetMappingUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    column_mapping: dict[str, Any] | None = None
    severity_mapping: dict[str, Any] | None = None
    status: DatasetStatus | None = None


class DatasetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    source_region: str | None
    original_filename: str
    file_size_bytes: int
    row_count: int | None
    column_count: int | None
    schema_summary: dict[str, Any] | None
    column_mapping: dict[str, Any] | None
    severity_mapping: dict[str, Any] | None
    status: str
    is_active: bool
    uploaded_by: uuid.UUID | None
    created_at: datetime
