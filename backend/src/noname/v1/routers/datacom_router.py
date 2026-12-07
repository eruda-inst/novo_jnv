from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import database, dependencies, schemas, services, utilities

command_router = APIRouter(prefix="/datacom", tags=["Datacom"])

DatabaseDependency = Annotated[AsyncSession, Depends(database.get_db)]


@command_router.get(
    path="/alarms", summary="List alarms from a Datacom OLT with pagination."
)
async def get_alarms(
    db: DatabaseDependency,
    # _: Annotated[None, Depends(dependencies.has_permission("datacom:ver"))],
    olt_id: Annotated[int, Query(ge=1, description="ID of the OLT.")],
    pon: Annotated[int, Query(ge=1, description="PON number.")],
    onu: Annotated[int | None, Query(ge=0, description="ONU number.")] = None,
    page: utilities.PageQueryParameter = 1,
    limit: utilities.LimitQueryParameter = 10,
) -> schemas.ListOutSchema[schemas.DatacomAlarmOutSchema]:
    """
    Retrieve a paginated list of active alarms from a Datacom OLT.

    Queries alarms on the specified PON port and, optionally, filters by a single ONU. Results are paginated using `page` and `limit`, and the response includes metadata with the total item count and page count.
    """
    item_count, alarms = await services.get_alarms(
        db=db, olt_id=olt_id, pon=pon, onu=onu, page=page, limit=limit
    )
    return schemas.ListOutSchema[schemas.DatacomAlarmOutSchema](
        data=alarms,
        meta=schemas.MetaOutSchema(page=page, limit=limit, item_count=item_count),
    )
