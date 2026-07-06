"""Authentication routes: login, token refresh, current user."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from faultlens_api.api.deps import CurrentUser, SessionDep
from faultlens_api.repositories.audit import AuditRepository
from faultlens_api.schemas.auth import LoginRequest, RefreshRequest, TokenResponse
from faultlens_api.schemas.user import UserOut
from faultlens_api.services.auth_service import AuthError, AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, session: SessionDep) -> TokenResponse:
    service = AuthService(session)
    try:
        tokens = await service.authenticate(body.email, body.password)
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    user = await service.users.get_by_email(body.email)
    await AuditRepository(session).record(
        actor_id=user.id if user else None, action="auth.login"
    )
    await session.commit()
    return tokens


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, session: SessionDep) -> TokenResponse:
    try:
        return await AuthService(session).refresh(body.refresh_token)
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.get("/me", response_model=UserOut)
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
