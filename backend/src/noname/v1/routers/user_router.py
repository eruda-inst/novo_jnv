from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, status
from pydantic import PositiveInt
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import models

from .. import cruds, database, dependencies, schemas, utilities

user_router = APIRouter(prefix="/users", tags=["Users"])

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


@user_router.get(path="/", summary="List users with filters, sorting, and pagination.")
async def get_all_by(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("usuarios:ver"))],
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: Annotated[
        utilities.SortUsersBy,
        Query(description="Attribute used to sort the retrieved items."),
    ] = "id",
    sort_order: Annotated[
        utilities.SortOrder,
        Query(description="Direction used to sort the retrieved items."),
    ] = "desc",
    full_name: Annotated[
        str | None,
        Query(description="Partial filter by full name.", examples=["John Doe"]),
    ] = None,
    email: Annotated[
        str | None,
        Query(description="Partial filter by e-mail.", examples=["email@email.com"]),
    ] = None,
    is_active: Annotated[
        bool | None,
        Query(description="Filter by status.", examples=[True]),
    ] = None,
) -> schemas.ListOutSchema[schemas.UserOutSchema]:
    """
    Retrieve a paginated list of users, optionally filtered and sorted.

    Supports partial matching on `full_name` and `email`, and exact matching on `is_active`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in descending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, users = await cruds.get_all_users_by(
        db=db,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        full_name=full_name,
        email=email,
        is_active=is_active,
    )
    return schemas.ListOutSchema[schemas.UserOutSchema](
        data=[schemas.UserOutSchema.model_validate(user) for user in users],
        meta=schemas.MetaOutSchema(page=page, item_count=item_count, limit=limit),
    )


@user_router.patch(path="/", summary="Update an existing user.")
async def update_by(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("usuarios:editar"))],
    current_user: Annotated[models.UserModel, Depends(dependencies.get_current_user)],
    data: Annotated[schemas.UserUpdateSchema, Body(description="Data of the user.")],
    id: Annotated[
        int | None,
        Query(ge=1, description="ID of the user.", examples=[1]),
    ] = None,
) -> schemas.UserOutSchema:
    """
    Partially update a user identified by its attributes.

    Applies the provided fields from the update schema to the user with the given attribute and returns the updated user record.
    """
    updated_user = await cruds.update_user_by(
        db=db,
        current_user_id=current_user.id,  # type: ignore
        id=id,
        data=data,
    )
    return schemas.UserOutSchema.model_validate(updated_user)


@user_router.delete(
    path="/", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a user."
)
async def delete_by(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("usuarios:apagar"))],
    current_user: Annotated[models.UserModel, Depends(dependencies.get_current_user)],
    id: Annotated[
        int | None,
        Query(ge=1, description="ID of the user.", examples=[1]),
    ] = None,
) -> None:
    """
    Delete a user identified by its attributes.

    Removes the user with the given attribute from the database. Returns no content on success (HTTP 204).
    """
    await cruds.delete_user_by(
        db=db,
        current_user_id=current_user.id,  # type: ignore
        id=id,
    )


@user_router.post(
    path="/roles/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Assign roles to a user.",
)
async def add_roles_by(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("usuarios:editar"))],
    current_user: Annotated[models.UserModel, Depends(dependencies.get_current_user)],
    roles: Annotated[
        list[PositiveInt],
        Body(embed=True, description="IDs of the roles.", examples=[[1, 2, 3]]),
    ],
    user_id: Annotated[int | None, Query(ge=1, description="ID of the user.")] = None,
) -> None:
    """
    Assign one or more roles to a user identified by ID.

    Adds the specified active roles to the target user without removing existing ones. Returns no content on success (HTTP 204).
    """
    await cruds.add_roles_to_user_by(
        db=db,
        current_user_id=current_user.id,  # type: ignore
        roles=roles,
        user_id=user_id,
    )


@user_router.delete(
    path="/roles/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove roles from a user.",
)
async def remove_roles_by(
    db: DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("usuarios:editar"))],
    current_user: Annotated[models.UserModel, Depends(dependencies.get_current_user)],
    roles: Annotated[
        list[PositiveInt],
        Body(embed=True, description="IDs of the roles.", examples=[[1, 2, 3]]),
    ],
    user_id: Annotated[int | None, Query(ge=1, description="ID of the user.")] = None,
) -> None:
    """
    Remove one or more roles from a user identified by ID.

    Unlinks the specified roles from the target user if currently assigned. Returns no content on success (HTTP 204).
    """
    await cruds.remove_roles_from_user_by(
        db=db,
        current_user_id=current_user.id,  # type: ignore
        roles=roles,
        user_id=user_id,
    )
