from collections.abc import Sequence

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import models, schemas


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


async def read_all_users_by(
    db: AsyncSession,
    page: PositiveInt,
    limit: PositiveInt,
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

    stmt = stmt.order_by(models.UserModel.id.desc())

    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    users = (await db.execute(stmt)).scalars().all()
    return item_count, users


async def update_user_by(
    db: AsyncSession, data: schemas.UserUpdateSchema, id: PositiveInt | None = None
) -> models.UserModel:
    if id is not None:
        stmt = select(models.UserModel).where(models.UserModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    user = (await db.execute(stmt)).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado."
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


async def delete_user_by(db: AsyncSession, id: PositiveInt | None = None) -> None:
    if id is not None:
        stmt = select(models.UserModel).where(models.UserModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    user = (await db.execute(stmt)).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado."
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
