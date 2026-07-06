"""Inspection service: orchestrates upload -> enqueue -> result reconciliation.

The heavy lifting (inference) happens in the native GPU worker. This service
owns the lifecycle around it: validating and storing the upload, enqueuing the
RQ job, and reconciling the DB row with the queue's job state on read. The
worker stays DB-free; the API is the single writer of inspection status.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from faultlens_api.core.config import get_settings
from faultlens_api.core.logging import get_logger
from faultlens_api.db.models import Inspection, InspectionStatus, ReviewStatus
from faultlens_api.repositories.inspections import InspectionRepository

log = get_logger("faultlens.inspection")

ALLOWED_SUFFIXES = {".npy", ".segy", ".sgy"}
_CHUNK = 4 * 1024 * 1024  # 4 MB streaming chunk


class InspectionError(Exception):
    """Domain error mapped to 4xx in the router."""


class InspectionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = InspectionRepository(session)
        self.settings = get_settings()

    # --- storage paths -------------------------------------------------------
    def _job_dir(self, inspection_id: uuid.UUID) -> Path:
        return Path(self.settings.storage_dir) / "jobs" / str(inspection_id)

    def _upload_dir(self, inspection_id: uuid.UUID) -> Path:
        return Path(self.settings.storage_dir) / "uploads" / str(inspection_id)

    # --- create --------------------------------------------------------------
    async def create(
        self,
        *,
        owner_id: uuid.UUID,
        upload: UploadFile,
        overlap: int,
        use_amp: bool,
        small_strategy: str,
    ) -> Inspection:
        filename = Path(upload.filename or "volume").name
        suffix = Path(filename).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            raise InspectionError(
                f"Unsupported file type '{suffix}'. Allowed: {sorted(ALLOWED_SUFFIXES)}"
            )

        inspection_id = uuid.uuid4()
        upload_dir = self._upload_dir(inspection_id)
        upload_dir.mkdir(parents=True, exist_ok=True)
        dest = upload_dir / filename

        # Stream to disk with a hard size cap.
        max_bytes = self.settings.max_upload_mb * 1024 * 1024
        written = 0
        with dest.open("wb") as f:
            while chunk := await upload.read(_CHUNK):
                written += len(chunk)
                if written > max_bytes:
                    f.close()
                    dest.unlink(missing_ok=True)
                    raise InspectionError(
                        f"Upload exceeds {self.settings.max_upload_mb} MB limit"
                    )
                f.write(chunk)

        insp = await self.repo.create(
            inspection_id=inspection_id,
            owner_id=owner_id,
            source_filename=filename,
            input_path=str(dest),
            overlap=overlap,
            use_amp=use_amp,
            small_strategy=small_strategy,
        )
        # The inspection id doubles as the RQ job id (1:1 mapping).
        self._enqueue(insp)
        await self.session.commit()
        await self.session.refresh(insp)
        log.info("inspection_created", id=str(insp.id), filename=filename, bytes=written)
        return insp

    def _enqueue(self, insp: Inspection) -> None:
        # Imported lazily and by string so the API never imports torch.
        from worker.queue import get_inference_queue

        queue = get_inference_queue()
        job = queue.enqueue(
            "worker.tasks.run_inference_job",
            {
                "job_id": str(insp.id),
                "input_path": insp.input_path,
                "overlap": insp.overlap,
                "use_amp": insp.use_amp,
                "small_strategy": insp.small_strategy,
            },
            job_id=str(insp.id),
            job_timeout=self.settings.job_timeout_seconds,
            result_ttl=self.settings.artifact_ttl_hours * 3600,
        )
        insp.rq_job_id = job.id

    # --- read + reconcile ----------------------------------------------------
    async def get(self, inspection_id: uuid.UUID) -> Inspection | None:
        insp = await self.repo.get(inspection_id)
        if insp is None:
            return None
        await self.reconcile(insp)
        return insp

    async def list(self, owner_id: uuid.UUID | None) -> list[Inspection]:
        items = await self.repo.list_for_owner(owner_id)
        for insp in items:
            await self.reconcile(insp, commit=False)
        await self.session.commit()
        return items

    async def reconcile(self, insp: Inspection, *, commit: bool = True) -> Inspection:
        """Sync the DB row with the RQ job state. Terminal states are sticky."""
        if insp.status in (InspectionStatus.done, InspectionStatus.failed):
            return insp
        if not insp.rq_job_id:
            return insp

        try:
            from rq.job import Job

            from worker.queue import get_redis

            job = Job.fetch(insp.rq_job_id, connection=get_redis())
            rq_status = job.get_status(refresh=True)
        except Exception as exc:  # noqa: BLE001 — queue hiccups must not 500 a read
            log.warning("reconcile_failed", id=str(insp.id), error=str(exc))
            return insp

        if rq_status == "started" and insp.status != InspectionStatus.running:
            insp.status = InspectionStatus.running
            insp.started_at = insp.started_at or datetime.now(timezone.utc)
        elif rq_status == "finished":
            result = job.result or {}
            self._apply_result(insp, result)
        elif rq_status == "failed":
            insp.status = InspectionStatus.failed
            insp.error = (job.exc_info or "inference failed").splitlines()[-1][:500]
            insp.finished_at = datetime.now(timezone.utc)

        if commit:
            await self.session.commit()
        return insp

    def _apply_result(self, insp: Inspection, result: dict) -> None:
        insp.status = InspectionStatus.done
        insp.finished_at = datetime.now(timezone.utc)
        insp.result = result
        stats = result.get("stats", {})
        insp.fault_fraction = stats.get("fault_fraction")
        insp.max_probability = stats.get("max_probability")
        insp.runtime_seconds = (result.get("inference") or {}).get("runtime_s")

    # --- mutations -----------------------------------------------------------
    async def delete(self, insp: Inspection) -> None:
        await self.repo.soft_delete(insp)
        await self.session.commit()

    async def review(
        self, insp: Inspection, *, reviewer_id: uuid.UUID, approve: bool, comment: str | None
    ) -> Inspection:
        if insp.status != InspectionStatus.done:
            raise InspectionError("Only completed inspections can be reviewed")
        status = ReviewStatus.approved if approve else ReviewStatus.rejected
        await self.repo.set_review(
            insp, reviewer_id=reviewer_id, status=status, comment=comment
        )
        await self.session.commit()
        return insp
