"""Audit-log routes (admin only)."""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from faultlens_api.api.deps import SessionDep, require_role
from faultlens_api.db.models import Role, User
from faultlens_api.repositories.audit import AuditRepository

router = APIRouter(prefix="/audit", tags=["audit"])


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_id: uuid.UUID | None
    action: str
    target_type: str | None
    target_id: str | None
    detail: dict | None
    created_at: datetime


@router.get("", response_model=list[AuditOut])
async def list_audit(
    session: SessionDep, _admin: User = Depends(require_role(Role.admin))
) -> list[AuditOut]:
    entries = await AuditRepository(session).list()
    return [AuditOut.model_validate(e) for e in entries]
