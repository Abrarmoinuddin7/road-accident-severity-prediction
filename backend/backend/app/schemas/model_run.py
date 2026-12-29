"""Model run registry schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ModelFamily = Literal["sklearn", "tensorflow"]
ModelStatus = Literal["queued", "running", "completed", "failed"]


class ModelRunCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    dataset_id: uuid.UUID
    training_batch_id: uuid.UUID
    model_name: str = Field(min_length=1, max_length=60)
    model_family: ModelFamily
    version_label: str = Field(min_length=1, max_length=50)
    random_seed: int
    hyperparameters: dict[str, Any] | None = None
    preprocessing_config: dict[str, Any] | None = None
    status: ModelStatus = "queued"


class ModelRunUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    status: ModelStatus | None = None
    evaluation_metrics: dict[str, Any] | None = None
    confusion_matrix: dict[str, Any] | None = None
    global_feature_importance: dict[str, Any] | None = None
    training_duration_sec: float | None = Field(default=None, ge=0.0)
    artifact_path: str | None = Field(default=None, max_length=500)
    preprocessor_path: str | None = Field(default=None, max_length=500)
    error_message: str | None = None
    completed_at: datetime | None = None


class ModelRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())

    id: uuid.UUID
    dataset_id: uuid.UUID
    training_batch_id: uuid.UUID
    model_name: str
    model_family: str
    version_label: str
    status: str
    random_seed: int
    hyperparameters: dict[str, Any] | None
    preprocessing_config: dict[str, Any] | None
    evaluation_metrics: dict[str, Any] | None
    confusion_matrix: dict[str, Any] | None
    global_feature_importance: dict[str, Any] | None
    training_duration_sec: float | None
    artifact_path: str | None
    preprocessor_path: str | None
    is_active_model: bool
    error_message: str | None
    trained_by: uuid.UUID | None
    created_at: datetime
    completed_at: datetime | None
