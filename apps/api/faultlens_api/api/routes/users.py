"""User management routes (admin only)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from faultlens_api.api.deps import SessionDep, require_role
from faultlens_api.db.models import Role, User
from faultlens_api.repositories.audit import AuditRepository
from faultlens_api.repositories.users import UserRepository
from faultlens_api.schemas.user import UserCreate, UserOut
from faultlens_api.services.auth_service import AuthError, AuthService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
async def list_users(
    session: SessionDep, _admin: User = Depends(require_role(Role.admin))
) -> list[UserOut]:
    users = await UserRepository(session).list()
    return [UserOut.model_validate(u) for u in users]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(
    body: UserCreate,
    session: SessionDep,
    admin: User = Depends(require_role(Role.admin)),
) -> UserOut:
    try:
        user = await AuthService(session).create_user(
            email=body.email,
            password=body.password,
            full_name=body.full_name,
            role=body.role,
        )
    except AuthError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc

    await AuditRepository(session).record(
        actor_id=admin.id,
        action="user.create",
        target_type="user",
        target_id=str(user.id),
        detail={"role": user.role.value},
    )
    await session.commit()
    return UserOut.model_validate(user)
