import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends, Query

fiberhome_router = APIRouter(prefix="/fiberhome", tags=["FiberHome"])

from noname.v1 import dependencies, schemas, services, utilities

type _ReadPermission = Annotated[
    None, Depends(dependencies.has_permission("fiberhome:ver"))
]


@fiberhome_router.get(
    path="/slots",
    summary="List slots from a FiberHome OLT with filters, sorting, and pagination.",
)
async def get_slots(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortFiberHomeSlotsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    exist: Annotated[
        utilities.FiberHomeSlotExist | None,
        Query(description="Exact filter by card presence status."),
    ] = None,
    config: Annotated[
        utilities.FiberHomeSlotConfig | None,
        Query(description="Exact filter by configured card type."),
    ] = None,
    detect: Annotated[
        utilities.FiberHomeSlotDetect | None,
        Query(description="Exact filter by detected card type."),
    ] = None,
    detail: Annotated[
        utilities.FiberHomeSlotDetail | None,
        Query(description="Exact filter by card status detail."),
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomeSlotOutSchema]:
    """
    Retrieve a paginated list of slots from a FiberHome OLT, optionally filtered and sorted.

    Queries card slots via Telnet (`showcard`) and supports exact filtering (including `---` for empty/null values) on `exist`, `config`, `detect`, and `detail`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order, with `---`/null values placed last), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, slots = await services.get_fiberhome_slots(
        db=db,
        olt_id=olt_id,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        exist=exist,
        config=config,
        detect=detect,
        detail=detail,
    )
    return schemas.ListOutSchema[schemas.FiberHomeSlotOutSchema](
        data=slots,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@fiberhome_router.get(
    path="/pons",
    summary="List PONs from a FiberHome OLT with filters, sorting, and pagination.",
)
async def get_pons(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    slot: utilities.SlotQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortFiberHomePONsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    status: Annotated[
        utilities.OnOff | None, Query(description="Exact filter by status.")
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomePONOutSchema]:
    """
    Retrieve a paginated list of PONs from a FiberHome OLT, optionally filtered and sorted.

    Queries PON ports via Telnet (`show pon_onoff slot {slot}` in `card`) and supports
    exact filtering on `status`. Results can be sorted by `sort_by` and `sort_order`
    (defaulting to `id` in ascending order), are paginated using `page` and `limit`,
    and the response includes metadata with the total item count.
    """
    item_count, pons = await services.get_fiberhome_pons(
        db=db,
        olt_id=olt_id,
        slot=slot,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        status=status,
    )
    return schemas.ListOutSchema[schemas.FiberHomePONOutSchema](
        data=pons,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@fiberhome_router.get(
    path="/onus",
    summary="List authorized ONUs on a FiberHome PON with filters, sorting, and pagination.",
)
async def get_onus(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    slot: utilities.SlotQueryParameter,
    pon: utilities.PONQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortFiberHomeONUsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    onu_type: Annotated[
        str | None, Query(description="Partial filter by ONU type or model.")
    ] = None,
    st: Annotated[
        utilities.FiberHomeONUSTLabel | None,
        Query(description="Exact filter by ONU status (ST)."),
    ] = None,
    lic: Annotated[
        int | None, Query(ge=1, description="Exact filter by ONU LIC.")
    ] = None,
    ost: Annotated[
        utilities.FiberHomeONUOSTLabel | None,
        Query(description="Exact filter by ONU operational state (OST)."),
    ] = None,
    phy_id: Annotated[
        str | None, Query(description="Partial filter by ONU physical ID.")
    ] = None,
    phy_pwd: Annotated[
        str | None, Query(description="Partial filter by ONU physical password.")
    ] = None,
    logic_id: Annotated[
        str | None, Query(description="Partial filter by ONU logical ID.")
    ] = None,
    logic_pwd: Annotated[
        str | None, Query(description="Partial filter by ONU logical password.")
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomeONUOutSchema]:
    """
    Retrieve a paginated list of authorized ONUs on a specific FiberHome slot and PON.

    Queries `show authorization slot {slot} pon {pon}` via Telnet and supports
    case-insensitive partial filtering on text/identifier fields and exact filtering
    on `lic`, `ost` and `st`. Results can be sorted by `sort_by` and `sort_order` (defaulting to
    `id` ascending) and paginated with `page` and `limit`.
    """
    item_count, onus = await services.get_fiberhome_onus(
        db=db,
        olt_id=olt_id,
        slot=slot,
        pon=pon,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        onu_type=onu_type,
        st=st,
        lic=lic,
        ost=ost,
        phy_id=phy_id,
        phy_pwd=phy_pwd,
        logic_id=logic_id,
        logic_pwd=logic_pwd,
    )
    return schemas.ListOutSchema[schemas.FiberHomeONUOutSchema](
        data=onus,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@fiberhome_router.get(
    path="/pon-alarms",
    summary="List ONU state alarms on a FiberHome PON with filters, sorting, and pagination.",
)
async def get_pon_alarms(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    slot: utilities.SlotQueryParameter,
    pon: utilities.PONQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortFiberHomePONAlarmsBy] = "onu",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    status: Annotated[
        utilities.FiberHomePONAlarmStatus | None,
        Query(description="Exact filter by ONU alarm status."),
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomePONAlarmOutSchema]:
    """
    Retrieve a paginated list of ONU state alarms for a specific FiberHome PON.

    Queries `show onu_state slot {slot} pon {pon}` via Telnet and supports exact
    matching on `status`. Results can be sorted by
    `sort_by` and `sort_order` (defaulting to `onu` ascending) and paginated with
    `page` and `limit`.
    """
    item_count, alarms = await services.get_fiberhome_pon_alarms(
        db=db,
        olt_id=olt_id,
        slot=slot,
        pon=pon,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        status=status,
    )
    return schemas.ListOutSchema[schemas.FiberHomePONAlarmOutSchema](
        data=alarms,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@fiberhome_router.get(
    path="/onu-alarms",
    summary="List current alarms for a FiberHome ONU with filters, sorting, and pagination.",
)
async def get_onu_alarms(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    slot: utilities.SlotQueryParameter,
    pon: utilities.PONQueryParameter,
    onu: Annotated[int, Query(ge=1, description="Number of the ONU.")],
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortFiberHomeONUAlarmsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    description: Annotated[
        utilities.FiberHomeONUAlarmDescription | None,
        Query(description="Exact filter by alarm description."),
    ] = None,
    code: Annotated[
        str | None, Query(description="Exact filter by alarm code.")
    ] = None,
    begintime: Annotated[
        dt.datetime | None,
        Query(description="Minimum alarm start time (inclusive, ISO-8601)."),
    ] = None,
    endtime: Annotated[
        dt.datetime | None,
        Query(description="Maximum alarm end time (inclusive, ISO-8601)."),
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomeONUAlarmOutSchema]:
    """
    Retrieve a paginated list of current alarms for a specific FiberHome ONU.

    Queries `show alarm current obj 1/{slot}/{pon}/{onu}` via Telnet in
    `maintenance/alarm` and supports exact filtering on `description` and `code`,
    as well as inclusive datetime bounds on `begintime` and `endtime` (excluding
    alarms with `endtime is None` when `endtime` is provided). Results can be
    sorted by `sort_by` and `sort_order` (defaulting to `id` ascending) and
    paginated with `page` and `limit`.
    """
    item_count, alarms = await services.get_fiberhome_onu_alarms(
        db=db,
        olt_id=olt_id,
        slot=slot,
        pon=pon,
        onu=onu,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        description=description,
        code=code,
        begintime=begintime,
        endtime=endtime,
    )
    return schemas.ListOutSchema[schemas.FiberHomeONUAlarmOutSchema](
        data=alarms,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )
