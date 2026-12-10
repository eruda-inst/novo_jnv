from typing import Annotated

from fastapi import APIRouter, Depends, Query

from noname.v1 import dependencies, schemas, services, utilities

datacom_router = APIRouter(prefix="/datacom", tags=["Datacom"])

type _OLT_ID = Annotated[int, Query(ge=1, description="ID of the OLT.")]
type _ReadPermission = Annotated[
    None, Depends(dependencies.has_permission("datacom:ver"))
]
type _PON = Annotated[int, Query(ge=1, description="PON number.")]


@datacom_router.get(
    path="/alarms", summary="List alarms from a Datacom OLT with pagination."
)
async def get_alarms(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: _OLT_ID,
    pon: _PON,
    onu: Annotated[int | None, Query(ge=0, description="ONU number.")] = None,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
) -> schemas.ListOutSchema[schemas.DatacomAlarmOutSchema]:
    """
    Retrieve a paginated list of active alarms from a Datacom OLT.

    Queries alarms on the specified PON port and, optionally, filters by a single ONU. Results are paginated using `page` and `limit`, and the response includes metadata with the total item count and page count.
    """
    item_count, alarms = await services.get_datacom_alarms(
        db=db, olt_id=olt_id, pon=pon, onu=onu, page=page, limit=limit
    )
    return schemas.ListOutSchema[schemas.DatacomAlarmOutSchema](
        data=alarms,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@datacom_router.get(path="/pon-count", summary="Get the OLT PON count.")
async def get_pon_count(
    db: utilities.DatabaseDependency, _: _ReadPermission, olt_id: _OLT_ID
) -> schemas.DatacomPONCountOutSchema:
    """
    Get the OLT PON count.

    Since Datacom equipments have only one slot, this considers the slot 1.
    """
    return await services.get_datacom_pon_count(db=db, olt_id=olt_id)


@datacom_router.get(
    path="/onus",
    summary="List ONUs from a Datacom OLT with filters, sorting, and pagination.",
)
async def get_onus(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: _OLT_ID,
    pon: _PON,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortDatacomONUsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    serial: Annotated[
        str | None,
        Query(
            description="Partial filter by serial number.",
            examples=["ABCDEF123456"],
        ),
    ] = None,
    ost: Annotated[
        str | None,
        Query(description="Partial filter by OST.", examples=["Up"]),
    ] = None,
    name: Annotated[
        str | None,
        Query(description="Partial filter by name.", examples=["nameoftheonu"]),
    ] = None,
) -> schemas.ListOutSchema[schemas.DatacomONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a Datacom OLT, optionally filtered and sorted.

    Queries ONUs on the specified PON port and supports case-insensitive partial matching on `serial`, `ost`, and `name`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order, with null `name` values placed last), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, onus = await services.get_datacom_onus(
        db=db,
        olt_id=olt_id,
        pon=pon,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        serial=serial,
        ost=ost,
        name=name,
    )
    return schemas.ListOutSchema[schemas.DatacomONUOutSchema](
        data=onus,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )
