from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import models, schemas


async def create_olt(db: AsyncSession, data: schemas.OLTInSchema) -> models.OLTModel:
    olt_data = data.model_dump()
    new_olt = models.OLTModel(**olt_data)

    db.add(new_olt)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="OLT já existe."
        )

    await db.refresh(new_olt)

    return new_olt


async def get_all_olts_by():
    pass


async def update_olt_by():
    pass


async def delete_olt_by():
    pass
