"""Inspection repository. All queries exclude soft-deleted rows by default."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from faultlens_api.db.models import Inspection, InspectionStatus, ReviewStatus


class InspectionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        inspection_id: uuid.UUID,
        owner_id: uuid.UUID,
        source_filename: str,
        input_path: str,
        overlap: int,
        use_amp: bool,
        small_strategy: str,
    ) -> Inspection:
        insp = Inspection(
            id=inspection_id,
            owner_id=owner_id,
            source_filename=source_filename,
            input_path=input_path,
            overlap=overlap,
            use_amp=use_amp,
            small_strategy=small_strategy,
            status=InspectionStatus.queued,
        )
        self.session.add(insp)
        await self.session.flush()
        return insp

    async def get(self, inspection_id: uuid.UUID) -> Inspection | None:
        insp = await self.session.get(Inspection, inspection_id)
        if insp is None or insp.deleted_at is not None:
            return None
        return insp

    async def list_for_owner(
        self, owner_id: uuid.UUID | None, *, limit: int = 100
    ) -> list[Inspection]:
        stmt = select(Inspection).where(Inspection.deleted_at.is_(None))
        if owner_id is not None:
            stmt = stmt.where(Inspection.owner_id == owner_id)
        stmt = stmt.order_by(Inspection.created_at.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def soft_delete(self, insp: Inspection) -> None:
        insp.deleted_at = datetime.now(timezone.utc)
        await self.session.flush()

    async def set_review(
        self,
        insp: Inspection,
        *,
        reviewer_id: uuid.UUID,
        status: ReviewStatus,
        comment: str | None,
    ) -> Inspection:
        insp.review_status = status
        insp.reviewer_id = reviewer_id
        insp.review_comment = comment
        insp.reviewed_at = datetime.now(timezone.utc)
        await self.session.flush()
        return insp
