from typing import Annotated

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import cruds, database, dependencies, schemas

role_router = APIRouter(prefix="/roles", tags=["Roles"])

DatabaseDependency = Annotated[AsyncSession, Depends(database.get_db)]


@role_router.post(
    path="/", status_code=status.HTTP_201_CREATED, summary="Create a new role."
)
async def create(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:criar"))],
    data: Annotated[schemas.RoleInSchema, Body(description="Data of the role.")],
) -> schemas.RoleOutSchema:
    """
    Create a new role with the provided data and return the created record.

    Persists a new role to the database using the supplied input schema and returns the newly created role, including its generated ID.
    """
    created_role = await cruds.create_role(db=db, data=data)
    return schemas.RoleOutSchema.model_validate(created_role)
