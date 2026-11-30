from collections.abc import Awaitable, Callable
from typing import Annotated, Final

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import config, database, models

security = HTTPBearer()


_SECRET_KEY: Final[str] = config.settings.jwt_secret_key.get_secret_value()
_ALGORITHM: Final[str] = config.settings.jwt_algorithm


DatabaseDependency = Annotated[AsyncSession, Depends(database.get_db)]


async def get_current_user(
    db: DatabaseDependency,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> models.UserModel:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas ou expiradas.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    access_token = credentials.credentials
    try:
        payload = jwt.decode(jwt=access_token, key=_SECRET_KEY, algorithms=[_ALGORITHM])
    except jwt.InvalidTokenError:
        raise credentials_exception

    token_type = payload.get("type")
    jti = payload.get("jti")
    sub = payload.get("sub")

    if token_type != "access" or not jti or not sub:
        raise credentials_exception

    revoked_token = await db.get(models.RevokedAccessTokenModel, jti)
    if revoked_token is not None:
        raise credentials_exception

    stmt = select(models.UserModel).where(models.UserModel.email == sub)
    result = await db.execute(stmt)
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    return user


def has_permission(
    required_permission: str,
) -> Callable[..., Awaitable[None]]:
    async def check_permission(
        db: DatabaseDependency,
        current_user: Annotated[models.UserModel, Depends(get_current_user)],
    ) -> None:
        stmt = (
            select(models.PermissionModel.id)
            .select_from(models.PermissionModel)
            .join(models.PermissionModel.roles)
            .join(models.RoleModel.users)
            .where(
                models.UserModel.id == current_user.id,
                models.PermissionModel.code == required_permission,
                models.PermissionModel.is_active.is_(True),
                models.RoleModel.is_active.is_(True),
            )
            .limit(1)
        )

        result = await db.execute(stmt)
        if result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permissão necessária: '{required_permission}'.",
            )

    return check_permission
