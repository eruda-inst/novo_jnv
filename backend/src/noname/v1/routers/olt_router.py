from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, status

from noname.v1 import cruds, dependencies, schemas, utilities

olt_router = APIRouter(prefix="/olts", tags=["OLTs"])


@olt_router.post(
    path="/", status_code=status.HTTP_201_CREATED, summary="Create a new OLT."
)
async def create(
    db: utilities.DatabaseDependency,
    # _: Annotated[None, Depends(dependencies.has_permission("olts:criar"))],
    data: Annotated[schemas.OLTInSchema, Body(description="Data of the OLT.")],
) -> schemas.OLTOutSchema:
    """
    Create a new OLT with the provided data and return the created record.

    Persists a new OLT to the database using the supplied input schema and returns the newly created OLT, including its generated ID.
    """
    created_olt = await cruds.create_olt(db=db, data=data)
    return schemas.OLTOutSchema.model_validate(created_olt)


@olt_router.get(path="/", summary="Retrieve an OLT.")
async def get_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("olts:ver"))],
    id: Annotated[int | None, Query(ge=1, description="Filter by ID.")] = None,
) -> schemas.OLTOutSchema:
    """
    Retrieve a permission by its attributes.

    Supports matching on `ID`.
    """
    olt = await cruds.get_olt_by(db=db, id=id)
    return schemas.OLTOutSchema.model_validate(olt)


@olt_router.get(path="/all", summary="List OLTs with filters, sorting, and pagination.")
async def get_all_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("olts:ver"))],
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortOLTsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "desc",
    ip_address: Annotated[
        str | None, Query(description="Partial filter by IP address.")
    ] = None,
    protocol: Annotated[
        str | None, Query(description="Partial filter by protocol.")
    ] = None,
    port: Annotated[
        int | None, Query(ge=1, description="Partial filter by port.")
    ] = None,
    vendor: Annotated[
        str | None, Query(description="Partial filter by vendor.")
    ] = None,
    model: Annotated[str | None, Query(description="Partial filter by model.")] = None,
    name: Annotated[str | None, Query(description="Partial filter by name.")] = None,
    mac_address: Annotated[
        str | None, Query(description="Partial filter by MAC address.")
    ] = None,
    pop_id: Annotated[
        int | None, Query(ge=1, description="Exact filter by POP ID.")
    ] = None,
    is_active: Annotated[
        bool | None, Query(description="Filter by active status.")
    ] = None,
) -> schemas.ListOutSchema[schemas.OLTOutSchema]:
    """
    Retrieve a paginated list of OLTs, optionally filtered and sorted.

    Supports partial matching on `ip_address`, `protocol`, `port`, `vendor`, `model`, `name`, and `mac_address`, and exact matching on `pop_id` and `is_active`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in descending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, olts = await cruds.get_all_olts_by(
        db=db,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        ip_address=ip_address,
        protocol=protocol,
        port=port,
        vendor=vendor,
        model=model,
        name=name,
        mac_address=mac_address,
        pop_id=pop_id,
        is_active=is_active,
    )
    return schemas.ListOutSchema[schemas.OLTOutSchema](
        data=[schemas.OLTOutSchema.model_validate(olt) for olt in olts],
        meta=schemas.MetaOutSchema(page=page, item_count=item_count, limit=limit),
    )


@olt_router.patch(path="/", summary="Update an existing OLT.")
async def update_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("olts:editar"))],
    data: Annotated[schemas.OLTUpdateSchema, Body(description="Data of the OLT.")],
    id: Annotated[int | None, Query(ge=1, description="ID of the OLT.")] = None,
) -> schemas.OLTOutSchema:
    """
    Partially update an OLT identified by its attributes.

    Applies the provided fields from the update schema to the olt with the given attribute and returns the updated olt record.
    """
    updated_olt = await cruds.update_olt_by(db=db, id=id, data=data)
    return schemas.OLTOutSchema.model_validate(updated_olt)


@olt_router.delete(
    path="/", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an OLT."
)
async def delete_by(
    db: utilities.DatabaseDependency,
    _: Annotated[None, Depends(dependencies.has_permission("olts:apagar"))],
    id: Annotated[
        int | None, Query(ge=1, description="ID of the OLT.", examples=[1])
    ] = None,
) -> None:
    """
    Delete an OLT identified by its attributes.

    Removes the OLT with the given attribute from the database. Returns no content on success (HTTP 204).
    """
    await cruds.delete_olt_by(db=db, id=id)
