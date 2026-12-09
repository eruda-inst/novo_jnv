from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, status
from pydantic import PositiveInt

from noname.v1 import cruds, dependencies, models, schemas, utilities

role_router = APIRouter(prefix="/roles", tags=["Roles"])


@role_router.post(
    path="/", status_code=status.HTTP_201_CREATED, summary="Create a new role."
)
async def create(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:criar"))],
    data: Annotated[schemas.RoleInSchema, Body(description="Data of the role.")],
) -> schemas.RoleOutSchema:
    """
    Create a new role with the provided data and return the created record.

    Persists a new role to the database using the supplied input schema and returns the newly created role, including its generated ID.
    """
    created_role = await cruds.create_role(db=db, data=data)
    return schemas.RoleOutSchema.model_validate(created_role)


@role_router.get(path="/", summary="Retrieve a role.")
async def get_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:ver"))],
    id: Annotated[int | None, Query(ge=1, description="Filter by ID.")] = None,
    name: Annotated[str | None, Query(description="Filter by name.")] = None,
    code: Annotated[str | None, Query(description="Filter by code.")] = None,
) -> schemas.RoleOutSchema:
    """
    Retrieve a role by its attributes.

    Supports matching on `ID`, `name` and `code`.
    """
    role = await cruds.get_role_by(db=db, id=id, name=name, code=code)
    return schemas.RoleOutSchema.model_validate(role)


@role_router.get(
    path="/all/", summary="List roles with filters, sorting, and pagination."
)
async def get_all_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:ver"))],
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortRolesBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "desc",
    name: Annotated[str | None, Query(description="Partial filter by name.")] = None,
    code: Annotated[str | None, Query(description="Partial filter by code.")] = None,
    is_active: Annotated[bool | None, Query(description="Filter by status.")] = None,
    user_id: Annotated[
        int | None, Query(ge=1, description="Filter by user ID.")
    ] = None,
) -> schemas.ListOutSchema[schemas.RoleOutSchema]:
    """
    Retrieve a paginated list of roles, optionally filtered and sorted.

    Supports partial matching on `name` and `code`, and exact matching on `is_active` and `user_id`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in descending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, roles = await cruds.get_all_roles_by(
        db=db,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        name=name,
        code=code,
        is_active=is_active,
        user_id=user_id,
    )
    return schemas.ListOutSchema[schemas.RoleOutSchema](
        data=[schemas.RoleOutSchema.model_validate(role) for role in roles],
        meta=schemas.MetaOutSchema(page=page, item_count=item_count, limit=limit),
    )


@role_router.patch(path="/", summary="Update an existing role.")
async def update_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:editar"))],
    current_user: Annotated[models.UserModel, Depends(dependencies.get_current_user)],
    data: Annotated[schemas.RoleUpdateSchema, Body(description="Data of the role.")],
    id: Annotated[int | None, Query(ge=1, description="ID of the role.")] = None,
) -> schemas.RoleOutSchema:
    """
    Partially update a role identified by its attributes.

    Applies the provided fields from the update schema to the role with the given attribute and returns the updated role record.
    """
    updated_role = await cruds.update_role_by(
        db=db,
        current_user_id=current_user.id,  # type: ignore
        id=id,
        data=data,
    )
    return schemas.RoleOutSchema.model_validate(updated_role)


@role_router.delete(
    path="/", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a role."
)
async def delete_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:apagar"))],
    id: Annotated[
        int | None,
        Query(ge=1, description="ID of the role.", examples=[1]),
    ] = None,
) -> None:
    """
    Delete a role identified by its attributes.

    Removes the role with the given attribute from the database. Returns no content on success (HTTP 204).
    """
    await cruds.delete_role_by(db=db, id=id)


@role_router.post(
    path="/permissions/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Assign permissions to a role.",
)
async def add_permissions_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:editar"))],
    current_user: Annotated[models.UserModel, Depends(dependencies.get_current_user)],
    permissions: Annotated[
        list[PositiveInt],
        Body(embed=True, description="IDs of the permissions.", examples=[[1, 2, 3]]),
    ],
    role_id: Annotated[int | None, Query(ge=1, description="ID of the role.")] = None,
) -> None:
    """
    Assign one or more permissions to a role identified by ID.

    Adds the specified active permissions to the target role without removing existing ones. Returns no content on success (HTTP 204).
    """
    await cruds.add_permissions_to_role_by(
        db=db,
        current_user_id=current_user.id,  # type: ignore
        permissions=permissions,
        role_id=role_id,
    )


@role_router.delete(
    path="/permissions/",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove permissions from a role.",
)
async def remove_permissions_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("perfis:editar"))],
    current_user: Annotated[models.UserModel, Depends(dependencies.get_current_user)],
    permissions: Annotated[
        list[PositiveInt],
        Body(embed=True, description="IDs of the permissions.", examples=[[1, 2, 3]]),
    ],
    role_id: Annotated[int | None, Query(ge=1, description="ID of the role.")] = None,
) -> None:
    """
    Remove one or more permissions from a role identified by ID.

    Unlinks the specified permissions from the target role if currently assigned. Returns no content on success (HTTP 204).
    """
    await cruds.remove_permissions_from_role_by(
        db=db,
        current_user_id=current_user.id,  # type: ignore
        permissions=permissions,
        role_id=role_id,
    )
