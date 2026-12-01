from collections.abc import Sequence

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from noname.v1 import models, schemas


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
