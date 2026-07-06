"""Shared FastAPI dependencies: DB session, current user, RBAC guards."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from faultlens_api.core.security import JWTError, decode_token
from faultlens_api.db.base import get_session
from faultlens_api.db.models import Role, User
from faultlens_api.repositories.users import UserRepository

bearer_scheme = HTTPBearer(auto_error=True)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    session: SessionDep,
) -> User:
    """Resolve the authenticated, active user from a Bearer access token."""
    cred_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(credentials.credentials)
        if payload.get("type") != "access":
            raise cred_exc
        user_id = payload.get("sub")
        if not user_id:
            raise cred_exc
    except JWTError as exc:
        raise cred_exc from exc

    import uuid

    user = await UserRepository(session).get(uuid.UUID(user_id))
    if user is None or not user.is_active:
        raise cred_exc
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(
    *roles: Role,
) -> Callable[[User], Coroutine[Any, Any, User]]:
    """Dependency factory: allow only the given roles (admin always allowed)."""
    allowed = set(roles) | {Role.admin}

    async def _guard(user: CurrentUser) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role in {[r.value for r in allowed]}",
            )
        return user

    return _guard
