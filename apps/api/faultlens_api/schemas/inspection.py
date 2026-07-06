"""Inspection DTOs (the wire contract for fault-detection jobs)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from faultlens_api.db.models import InspectionStatus, ReviewStatus


class InspectionParams(BaseModel):
    """Tunable inference parameters submitted with an upload."""

    overlap: int = Field(default=32, ge=0, le=64)
    use_amp: bool = True
    small_strategy: str = Field(default="pad", pattern="^(pad|resize)$")


class InspectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    owner_id: uuid.UUID
    source_filename: str
    status: InspectionStatus
    overlap: int
    use_amp: bool
    small_strategy: str
    error: str | None = None

    fault_fraction: float | None = None
    max_probability: float | None = None
    runtime_seconds: float | None = None
    result: dict | None = None

    review_status: ReviewStatus
    review_comment: str | None = None
    reviewer_id: uuid.UUID | None = None
    reviewed_at: datetime | None = None

    created_at: datetime
    started_at: datetime | None = None
    finished_at: datetime | None = None


class InspectionListItem(BaseModel):
    """Lightweight row for tables/history (no heavy `result` blob)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_filename: str
    status: InspectionStatus
    review_status: ReviewStatus
    fault_fraction: float | None = None
    runtime_seconds: float | None = None
    created_at: datetime


class ReviewRequest(BaseModel):
    approve: bool
    comment: str | None = None


class Volume3DMeta(BaseModel):
    """Metadata describing the decimated cube served for the 3D viewer."""

    shape: list[int]
    stride: int
    dtype: str = "uint8"  # probability * 255
    max_probability: float
