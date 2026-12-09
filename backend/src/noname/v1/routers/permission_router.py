from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, status

from noname.v1 import cruds, dependencies, schemas, utilities

permission_router = APIRouter(prefix="/permissions", tags=["Permissions"])


@permission_router.post(
    path="/", status_code=status.HTTP_201_CREATED, summary="Create a new permission."
)
async def create(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("permissoes:criar"))],
    data: Annotated[
        schemas.PermissionInSchema, Body(description="Data of the permission.")
    ],
) -> schemas.PermissionOutSchema:
    """
    Create a new permission with the provided data and return the created record.

    Persists a new permission to the database using the supplied input schema and returns the newly created permission, including its generated ID.
    """
    created_permission = await cruds.create_permission(db=db, data=data)
    return schemas.PermissionOutSchema.model_validate(created_permission)


@permission_router.get(path="/", summary="Retrieve a permission.")
async def get_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("permissoes:ver"))],
    id: Annotated[int | None, Query(ge=1, description="Filter by ID.")] = None,
    name: Annotated[str | None, Query(description="Filter by name.")] = None,
    code: Annotated[str | None, Query(description="Filter by code.")] = None,
) -> schemas.PermissionOutSchema:
    """
    Retrieve a permission by its attributes.

    Supports matching on `ID`, `name` and `code`.
    """
    permission = await cruds.get_permission_by(db=db, id=id, name=name, code=code)
    return schemas.PermissionOutSchema.model_validate(permission)


@permission_router.get(
    path="/all/", summary="List permissions with filters, sorting, and pagination."
)
async def get_all_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("permissoes:ver"))],
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortPermissionsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "desc",
    name: Annotated[str | None, Query(description="Partial filter by name.")] = None,
    code: Annotated[str | None, Query(description="Partial filter by code.")] = None,
    is_active: Annotated[bool | None, Query(description="Filter by status.")] = None,
    role_id: Annotated[
        int | None, Query(ge=1, description="Filter by role ID.")
    ] = None,
) -> schemas.ListOutSchema[schemas.PermissionOutSchema]:
    """
    Retrieve a paginated list of permissions, optionally filtered and sorted.

    Supports partial matching on `name` and `code`, and exact matching on `is_active` and `role_id`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in descending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, permissions = await cruds.get_all_permissions_by(
        db=db,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        name=name,
        code=code,
        is_active=is_active,
        role_id=role_id,
    )
    return schemas.ListOutSchema[schemas.PermissionOutSchema](
        data=[
            schemas.PermissionOutSchema.model_validate(permission)
            for permission in permissions
        ],
        meta=schemas.MetaOutSchema(page=page, item_count=item_count, limit=limit),
    )


@permission_router.patch(path="/", summary="Update an existing permission.")
async def update_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("permissoes:editar"))],
    data: Annotated[
        schemas.PermissionUpdateSchema, Body(description="Data of the permission.")
    ],
    id: Annotated[int | None, Query(ge=1, description="ID of the permission.")] = None,
) -> schemas.PermissionOutSchema:
    """
    Partially update a user identified by its attributes.

    Applies the provided fields from the update schema to the permission with the given attribute and returns the updated permission record.
    """
    updated_permission = await cruds.update_permission_by(db=db, id=id, data=data)
    return schemas.PermissionOutSchema.model_validate(updated_permission)


@permission_router.delete(
    path="/", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a permission."
)
async def delete_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("permissoes:apagar"))],
    id: Annotated[
        int | None,
        Query(ge=1, description="ID of the permission.", examples=[1]),
    ] = None,
) -> None:
    """
    Delete a permission identified by its attributes.

    Removes the permission with the given attribute from the database. Returns no content on success (HTTP 204).
    """
    await cruds.delete_permission_by(db=db, id=id)
