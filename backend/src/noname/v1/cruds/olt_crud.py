from collections.abc import Sequence

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import String, cast, func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import models, schemas, utilities

_OLT_SORT_COLUMNS = {
    "id": models.OLTModel.id,
    "ip_address": models.OLTModel.ip_address,
    "protocol": models.OLTModel.protocol,
    "port": models.OLTModel.port,
    "username": models.OLTModel.username,
    "vendor": models.OLTModel.vendor,
    "model": models.OLTModel.model,
    "name": models.OLTModel.name,
    "mac_address": models.OLTModel.mac_address,
    "pop_id": models.OLTModel.pop_id,
    "is_active": models.OLTModel.is_active,
    "created_at": models.OLTModel.created_at,
    "updated_at": models.OLTModel.updated_at,
}


async def create_olt(db: AsyncSession, data: schemas.OLTInSchema) -> models.OLTModel:
    olt_data = data.model_dump()
    new_olt = models.OLTModel(**olt_data)

    db.add(new_olt)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="OLT já existe."
        )

    await db.refresh(new_olt)

    return new_olt


async def get_olt_by(
    db: AsyncSession, id: PositiveInt | None = None
) -> models.OLTModel:
    if id is not None:
        stmt = select(models.OLTModel).where(models.OLTModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Forneça ID.",
        )

    olt = (await db.execute(stmt)).scalar_one_or_none()

    if olt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="OLT não encontrada."
        )

    return olt


async def get_all_olts_by(
    db: AsyncSession,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortOLTsBy,
    sort_order: utilities.SortOrderQueryParameter,
    ip_address: str | None = None,
    protocol: str | None = None,
    port: PositiveInt | None = None,
    vendor: str | None = None,
    model: str | None = None,
    name: str | None = None,
    mac_address: str | None = None,
    pop_id: PositiveInt | None = None,
    is_active: bool | None = None,
) -> tuple[NonNegativeInt, Sequence[models.OLTModel]]:
    stmt = select(models.OLTModel)
    count_stmt = select(func.count(models.OLTModel.id))

    if ip_address is not None:
        stmt = stmt.where(models.OLTModel.ip_address.ilike(f"%{ip_address}%"))
        count_stmt = count_stmt.where(
            models.OLTModel.ip_address.ilike(f"%{ip_address}%")
        )
    if protocol is not None:
        stmt = stmt.where(models.OLTModel.protocol.ilike(f"%{protocol}%"))
        count_stmt = count_stmt.where(models.OLTModel.protocol.ilike(f"%{protocol}%"))
    if port is not None:
        port_filter = cast(models.OLTModel.port, String).ilike(f"%{port}%")
        stmt = stmt.where(port_filter)
        count_stmt = count_stmt.where(port_filter)
    if vendor is not None:
        stmt = stmt.where(models.OLTModel.vendor.ilike(f"%{vendor}%"))
        count_stmt = count_stmt.where(models.OLTModel.vendor.ilike(f"%{vendor}%"))
    if model is not None:
        stmt = stmt.where(models.OLTModel.model.ilike(f"%{model}%"))
        count_stmt = count_stmt.where(models.OLTModel.model.ilike(f"%{model}%"))
    if name is not None:
        stmt = stmt.where(models.OLTModel.name.ilike(f"%{name}%"))
        count_stmt = count_stmt.where(models.OLTModel.name.ilike(f"%{name}%"))
    if mac_address is not None:
        stmt = stmt.where(models.OLTModel.mac_address.ilike(f"%{mac_address}%"))
        count_stmt = count_stmt.where(
            models.OLTModel.mac_address.ilike(f"%{mac_address}%")
        )
    if pop_id is not None:
        pop_filter = cast(models.OLTModel.pop_id, String).ilike(f"%{pop_id}%")
        stmt = stmt.where(pop_filter)
        count_stmt = count_stmt.where(pop_filter)
    if is_active is not None:
        stmt = stmt.where(models.OLTModel.is_active == is_active)
        count_stmt = count_stmt.where(models.OLTModel.is_active == is_active)

    item_count = (await db.execute(count_stmt)).scalar()
    item_count = item_count if item_count is not None else 0

    sort_column = _OLT_SORT_COLUMNS[sort_by]
    primary_order = sort_column.asc() if sort_order == "asc" else sort_column.desc()

    if sort_by != "id":
        tie_breaker = (
            models.OLTModel.id.asc()
            if sort_order == "asc"
            else models.OLTModel.id.desc()
        )
        stmt = stmt.order_by(primary_order, tie_breaker)
    else:
        stmt = stmt.order_by(primary_order)

    offset = (page - 1) * limit
    stmt = stmt.offset(offset).limit(limit)

    olts = (await db.execute(stmt)).scalars().all()
    return item_count, olts


async def update_olt_by(
    db: AsyncSession,
    data: schemas.OLTUpdateSchema,
    id: PositiveInt | None = None,
) -> models.OLTModel:
    if id is not None:
        stmt = select(models.OLTModel).where(models.OLTModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    olt = (await db.execute(stmt)).scalar_one_or_none()

    if olt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="OLT não encontrada."
        )

    update_data = data.model_dump(exclude_none=True)

    for field, value in update_data.items():
        setattr(olt, field, value)

    db.add(olt)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="OLT já existe."
        )

    await db.refresh(olt)

    return olt


async def delete_olt_by(db: AsyncSession, id: PositiveInt | None = None) -> None:
    if id is not None:
        stmt = select(models.OLTModel).where(models.OLTModel.id == id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Forneça ID."
        )

    olt = (await db.execute(stmt)).scalar_one_or_none()

    if olt is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="OLT não encontrada."
        )

    await db.delete(olt)

    try:
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Falha ao remover OLT.",
        )
