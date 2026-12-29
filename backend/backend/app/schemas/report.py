"""Report metadata schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict

ReportType = Literal[
    "single_prediction", "prediction_history", "model_comparison", "dataset_summary"
]
ReportFormat = Literal["pdf", "csv"]


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    report_type: str
    format: str
    prediction_id: uuid.UUID | None
    filter_params: dict[str, Any] | None
    file_path: str | None
    created_at: datetime
