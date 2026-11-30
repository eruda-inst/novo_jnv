from typing import Annotated

from fastapi import APIRouter, Body, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from .. import cruds, database, dependencies, schemas

user_router = APIRouter(prefix="/user", tags=["Users"])

DatabaseDependency = Annotated[AsyncSession, Depends(database.get_db)]


@user_router.post(
    path="/", status_code=status.HTTP_201_CREATED, summary="Create a new user."
)
async def create(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("usuarios:criar"))],
    data: Annotated[schemas.UserInSchema, Body(description="Data of the user.")],
) -> schemas.UserOutSchema:
    """
    Create a new user with the provided data and return the created record.

    Persists a new user to the database using the supplied input schema and returns the newly created user, including its generated ID.
    """
    created_user = await cruds.create_user(db=db, data=data)
    return schemas.UserOutSchema.model_validate(created_user)
