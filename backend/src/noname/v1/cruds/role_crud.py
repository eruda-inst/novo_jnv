from collections.abc import Sequence

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from noname.v1 import models, schemas, utilities

_ROLE_SORT_COLUMNS = {
    "id": models.RoleModel.id,
    "code": models.RoleModel.code,
    "name": models.RoleModel.name,
    "is_active": models.RoleModel.is_active,
    "created_at": models.RoleModel.created_at,
    "updated_at": models.RoleModel.updated_at,
}


async def _is_super_admin(db: AsyncSession, user_id: PositiveInt) -> bool:
    stmt = select(models.RoleModel.id).where(
        models.RoleModel.code == "super_administrador",
        models.RoleModel.is_active.is_(True),
        models.RoleModel.users.any(models.UserModel.id == user_id),
    )
    return (await db.execute(stmt)).scalar_one_or_none() is not None


async def create_role(db: AsyncSession, data: schemas.RoleInSchema) -> models.RoleModel:
    role_data = data.model_dump()
    new_role = models.RoleModel(**role_data)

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
            status_code=status.HTTP_404_NOT_FOUND, detail="Perfil não encontrado."
        )

    return role


async def get_all_roles_by(
    db: AsyncSession,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortRolesBy,
    sort_order: utilities.SortOrderQueryParameter,
    name: str | None = None,
    code: str | None = None,
    is_active: bool | None = None,
    user_id: PositiveInt | None = None,
) -> tuple[NonNegativeInt, Sequence[models.RoleModel]]:
    stmt = select(models.RoleModel)
    count_stmt = select(func.count(models.RoleModel.id))

    if name is not None:
        stmt = stmt.where(models.RoleModel.name.ilike(f"%{name}%"))
        count_stmt = count_stmt.where(models.RoleModel.name.ilike(f"%{name}%"))
    if code is not None:
        stmt = stmt.where(models.RoleModel.code.ilike(f"%{code}%"))
        count_stmt = count_stmt.where(models.RoleModel.code.ilike(f"%{code}%"))
    if is_active is not None:
        stmt = stmt.where(models.RoleModel.is_active == is_active)
        count_stmt = count_stmt.where(models.RoleModel.is_active == is_active)
    if user_id is not None:
        stmt = stmt.where(models.RoleModel.users.any(models.UserModel.id == user_id))
        count_stmt = count_stmt.where(
            models.RoleModel.users.any(models.UserModel.id == user_id)
        )

    item_count = (await db.execute(count_stmt)).scalar()
    item_count = item_count if item_count is not None else 0

    sort_column = _ROLE_SORT_COLUMNS[sort_by]
    primary_order = sort_column.asc() if sort_order == "asc" else sort_column.desc()

    if sort_by != "id":
        tie_breaker = (
            models.RoleModel.id.asc()
            if sort_order == "asc"
            else models.RoleModel.id.desc()
        )
        stmt = stmt.order_by(primary_order, tie_breaker)
    else:
        stmt = stmt.order_by(primary_order)

    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    roles = (await db.execute(stmt)).scalars().all()
    return item_count, roles


async def update_role_by(
    db: AsyncSession,
    current_user_id: PositiveInt,
    data: schemas.RoleUpdateSchema,
    id: PositiveInt | None = None,
) -> models.RoleModel:
    if id is not None:
        stmt = select(models.RoleModel).where(models.RoleModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    role = (await db.execute(stmt)).scalar_one_or_none()

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Perfil não encontrado."
        )

    update_data = data.model_dump(exclude_none=True)

    if bool(
        (
            role.code == "super_administrador"
            or update_data.get("code") == "super_administrador"
        )
        and not await _is_super_admin(db=db, user_id=current_user_id)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas super administradores podem editar o perfil super_administrador.",
        )

    if str(role.code) == "super_administrador":
        if "code" in update_data and update_data["code"] != "super_administrador":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="O código do perfil super_administrador não pode ser alterado.",
            )
        if update_data.get("is_active") is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="O perfil super_administrador não pode ser desativado.",
            )

    for field, value in update_data.items():
        setattr(role, field, value)

    db.add(role)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Perfil já existe."
        )

    await db.refresh(role)

    return role


async def delete_role_by(db: AsyncSession, id: PositiveInt | None = None) -> None:
    if id is not None:
        stmt = (
            select(models.RoleModel)
            .where(models.RoleModel.id == id)
            .options(
                selectinload(models.RoleModel.permissions),
                selectinload(models.RoleModel.users),
            )
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    role = (await db.execute(stmt)).scalar_one_or_none()

    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Perfil não encontrado."
        )

    if str(role.code) == "super_administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="O perfil super_administrador não pode ser apagado.",
        )

    await db.delete(role)

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao remover perfil.",
        )


async def add_permissions_to_role_by(
    db: AsyncSession,
    current_user_id: PositiveInt,
    permissions: list[PositiveInt],
    role_id: PositiveInt | None = None,
) -> None:
    if role_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça role_id."
        )

    role_stmt = (
        select(models.RoleModel)
        .where(models.RoleModel.id == role_id)
        .options(selectinload(models.RoleModel.permissions))
    )
    target_role = (await db.execute(role_stmt)).scalar_one_or_none()

    if target_role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Perfil não encontrado."
        )

    if bool(
        target_role.code == "super_administrador"
        and not await _is_super_admin(db=db, user_id=current_user_id)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas super administradores podem editar o perfil super_administrador.",
        )

    unique_permission_ids = list(dict.fromkeys(permissions))
    found_permissions: list[models.PermissionModel] = []

    if unique_permission_ids:
        permissions_stmt = select(models.PermissionModel).where(
            models.PermissionModel.id.in_(unique_permission_ids)
        )
        found_permissions = list((await db.execute(permissions_stmt)).scalars().all())

        found_ids = {int(p.id) for p in found_permissions}  # type: ignore
        missing_ids = [pid for pid in unique_permission_ids if pid not in found_ids]
        if missing_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Permissões não encontradas: {missing_ids}.",
            )

        inactive_codes = [
            str(p.code) for p in found_permissions if not bool(p.is_active)
        ]
        if inactive_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Permissões inativas não podem ser atribuídas: {inactive_codes}.",
            )

    existing_permission_ids = {
        int(p.id)
        for p in target_role.permissions  # type: ignore
    }
    for permission in found_permissions:
        if int(permission.id) not in existing_permission_ids:  # type: ignore
            target_role.permissions.append(permission)

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao atribuir permissões ao perfil.",
        )


async def remove_permissions_from_role_by(
    db: AsyncSession,
    current_user_id: PositiveInt,
    permissions: list[PositiveInt],
    role_id: PositiveInt | None = None,
) -> None:
    if role_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça role_id."
        )

    role_stmt = (
        select(models.RoleModel)
        .where(models.RoleModel.id == role_id)
        .options(selectinload(models.RoleModel.permissions))
    )
    target_role = (await db.execute(role_stmt)).scalar_one_or_none()

    if target_role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Perfil não encontrado."
        )

    if bool(
        target_role.code == "super_administrador"
        and not await _is_super_admin(db=db, user_id=current_user_id)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Apenas super administradores podem editar o perfil super_administrador.",
        )

    permission_ids_to_remove = set(permissions)
    if permission_ids_to_remove:
        target_role.permissions = [
            permission
            for permission in target_role.permissions
            if int(permission.id) not in permission_ids_to_remove  # type: ignore
        ]

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao remover permissões do perfil.",
        )
