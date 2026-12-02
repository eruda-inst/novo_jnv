from typing import Annotated

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import cruds, database, dependencies, schemas

olt_router = APIRouter(prefix="/olts", tags=["OLTs"])


DatabaseDependency = Annotated[AsyncSession, Depends(database.get_db)]


@olt_router.post(
    path="/", status_code=status.HTTP_201_CREATED, summary="Create a new OLT."
)
async def create(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("olts:criar"))],
    data: Annotated[schemas.OLTInSchema, Body(description="Data of the OLT.")],
) -> schemas.OLTOutSchema:
    """
    Create a new OLT with the provided data and return the created record.

    Persists a new OLT to the database using the supplied input schema and returns the newly created OLT, including its generated ID.
    """
    created_olt = await cruds.create_olt(db=db, data=data)
    return schemas.OLTOutSchema.model_validate(created_olt)
