from fastapi import HTTPException, status
from pydantic import PositiveInt
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from noname.v1 import models, schemas


async def create_role(
    db: AsyncSession, data: schemas.RoleInSchema
) -> models.PermissionModel:
    role_data = data.model_dump()
    new_role = models.PermissionModel(**role_data)

    db.add(new_role)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Perfil já existe."
        )

    await db.refresh(new_role)

    return new_role


async def get_role_by(
    db: AsyncSession,
    id: PositiveInt | None = None,
    name: str | None = None,
    code: str | None = None,
    load_permissions: bool | None = None,
    load_users: bool | None = None,
) -> models.RoleModel:
    if id is not None:
        stmt = select(models.RoleModel).where(models.RoleModel.id == id)
    elif name is not None:
        stmt = select(models.RoleModel).where(models.RoleModel.name == name)
    elif code is not None:
        stmt = select(models.RoleModel).where(models.RoleModel.code == code)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Forneça ID, name ou code.",
        )

    if load_permissions:
        stmt = stmt.options(selectinload(models.RoleModel.permissions))

    if load_users:
        stmt = stmt.options(selectinload(models.RoleModel.users))

    role = (await db.execute(stmt)).scalar_one_or_none()

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Perfil não encontrada."
        )

    return role
