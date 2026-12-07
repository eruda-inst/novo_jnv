from collections.abc import Sequence

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from noname.v1 import models, schemas, utilities

_USER_SORT_COLUMNS = {
    "id": models.UserModel.id,
    "full_name": models.UserModel.full_name,
    "email": models.UserModel.email,
    "is_active": models.UserModel.is_active,
    "created_at": models.UserModel.created_at,
    "updated_at": models.UserModel.updated_at,
}


async def _is_super_admin(db: AsyncSession, user_id: PositiveInt) -> bool:
    stmt = select(models.RoleModel.id).where(
        models.RoleModel.code == "super_administrador",
        models.RoleModel.is_active.is_(True),
        models.RoleModel.users.any(models.UserModel.id == user_id),
    )
    return (await db.execute(stmt)).scalar_one_or_none() is not None


async def create_user(db: AsyncSession, data: schemas.UserInSchema) -> models.UserModel:
    user_data = data.model_dump()
    new_user = models.UserModel(**user_data)

    db.add(new_user)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Usuário já existe."
        )

    await db.refresh(new_user)

    return new_user


async def get_all_users_by(
    db: AsyncSession,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortUsersBy = "id",
    sort_order: utilities.SortOrderQueryParameter = "desc",
    full_name: str | None = None,
    email: str | None = None,
    is_active: bool | None = None,
) -> tuple[NonNegativeInt, Sequence[models.UserModel]]:
    stmt = select(models.UserModel)
    count_stmt = select(func.count(models.UserModel.id))

    if full_name is not None:
        stmt = stmt.where(models.UserModel.full_name.ilike(f"%{full_name}%"))
        count_stmt = count_stmt.where(
            models.UserModel.full_name.ilike(f"%{full_name}%")
        )
    if email is not None:
        stmt = stmt.where(models.UserModel.email.ilike(f"%{email}%"))
        count_stmt = count_stmt.where(models.UserModel.email.ilike(f"%{email}%"))
    if is_active is not None:
        stmt = stmt.where(models.UserModel.is_active == is_active)
        count_stmt = count_stmt.where(models.UserModel.is_active == is_active)

    item_count = (await db.execute(count_stmt)).scalar()
    item_count = item_count if item_count is not None else 0

    sort_column = _USER_SORT_COLUMNS[sort_by]
    primary_order = sort_column.asc() if sort_order == "asc" else sort_column.desc()

    if sort_by != "id":
        tie_breaker = (
            models.UserModel.id.asc()
            if sort_order == "asc"
            else models.UserModel.id.desc()
        )
        stmt = stmt.order_by(primary_order, tie_breaker)
    else:
        stmt = stmt.order_by(primary_order)

    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    users = (await db.execute(stmt)).scalars().all()
    return item_count, users


async def update_user_by(
    db: AsyncSession,
    current_user_id: PositiveInt,
    data: schemas.UserUpdateSchema,
    id: PositiveInt | None = None,
) -> models.UserModel:
    if id is not None:
        stmt = (
            select(models.UserModel)
            .where(models.UserModel.id == id)
            .options(selectinload(models.UserModel.roles))
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    user = (await db.execute(stmt)).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado."
        )

    if current_user_id != id:
        target_is_super = any(r.code == "super_administrador" for r in user.roles)

        if target_is_super:
            current_user_stmt = (
                select(models.UserModel)
                .where(models.UserModel.id == current_user_id)
                .options(selectinload(models.UserModel.roles))
            )
            current_user = (await db.execute(current_user_stmt)).scalar_one_or_none()

            current_is_super = any(
                r.code == "super_administrador" and bool(r.is_active)
                for r in (current_user.roles if current_user else [])
            )

            if not current_is_super:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Administradores não podem editar super administradores.",
                )

    update_data = data.model_dump(exclude_none=True)

    for field, value in update_data.items():
        setattr(user, field, value)

    db.add(user)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Usuário já existe."
        )

    await db.refresh(user)

    return user


async def delete_user_by(
    db: AsyncSession,
    current_user_id: PositiveInt,
    id: PositiveInt | None = None,
) -> None:
    if id is not None:
        stmt = (
            select(models.UserModel)
            .where(models.UserModel.id == id)
            .options(selectinload(models.UserModel.roles))
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    user = (await db.execute(stmt)).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado."
        )

    if current_user_id != id:
        target_is_super = any(r.code == "super_administrador" for r in user.roles)

        if target_is_super:
            current_user_stmt = (
                select(models.UserModel)
                .where(models.UserModel.id == current_user_id)
                .options(selectinload(models.UserModel.roles))
            )
            current_user = (await db.execute(current_user_stmt)).scalar_one_or_none()

            current_is_super = any(
                r.code == "super_administrador" and bool(r.is_active)
                for r in (current_user.roles if current_user else [])
            )

            if not current_is_super:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Administradores não podem apagar super administradores.",
                )

    await db.delete(user)

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao remover usuário.",
        )


async def add_roles_to_user_by(
    db: AsyncSession,
    current_user_id: PositiveInt,
    roles: list[PositiveInt],
    user_id: PositiveInt | None = None,
) -> None:
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça user_id."
        )

    user_stmt = (
        select(models.UserModel)
        .where(models.UserModel.id == user_id)
        .options(selectinload(models.UserModel.roles))
    )
    target_user = (await db.execute(user_stmt)).scalar_one_or_none()

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado."
        )

    current_is_super: bool | None = None

    if current_user_id != user_id:
        target_is_super = any(
            r.code == "super_administrador" for r in target_user.roles
        )
        if target_is_super:
            current_is_super = await _is_super_admin(db=db, user_id=current_user_id)
            if not current_is_super:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Administradores não podem editar super administradores.",
                )

    unique_role_ids = list(dict.fromkeys(roles))
    found_roles: list[models.RoleModel] = []

    if unique_role_ids:
        roles_stmt = select(models.RoleModel).where(
            models.RoleModel.id.in_(unique_role_ids)
        )
        found_roles = list((await db.execute(roles_stmt)).scalars().all())

        found_ids = {int(r.id) for r in found_roles}  # type: ignore
        missing_ids = [rid for rid in unique_role_ids if rid not in found_ids]
        if missing_ids:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Perfis não encontrados: {missing_ids}.",
            )

        assigning_super_admin = any(
            r.code == "super_administrador" for r in found_roles
        )
        if assigning_super_admin:
            if current_is_super is None:
                current_is_super = await _is_super_admin(db=db, user_id=current_user_id)
            if not current_is_super:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Apenas super administradores podem atribuir o perfil super_administrador.",
                )

        inactive_codes = [str(r.code) for r in found_roles if not bool(r.is_active)]
        if inactive_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Perfis inativos não podem ser atribuídos: {inactive_codes}.",
            )

    existing_role_ids = {int(r.id) for r in target_user.roles}  # type: ignore
    for role in found_roles:
        if int(role.id) not in existing_role_ids:  # type: ignore
            target_user.roles.append(role)

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao atribuir perfis ao usuário.",
        )


async def remove_roles_from_user_by(
    db: AsyncSession,
    current_user_id: PositiveInt,
    roles: list[PositiveInt],
    user_id: PositiveInt | None = None,
) -> None:
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça user_id."
        )

    user_stmt = (
        select(models.UserModel)
        .where(models.UserModel.id == user_id)
        .options(selectinload(models.UserModel.roles))
    )
    target_user = (await db.execute(user_stmt)).scalar_one_or_none()

    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado."
        )

    if current_user_id != user_id:
        current_user_stmt = (
            select(models.UserModel)
            .where(models.UserModel.id == current_user_id)
            .options(selectinload(models.UserModel.roles))
        )
        current_user = (await db.execute(current_user_stmt)).scalar_one_or_none()

        current_is_super = any(
            r.code == "super_administrador"
            for r in (current_user.roles if current_user else [])
        )
        target_is_super = any(
            r.code == "super_administrador" for r in target_user.roles
        )

        if target_is_super and not current_is_super:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Administradores não podem editar super administradores.",
            )

    role_ids_to_remove = set(roles)
    if role_ids_to_remove:
        target_user.roles = [
            role
            for role in target_user.roles
            if int(role.id) not in role_ids_to_remove  # type: ignore
        ]

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao remover perfis do usuário.",
        )
