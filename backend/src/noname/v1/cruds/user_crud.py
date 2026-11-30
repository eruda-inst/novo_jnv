from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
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
