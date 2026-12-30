from typing import Annotated

from fastapi import APIRouter, Depends, Query

from noname.v1 import dependencies, schemas, services, utilities

dashboard_router = APIRouter(prefix="/dashboards", tags=["Dashboards"])

type _ReadPermission = Annotated[
    None, Depends(dependencies.has_permission("dashboards:ver"))
]


@dashboard_router.get(
    path="/datacom",
    summary="List ONUs from a Datacom OLT for the dashboard with filters, sorting, and pagination.",
)
async def get_datacom_dashboards(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[
        utilities.SortDatacomDashboardBy
    ] = "snmp_index",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    chassis: Annotated[
        int | None, Query(ge=1, description="Exact filter by chassis number.")
    ] = None,
    slot: Annotated[
        int | None, Query(ge=1, description="Exact filter by slot number.")
    ] = None,
    pon: Annotated[
        int | None, Query(ge=1, description="Exact filter by PON port number.")
    ] = None,
    onu: Annotated[
        int | None, Query(ge=0, description="Exact filter by ONU number.")
    ] = None,
    name: Annotated[
        str | None, Query(description="Partial filter by ONU name.")
    ] = None,
    status: Annotated[
        utilities.DatacomDashboardStatusLabel | None,
        Query(description="Exact filter by operational status."),
    ] = None,
) -> schemas.ListOutSchema[schemas.DatacomDashboardONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a Datacom OLT for the dashboard, optionally filtered and sorted.

    Queries the Datacom SNMP ONU interface table and supports exact filtering on `chassis`, `slot`, `pon`, `onu`, and `status`, as well as case-insensitive partial matching on `name`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `snmp_index` in ascending order, with null `name` values placed last when sorting by name), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, onus = await services.get_datacom_dashboards(
        db=db,
        olt_id=olt_id,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        chassis=chassis,
        slot=slot,
        pon=pon,
        onu=onu,
        name=name,
        status=status,
    )
    return schemas.ListOutSchema[schemas.DatacomDashboardONUOutSchema](
        data=onus,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@dashboard_router.get(
    path="/fiberhome",
    summary="List ONUs from a FiberHome OLT for the dashboard with filters, sorting, and pagination.",
)
async def get_fiberhome_dashboards(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[
        utilities.SortFiberHomeDashboardBy
    ] = "snmp_index",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    slot: Annotated[
        int | None, Query(ge=1, description="Exact filter by slot number.")
    ] = None,
    pon: Annotated[
        int | None, Query(ge=1, description="Exact filter by PON port number.")
    ] = None,
    onu: Annotated[
        int | None, Query(ge=0, description="Exact filter by ONU number.")
    ] = None,
    status: Annotated[
        utilities.FiberHomeDashboardStatusLabel | None,
        Query(description="Exact filter by operational status."),
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomeDashboardONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a FiberHome OLT for the dashboard, optionally filtered and sorted.

    Queries the FiberHome SNMP ONU interface table and supports exact filtering on `slot`, `pon`, `onu`, and `status`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `snmp_index` in ascending order, are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, onus = await services.get_fiberhome_dashboards(
        db=db,
        olt_id=olt_id,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        slot=slot,
        pon=pon,
        onu=onu,
        status=status,
    )
    return schemas.ListOutSchema[schemas.FiberHomeDashboardONUOutSchema](
        data=onus,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )


@dashboard_router.get(
    path="/vsol",
    summary="List ONUs from a V-SOL OLT for the dashboard with filters, sorting, and pagination.",
)
async def get_vsol_dashboards(
    db: utilities.DatabaseDependency,
    _: _ReadPermission,
    olt_id: utilities.OLT_IDQueryParameter,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
    sort_by: utilities.SortByQueryParameter[utilities.SortVSOLDashboardBy] = "onu",
    sort_order: utilities.SortOrderQueryParameter = "asc",
    pon: Annotated[
        int | None, Query(ge=1, description="Exact filter by PON port number.")
    ] = None,
    onu: Annotated[
        int | None, Query(ge=0, description="Exact filter by ONU number.")
    ] = None,
    serial_number: Annotated[
        str | None, Query(description="Partial filter by serial number.")
    ] = None,
    status: Annotated[
        utilities.VSOLDashboardStatusLabel | None,
        Query(description="Exact filter by operational status."),
    ] = None,
) -> schemas.ListOutSchema[schemas.VSOLDashboardONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a V-SOL OLT for the dashboard, optionally filtered and sorted.

    Queries the V-SOL SNMP ONU interface table and supports exact filtering on `pon`, `onu`, and `status`, as well as case-insensitive partial matching on `serial_number`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `onu` in ascending order, are paginated using `page` and `limit`, and the response includes metadata with the total item count.
    """
    item_count, onus = await services.get_vsol_dashboards(
        db=db,
        olt_id=olt_id,
        page=page,
        limit=limit,
        sort_by=sort_by,
        sort_order=sort_order,
        pon=pon,
        onu=onu,
        serial_number=serial_number,
        status=status,
    )
    return schemas.ListOutSchema[schemas.VSOLDashboardONUOutSchema](
        data=onus,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )
