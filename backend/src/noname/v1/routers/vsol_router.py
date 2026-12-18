from typing import Annotated

from fastapi import APIRouter, Depends, Query

from noname.v1 import dependencies, schemas, services, utilities

vsol_router = APIRouter(prefix="/vsol", tags=["V-SOL"])

type _ReadPermission = Annotated[None, Depends(dependencies.has_permission("vsol:ver"))]


@vsol_router.get(
    path="/pons",
    summary="List PON ports from a V-SOL OLT with filters, sorting, and pagination.",
)
async def get_pons(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortVSOLPONsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    description: Annotated[
        str | None, Query(description="Partial filter by port description.")
    ] = None,
    status: Annotated[
        str | None, Query(description="Partial filter by operational status.")
    ] = None,
    duplex: Annotated[
        str | None, Query(description="Partial filter by duplex mode.")
    ] = None,
    speed: Annotated[
        str | None, Query(description="Partial filter by port speed.")
    ] = None,
    type: Annotated[
        str | None, Query(description="Partial filter by interface type.")
    ] = None,
) -> schemas.ListOutSchema[schemas.VSOLPONOutSchema]:
    """
    Retrieve a paginated list of PON ports from a V-SOL OLT, optionally filtered and sorted.

    Queries PON interfaces via `show interface brief` and supports case-insensitive partial matching on `description`, `status`, `duplex`, `speed`, and `type`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, pons = await services.get_vsol_pons(
        db=db,
        olt_id=olt_id,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        description=description,
        status=status,
        duplex=duplex,
        speed=speed,
        type=type,
    )
    return schemas.ListOutSchema[schemas.VSOLPONOutSchema](
        data=pons,
        meta=schemas.MetaOutSchema(page=1, limit=1, item_count=item_count),
    )


@vsol_router.get(
    path="/onus",
    summary="List ONUs from a V-SOL OLT with filters, sorting, and pagination.",
)
async def get_onus(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    pon: utilities.PONQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortVSOLONUsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    admin_state: Annotated[
        str | None, Query(description="Partial filter by admin state.")
    ] = None,
    omcc_state: Annotated[
        str | None, Query(description="Partial filter by OMCC state.")
    ] = None,
    phase_state: Annotated[
        str | None, Query(description="Partial filter by phase state.")
    ] = None,
    channel: Annotated[
        str | None, Query(description="Partial filter by channel.")
    ] = None,
    model: Annotated[str | None, Query(description="Partial filter by model.")] = None,
    profile: Annotated[
        str | None, Query(description="Partial filter by profile.")
    ] = None,
    mode: Annotated[str | None, Query(description="Partial filter by mode.")] = None,
) -> schemas.ListOutSchema[schemas.VSOLONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a V-SOL OLT, optionally filtered and sorted.

    Queries ONUs on the specified PON port and supports case-insensitive partial matching on `admin_state`, `omcc_state`, `phase_state`, `channel`, `model`, `profile` and `mode`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, onus = await services.get_vsol_onus(
        db=db,
        olt_id=olt_id,
        pon=pon,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        admin_state=admin_state,
        omcc_state=omcc_state,
        phase_state=phase_state,
        channel=channel,
        model=model,
        profile=profile,
        mode=mode,
    )
    return schemas.ListOutSchema[schemas.VSOLONUOutSchema](
        data=onus,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )
