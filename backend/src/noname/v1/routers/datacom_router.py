from typing import Annotated

from fastapi import APIRouter, Depends, Query

from noname.v1 import dependencies, schemas, services, utilities

datacom_router = APIRouter(prefix="/datacom", tags=["Datacom"])

type _OLT_ID = Annotated[int, Query(ge=1, description="ID of the OLT.")]
type _ReadPermission = Annotated[
    None, Depends(dependencies.has_permission("datacom:ver"))
]
type _PON = Annotated[int, Query(ge=1, description="PON number.")]


@datacom_router.get(path="/slots", summary="Summary.")
async def get_slots():
    pass


@datacom_router.get(
    path="/pons",
    summary="List PONs from a Datacom OLT with filters, sorting, and pagination.",
)
async def get_pons(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: _OLT_ID,
    slot: Annotated[int, Query(ge=1, description="Slot of the OLT.")] = 1,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortDatacomPONsBy] = "interface",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    interface: Annotated[
        str | None,
        Query(description="Partial filter by interface.", examples=["1/1/1"]),
    ] = None,
    ds_fec: Annotated[
        str | None,
        Query(description="Partial filter by DS FEC.", examples=["Enabled"]),
    ] = None,
    us_fec: Annotated[
        str | None,
        Query(description="Partial filter by US FEC.", examples=["Enabled"]),
    ] = None,
    admin: Annotated[
        str | None,
        Query(description="Partial filter by admin.", examples=["Enabled"]),
    ] = None,
    link: Annotated[
        str | None,
        Query(description="Partial filter by link.", examples=["Up"]),
    ] = None,
    transceiver_type: Annotated[
        str | None,
        Query(
            description="Partial filter by transceiver type.",
            examples=["taclink-datacom-custom"],
        ),
    ] = None,
) -> schemas.ListOutSchema[schemas.DatacomPONOutSchema]:
    """
    Retrieve a paginated list of PONs from a Datacom OLT, optionally filtered and sorted.

    Queries PON ports on the specified slot and supports case-insensitive partial matching on `interface`, `ds_fec`, `us_fec`, `admin`, `link`, and `transceiver_type`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `interface` in ascending numeric order, with null `transceiver_type` values placed last), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, pons = await services.get_datacom_pons(
        db=db,
        olt_id=olt_id,
        slot=slot,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        interface=interface,
        ds_fec=ds_fec,
        us_fec=us_fec,
        admin=admin,
        link=link,
        transceiver_type=transceiver_type,
    )
    return schemas.ListOutSchema[schemas.DatacomPONOutSchema](
        data=pons,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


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
