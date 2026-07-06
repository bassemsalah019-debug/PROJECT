"""Authentication service: login, refresh, user provisioning."""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from faultlens_api.core.security import (
    JWTError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from faultlens_api.db.models import Role, User
from faultlens_api.repositories.users import UserRepository
from faultlens_api.schemas.auth import TokenResponse


class AuthError(Exception):
    """Raised on authentication failure (mapped to 401 in the router)."""


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    def _tokens(self, user: User) -> TokenResponse:
        return TokenResponse(
            access_token=create_access_token(str(user.id), role=user.role.value),
            refresh_token=create_refresh_token(str(user.id)),
        )

    async def authenticate(self, email: str, password: str) -> TokenResponse:
        user = await self.users.get_by_email(email)
        if user is None or not user.is_active or not verify_password(password, user.hashed_password):
            raise AuthError("Invalid email or password")
        return self._tokens(user)

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
        except JWTError as exc:
            raise AuthError("Invalid refresh token") from exc
        if payload.get("type") != "refresh":
            raise AuthError("Not a refresh token")
        user = await self.users.get(uuid.UUID(payload["sub"]))
        if user is None or not user.is_active:
            raise AuthError("User not found or inactive")
        return self._tokens(user)

    async def create_user(
        self, *, email: str, password: str, full_name: str | None, role: Role
    ) -> User:
        if await self.users.get_by_email(email):
            raise AuthError("Email already registered")
        return await self.users.create(
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            role=role,
        )

    async def ensure_seed_admin(self, *, email: str, password: str) -> None:
        """Create the bootstrap admin if the users table is empty."""
        if await self.users.count() == 0:
            await self.users.create(
                email=email,
                hashed_password=hash_password(password),
                full_name="FaultLens Admin",
                role=Role.admin,
            )
            await self.session.commit()
