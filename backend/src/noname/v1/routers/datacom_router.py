import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from noname.v1 import dependencies, schemas, services, utilities

datacom_router = APIRouter(prefix="/datacom", tags=["Datacom"])

type _ReadPermission = Annotated[
    None, Depends(dependencies.has_permission("datacom:ver"))
]


@datacom_router.get(
    path="/slots",
    summary="List slots from a Datacom OLT with filters, sorting, and pagination.",
)
async def get_slots(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortDatacomSlotsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    model: Annotated[str | None, Query(description="Partial filter by model.")] = None,
    role: Annotated[
        utilities.DatacomSlotRole | None, Query(description="Exact filter by role.")
    ] = None,
    status: Annotated[
        utilities.DatacomSlotStatus | None,
        Query(description="Exact filter by status."),
    ] = None,
    firmware_version: Annotated[
        str | None, Query(description="Partial filter by firmware version.")
    ] = None,
) -> schemas.ListOutSchema[schemas.DatacomSlotOutSchema]:
    """
    Retrieve a paginated list of slots from a Datacom OLT, optionally filtered and sorted.

    Queries platform slots on the specified OLT and supports case-insensitive partial matching on `model` and `firmware_version`, as well as exact filtering on `role` and `status`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order, are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, slots = await services.get_datacom_slots(
        db=db,
        olt_id=olt_id,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        model=model,
        role=role,
        status=status,
        firmware_version=firmware_version,
    )
    return schemas.ListOutSchema[schemas.DatacomSlotOutSchema](
        data=slots,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@datacom_router.get(
    path="/pons",
    summary="List PONs from a Datacom OLT with filters, sorting, and pagination.",
)
async def get_pons(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    slot: utilities.SlotQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortDatacomPONsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    ds_fec: Annotated[
        utilities.EnabledDisabled | None,
        Query(description="Exact filter by DS FEC."),
    ] = None,
    us_fec: Annotated[
        utilities.EnabledDisabled | None,
        Query(description="Exact filter by US FEC."),
    ] = None,
    admin: Annotated[
        utilities.EnabledDisabled | None, Query(description="Exact filter by admin.")
    ] = None,
    link: Annotated[
        utilities.UpDown | None, Query(description="Exact filter by link.")
    ] = None,
    transceiver_type: Annotated[
        str | None, Query(description="Partial filter by transceiver type.")
    ] = None,
) -> schemas.ListOutSchema[schemas.DatacomPONOutSchema]:
    """
    Retrieve a paginated list of PONs from a Datacom OLT, optionally filtered and sorted.

    Queries PON ports on the specified slot and supports exact filtering on `ds_fec`, `us_fec`, `admin`, and `link`, as well as case-insensitive partial matching on `transceiver_type`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order, with null `transceiver_type` values placed last), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, pons = await services.get_datacom_pons(
        db=db,
        olt_id=olt_id,
        slot=slot,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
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
    olt_id: utilities.OLT_IDQueryParameter,
    slot: utilities.SlotQueryParameter,
    pon: utilities.PONQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortDatacomONUsBy] = "id",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    serial: Annotated[
        str | None, Query(description="Partial filter by serial number.")
    ] = None,
    oper_state: Annotated[
        utilities.UpDown | None,
        Query(description="Exact filter by operational state."),
    ] = None,
    software_download_state: Annotated[
        utilities.DatacomONUSoftwareDownloadState | None,
        Query(description="Exact filter by software download state."),
    ] = None,
    name: Annotated[str | None, Query(description="Partial filter by name.")] = None,
) -> schemas.ListOutSchema[schemas.DatacomONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a Datacom OLT, optionally filtered and sorted.

    Queries ONUs on the specified slot and PON port and supports case-insensitive partial matching on `serial` and `name`, as well as exact filtering on `oper_state` and `software_download_state`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order, with null `name` values placed last), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, onus = await services.get_datacom_onus(
        db=db,
        olt_id=olt_id,
        slot=slot,
        pon=pon,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        serial=serial,
        oper_state=oper_state,
        software_download_state=software_download_state,
        name=name,
    )
    return schemas.ListOutSchema[schemas.DatacomONUOutSchema](
        data=onus,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@datacom_router.get(
    path="/alarms",
    summary="List alarms from a Datacom OLT with filters, sorting, and pagination.",
)
async def get_alarms(
    db: utilities.DatabaseDependency,
    # _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    slot: utilities.SlotQueryParameter,
    pon: utilities.PONQueryParameter,
    onu: Annotated[int | None, Query(ge=0, description="ONU number.")] = None,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortDatacomAlarmsBy] = "time",
    sort_order: utilities.SortOrderQueryParameter = "desc",
    name: Annotated[
        utilities.DatacomAlarmName | None,
        Query(description="Exact filter by alarm name."),
    ] = None,
    severity: Annotated[
        utilities.DatacomAlarmSeverity | None,
        Query(description="Exact filter by severity."),
    ] = None,
    unstable: Annotated[
        utilities.DatacomAlarmUnstable | None,
        Query(description="Exact filter by unstable state."),
    ] = None,
    start_time: Annotated[
        dt.datetime | None,
        Query(description="Filter alarms raised at or after this UTC timestamp."),
    ] = None,
    end_time: Annotated[
        dt.datetime | None,
        Query(description="Filter alarms raised at or before this UTC timestamp."),
    ] = None,
) -> schemas.ListOutSchema[schemas.DatacomAlarmOutSchema]:
    """
    Retrieve a paginated list of active alarms from a Datacom OLT, optionally filtered and sorted.

    Queries alarms on the specified slot and PON port and, optionally, filters by a single ONU. Supports exact filtering on `name`, `severity`, and `unstable`, as well as inclusive UTC time-range filtering via `start_time` and `end_time`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `time` in descending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, alarms = await services.get_datacom_alarms(
        db=db,
        olt_id=olt_id,
        slot=slot,
        pon=pon,
        onu=onu,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        name=name,
        severity=severity,
        unstable=unstable,
        start_time=start_time,
        end_time=end_time,
    )
    return schemas.ListOutSchema[schemas.DatacomAlarmOutSchema](
        data=alarms,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )
