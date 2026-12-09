from collections.abc import Sequence

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from noname.v1 import models, schemas, utilities

_PERMISSION_SORT_COLUMNS = {
    "id": models.PermissionModel.id,
    "name": models.PermissionModel.name,
    "code": models.PermissionModel.code,
    "is_active": models.PermissionModel.is_active,
    "created_at": models.PermissionModel.created_at,
    "updated_at": models.PermissionModel.updated_at,
}


async def create_permission(
    db: AsyncSession, data: schemas.PermissionInSchema
) -> models.PermissionModel:
    permission_data = data.model_dump()
    new_permission = models.PermissionModel(**permission_data)

    db.add(new_permission)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Permissão já existe."
        )

    await db.refresh(new_permission)

    return new_permission


async def get_permission_by(
    db: AsyncSession,
    id: PositiveInt | None = None,
    name: str | None = None,
    code: str | None = None,
    load_roles: bool | None = False,
) -> models.PermissionModel:
    if id is not None:
        stmt = select(models.PermissionModel).where(models.PermissionModel.id == id)
    elif name is not None:
        stmt = select(models.PermissionModel).where(models.PermissionModel.name == name)
    elif code is not None:
        stmt = select(models.PermissionModel).where(models.PermissionModel.code == code)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Forneça ID, name ou code.",
        )

    if load_roles:
        stmt = stmt.options(selectinload(models.PermissionModel.roles))

    permission = (await db.execute(stmt)).scalar_one_or_none()

    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Permissão não encontrada."
        )

    return permission


async def get_all_permissions_by(
    db: AsyncSession,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortPermissionsBy,
    sort_order: utilities.SortOrderQueryParameter,
    name: str | None = None,
    code: str | None = None,
    is_active: bool | None = None,
    role_id: PositiveInt | None = None,
) -> tuple[NonNegativeInt, Sequence[models.PermissionModel]]:
    stmt = select(models.PermissionModel)
    count_stmt = select(func.count(models.PermissionModel.id))

    if name is not None:
        stmt = stmt.where(models.PermissionModel.name.ilike(f"%{name}%"))
        count_stmt = count_stmt.where(models.PermissionModel.name.ilike(f"%{name}%"))
    if code is not None:
        stmt = stmt.where(models.PermissionModel.code.ilike(f"%{code}%"))
        count_stmt = count_stmt.where(models.PermissionModel.code.ilike(f"%{code}%"))
    if is_active is not None:
        stmt = stmt.where(models.PermissionModel.is_active == is_active)
        count_stmt = count_stmt.where(models.PermissionModel.is_active == is_active)
    if role_id is not None:
        stmt = select(models.PermissionModel).where(
            models.PermissionModel.roles.any(models.RoleModel.id == role_id)
        )
        count_stmt = count_stmt.where(
            models.PermissionModel.roles.any(models.RoleModel.id == role_id)
        )

    item_count = (await db.execute(count_stmt)).scalar()
    item_count = item_count if item_count is not None else 0

    sort_column = _PERMISSION_SORT_COLUMNS[sort_by]
    primary_order = sort_column.asc() if sort_order == "asc" else sort_column.desc()

    if sort_by != "id":
        tie_breaker = (
            models.PermissionModel.id.asc()
            if sort_order == "asc"
            else models.PermissionModel.id.desc()
        )
        stmt = stmt.order_by(primary_order, tie_breaker)
    else:
        stmt = stmt.order_by(primary_order)

    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    permissions = (await db.execute(stmt)).scalars().all()
    return item_count, permissions


async def update_permission_by(
    db: AsyncSession,
    data: schemas.PermissionUpdateSchema,
    id: PositiveInt | None = None,
) -> models.PermissionModel:
    if id is not None:
        stmt = select(models.PermissionModel).where(models.PermissionModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    permission = (await db.execute(stmt)).scalar_one_or_none()

    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Permissão não encontrada."
        )

    update_data = data.model_dump(exclude_none=True)

    for field, value in update_data.items():
        setattr(permission, field, value)

    db.add(permission)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Permissão já existe."
        )

    await db.refresh(permission)

    return permission


async def delete_permission_by(db: AsyncSession, id: PositiveInt | None = None) -> None:
    if id is not None:
        stmt = select(models.PermissionModel).where(models.PermissionModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    permission = (await db.execute(stmt)).scalar_one_or_none()

    if permission is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Permissão não encontrada."
        )

    await db.delete(permission)

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao remover permissão.",
        )
