import datetime as dt
from typing import Annotated, Literal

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
        utilities.VSOLPONStatus | None,
        Query(description="Exact filter by operational status."),
    ] = None,
    duplex: Annotated[
        utilities.VSOLPONDuplex | None,
        Query(description="Exact filter by duplex mode."),
    ] = None,
    speed: Annotated[
        utilities.VSOLPONSpeed | None,
        Query(description="Exact filter by port speed."),
    ] = None,
    type: Annotated[
        utilities.VSOLPONType | None,
        Query(description="Exact filter by interface type."),
    ] = None,
) -> schemas.ListOutSchema[schemas.VSOLPONOutSchema]:
    """
    Retrieve a paginated list of PON ports from a V-SOL OLT, optionally filtered and sorted.

    Queries interface details via `show interface brief` and supports case-insensitive
    partial matching on `description` as well as exact filtering on `status`, `duplex`,
    `speed`, and `type`. Results can be sorted by `sort_by` and `sort_order` (defaulting
    to `id` in ascending order), are paginated using `page` and `limit`, and the response
    includes metadata with the total item count.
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
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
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
        utilities.VSOLONUEnableDisable | None,
        Query(description="Exact filter by admin state."),
    ] = None,
    omcc_state: Annotated[
        utilities.VSOLONUEnableDisable | None,
        Query(description="Exact filter by OMCC state."),
    ] = None,
    phase_state: Annotated[
        utilities.VSOLONUPhaseState | None,
        Query(description="Exact filter by phase state."),
    ] = None,
    channel: Annotated[
        str | None, Query(description="Partial filter by channel.")
    ] = None,
    model: Annotated[str | None, Query(description="Partial filter by model.")] = None,
    profile: Annotated[
        str | None, Query(description="Partial filter by profile.")
    ] = None,
    mode: Annotated[
        utilities.VSOLONUMode | None, Query(description="Exact filter by mode.")
    ] = None,
) -> schemas.ListOutSchema[schemas.VSOLONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a V-SOL OLT, optionally filtered and sorted.

    Queries ONU state and info via `show onu state <pon>` and `show onu info <pon>`,
    supporting exact filtering on `admin_state`, `omcc_state`, `phase_state`, and
    `mode`, as well as case-insensitive partial matching on `channel`, `model`, and
    `profile`. Results can be sorted by `sort_by` and `sort_order` (defaulting to
    `id` in ascending order), are paginated using `page` and `limit`, and the response
    includes metadata with the total item count.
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


@vsol_router.get(
    path="/alarms",
    summary="List alarms from a V-SOL OLT with filters, sorting, and pagination.",
)
async def get_alarms(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortVSOLAlarmsBy] = "severity",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    start_date: Annotated[
        dt.date | None, Query(description="Lower bound filter for alarm date.")
    ] = None,
    end_date: Annotated[
        dt.date | None, Query(description="Upper bound filter for alarm date.")
    ] = None,
    start_time: Annotated[
        dt.time | None, Query(description="Lower bound filter for alarm time.")
    ] = None,
    end_time: Annotated[
        dt.time | None, Query(description="Upper bound filter for alarm time.")
    ] = None,
    severity: Annotated[
        utilities.VSOLAlarmSeverity | Literal["all"],
        Query(
            description="Alarm severity level to query via syslog (`all` for all levels)."
        ),
    ] = "all",
    event_type: Annotated[
        utilities.VSOLAlarmEventType | None,
        Query(description="Exact filter by alarm event type."),
    ] = None,
    pon: utilities.PONQueryParameter | None = None,
    onu: Annotated[int | None, Query(ge=1, description="Filter by ONU ID.")] = None,
    serial: Annotated[
        str | None, Query(description="Partial filter by ONU serial number.")
    ] = None,
    info: Annotated[
        str | None, Query(description="Partial filter by alarm details.")
    ] = None,
    is_resolved: Annotated[
        bool | None, Query(description="Filter by resolution status.")
    ] = None,
) -> schemas.ListOutSchema[schemas.VSOLAlarmOutSchema]:
    """
    Retrieve a paginated list of alarms from a V-SOL OLT, optionally filtered and sorted.

    Queries syslog entries via `show syslog` (or `show syslog level <severity>`) and
    supports filtering by date/time range, ONU/PON identifiers, resolution status,
    exact matching on `severity` (when not `all`) and `event_type`, and
    case-insensitive partial matching on `serial` and `info`. Results can be sorted
    by `sort_by` and `sort_order` (defaulting to `severity` in ascending order), are
    paginated using `page` and `limit`, and the response includes metadata with the
    total item count.
    """
    item_count, alarms = await services.get_vsol_alarms(
        db=db,
        olt_id=olt_id,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        start_date=start_date,
        end_date=end_date,
        start_time=start_time,
        end_time=end_time,
        severity=severity,
        event_type=event_type,
        pon=pon,
        onu=onu,
        serial=serial,
        info=info,
        is_resolved=is_resolved,
    )
    return schemas.ListOutSchema[schemas.VSOLAlarmOutSchema](
        data=alarms,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )
