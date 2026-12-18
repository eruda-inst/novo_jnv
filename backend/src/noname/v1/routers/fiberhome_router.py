from typing import Annotated

from fastapi import APIRouter, Depends, Query

fiberhome_router = APIRouter(prefix="/fiberhome", tags=["FiberHome"])

from noname.v1 import dependencies, schemas, services, utilities

type _ReadPermission = Annotated[
    None, Depends(dependencies.has_permission("fiberhome:ver"))
]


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
        str | None, Query(description="Partial filter by status.")
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomePONOutSchema]:
    """
    Retrieve a paginated list of PONs from a FiberHome OLT, optionally filtered and sorted.

    Queries authorized PONs on the specified slot and supports case-insensitive partial matching on `status`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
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
    summary="List ONUs from a FiberHome OLT with filters, sorting, and pagination.",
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
        str | None, Query(description="Partial filter by ONU type.")
    ] = None,
    st: Annotated[str | None, Query(description="Partial filter by ST.")] = None,
    lic: Annotated[int | None, Query(ge=1, description="Exact filter by LIC.")] = None,
    ost: Annotated[str | None, Query(description="Partial filter by OST.")] = None,
    phy_id: Annotated[
        str | None, Query(description="Partial filter by physical ID.")
    ] = None,
    phy_pwd: Annotated[
        str | None, Query(description="Partial filter by physical password.")
    ] = None,
    logic_id: Annotated[
        str | None, Query(description="Partial filter by logical ID.")
    ] = None,
    logic_pwd: Annotated[
        str | None, Query(description="Partial filter by logical password.")
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomeONUOutSchema]:
    """
    Retrieve a paginated list of ONUs from a FiberHome OLT, optionally filtered and sorted.

    Queries authorized ONUs on the specified slot and PON port and supports case-insensitive partial matching on `onu_type`, `st`, `ost`, `phy_id`, `phy_pwd`, `logic_id`, and `logic_pwd`, as well as exact filtering on `lic`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `id` in ascending order, with null `logic_id` and `logic_pwd` values placed last), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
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


@fiberhome_router.get(path="/pon-alarms", summary="Summary.")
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
        str | None, Query(description="Partial filter by status.")
    ] = None,
) -> schemas.ListOutSchema[schemas.FiberHomePONAlarmOutSchema]:
    """
    Retrieve a paginated list of PON alarms from a FiberHome OLT, optionally filtered and sorted.

    Queries authorized PONs on the specified slot and PON and supports case-insensitive partial matching on `status`. Results can be sorted by `sort_by` and `sort_order` (defaulting to `onu` in ascending order), are paginated using `page` and `limit`, and the response includes metadata with the total item count.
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
