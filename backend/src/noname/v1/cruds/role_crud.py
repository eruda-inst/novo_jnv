from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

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
