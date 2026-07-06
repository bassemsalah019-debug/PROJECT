"""Inspection routes: upload -> job -> result, plus slices, 3D, review, SSE."""

from __future__ import annotations

import asyncio
import json
import uuid
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import StreamingResponse

from faultlens_api.api.deps import CurrentUser, SessionDep, require_role
from faultlens_api.core.security import JWTError, decode_token
from faultlens_api.db.base import SessionLocal
from faultlens_api.db.models import Inspection, Role, User
from faultlens_api.repositories.audit import AuditRepository
from faultlens_api.repositories.users import UserRepository
from faultlens_api.schemas.inspection import (
    InspectionListItem,
    InspectionOut,
    ReviewRequest,
)
from faultlens_api.services import artifacts
from faultlens_api.services.inspection_service import InspectionError, InspectionService

router = APIRouter(prefix="/inspections", tags=["inspections"])

_PRIVILEGED = {Role.reviewer, Role.admin}


def _can_view(insp: Inspection, user: User) -> bool:
    return insp.owner_id == user.id or user.role in _PRIVILEGED


async def _load_viewable(
    inspection_id: uuid.UUID, user: User, service: InspectionService
) -> Inspection:
    insp = await service.get(inspection_id)
    if insp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Inspection not found")
    if not _can_view(insp, user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not permitted")
    return insp


@router.post("", response_model=InspectionOut, status_code=status.HTTP_201_CREATED)
async def create_inspection(
    user: CurrentUser,
    session: SessionDep,
    file: UploadFile = File(...),
    overlap: int = Form(32),
    use_amp: bool = Form(True),
    small_strategy: str = Form("pad"),
) -> InspectionOut:
    service = InspectionService(session)
    try:
        insp = await service.create(
            owner_id=user.id,
            upload=file,
            overlap=overlap,
            use_amp=use_amp,
            small_strategy=small_strategy,
        )
    except InspectionError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    await AuditRepository(session).record(
        actor_id=user.id,
        action="inspection.create",
        target_type="inspection",
        target_id=str(insp.id),
        detail={"filename": insp.source_filename},
    )
    await session.commit()
    return InspectionOut.model_validate(insp)


@router.get("", response_model=list[InspectionListItem])
async def list_inspections(user: CurrentUser, session: SessionDep) -> list[InspectionListItem]:
    service = InspectionService(session)
    owner = None if user.role in _PRIVILEGED else user.id
    items = await service.list(owner)
    return [InspectionListItem.model_validate(i) for i in items]


@router.get("/{inspection_id}", response_model=InspectionOut)
async def get_inspection(
    inspection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> InspectionOut:
    insp = await _load_viewable(inspection_id, user, InspectionService(session))
    return InspectionOut.model_validate(insp)


@router.delete("/{inspection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_inspection(
    inspection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> Response:
    service = InspectionService(session)
    insp = await service.get(inspection_id)
    if insp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Inspection not found")
    if insp.owner_id != user.id and user.role != Role.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not permitted")
    await service.delete(insp)
    await AuditRepository(session).record(
        actor_id=user.id, action="inspection.delete", target_type="inspection",
        target_id=str(insp.id),
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{inspection_id}/review", response_model=InspectionOut)
async def review_inspection(
    inspection_id: uuid.UUID,
    body: ReviewRequest,
    session: SessionDep,
    user: User = Depends(require_role(Role.reviewer)),
) -> InspectionOut:
    service = InspectionService(session)
    insp = await service.get(inspection_id)
    if insp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Inspection not found")
    try:
        insp = await service.review(
            insp, reviewer_id=user.id, approve=body.approve, comment=body.comment
        )
    except InspectionError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    await AuditRepository(session).record(
        actor_id=user.id,
        action="inspection.review",
        target_type="inspection",
        target_id=str(insp.id),
        detail={"approve": body.approve},
    )
    await session.commit()
    return InspectionOut.model_validate(insp)


# --- artifacts ---------------------------------------------------------------
@router.get("/{inspection_id}/dims")
async def get_dims(
    inspection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> dict:
    await _load_viewable(inspection_id, user, InspectionService(session))
    try:
        return artifacts.slice_dims(inspection_id)
    except artifacts.ArtifactError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.get(
    "/{inspection_id}/slice",
    responses={200: {"content": {"image/png": {}}}},
)
async def get_slice(
    inspection_id: uuid.UUID,
    user: CurrentUser,
    session: SessionDep,
    axis: int = Query(0, ge=0, le=2),
    index: int = Query(0, ge=0),
    kind: str = Query("seismic", pattern="^(seismic|prob)$"),
) -> Response:
    await _load_viewable(inspection_id, user, InspectionService(session))
    try:
        png = artifacts.slice_png(inspection_id, axis=axis, index=index, kind=kind)
    except artifacts.ArtifactError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return Response(content=png, media_type="image/png", headers={"Cache-Control": "max-age=3600"})


@router.get("/{inspection_id}/volume3d")
async def get_volume3d(
    inspection_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> Response:
    await _load_viewable(inspection_id, user, InspectionService(session))
    try:
        raw, meta = artifacts.volume3d(inspection_id)
    except artifacts.ArtifactError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    return Response(
        content=raw,
        media_type="application/octet-stream",
        headers={
            "X-Shape": ",".join(map(str, meta["shape"])),
            "X-Stride": str(meta.get("stride", 1)),
            "X-Max-Prob": str(meta.get("max_probability", 1.0)),
            "Cache-Control": "max-age=3600",
        },
    )


# --- SSE status stream -------------------------------------------------------
async def _resolve_token_user(token: str) -> uuid.UUID | None:
    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            return None
        return uuid.UUID(payload["sub"])
    except (JWTError, KeyError, ValueError):
        return None


@router.get("/{inspection_id}/events")
async def stream_events(
    inspection_id: uuid.UUID,
    token: str = Query(..., description="Access token (EventSource can't set headers)"),
) -> StreamingResponse:
    """Server-Sent Events stream of an inspection's status until it terminates."""
    user_id = await _resolve_token_user(token)
    if user_id is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid token")

    async def event_gen() -> AsyncIterator[str]:
        terminal = {"done", "failed"}
        for _ in range(1200):  # safety cap (~30 min at 1.5s)
            async with SessionLocal() as session:
                user = await UserRepository(session).get(user_id)
                if user is None:
                    break
                service = InspectionService(session)
                insp = await service.get(inspection_id)
                if insp is None or not _can_view(insp, user):
                    yield _sse({"error": "not_found"})
                    break
                payload = {
                    "id": str(insp.id),
                    "status": insp.status.value,
                    "fault_fraction": insp.fault_fraction,
                    "runtime_seconds": insp.runtime_seconds,
                    "error": insp.error,
                }
                yield _sse(payload)
                if insp.status.value in terminal:
                    break
            await asyncio.sleep(1.5)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def _sse(data: dict) -> str:
    return f"data: {json.dumps(data)}\n\n"
