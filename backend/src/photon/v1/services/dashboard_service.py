import asyncio
import logging
import re
from contextlib import asynccontextmanager
from typing import Final

from cryptography.fernet import InvalidToken
from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from photon.v1 import clients, cruds, database, models, schemas, utilities

logger = logging.getLogger(__name__)

_GPON_RE: Final[re.Pattern[str]] = re.compile(
    r"(?ai)\b(\d+)/(\d+)/(\d+)-(?:onu)-(\d+)\b"
)

_OID_DATACOM_ONU_DESCR: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.3"
_OID_DATACOM_ONU_TYPE: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.4"
_OID_DATACOM_ONU_NAME: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.5"
_OID_DATACOM_ONU_STATUS: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.7"

_OID_FIBERHOME_ONU_SLOT: Final[str] = "1.3.6.1.4.1.5875.800.3.10.1.1.2"
_OID_FIBERHOME_ONU_PON: Final[str] = "1.3.6.1.4.1.5875.800.3.10.1.1.3"
_OID_FIBERHOME_ONU_ONU_ID: Final[str] = "1.3.6.1.4.1.5875.800.3.10.1.1.4"
_OID_FIBERHOME_ONU_STATUS: Final[str] = "1.3.6.1.4.1.5875.800.3.10.1.1.11"

_OID_VSOL_ONU_PHASE: Final[str] = "1.3.6.1.4.1.37950.1.1.6.1.1.1.1.5"
_OID_VSOL_ONU_AUTH_INFO: Final[str] = "1.3.6.1.4.1.37950.1.1.6.1.1.2.1.5"

_DATACOM_ONU_GPON_TYPE_CODE: Final[PositiveInt] = 270

_SNMP_OLT_CONCURRENCY: Final[int] = 10
_snmp_semaphore: Final[asyncio.Semaphore] = asyncio.Semaphore(_SNMP_OLT_CONCURRENCY)

_datacom_onus: dict[PositiveInt, list[schemas.DatacomDashboardONUOutSchema]] = {}
_fiberhome_onus: dict[PositiveInt, list[schemas.FiberHomeDashboardONUOutSchema]] = {}
_vsol_onus: dict[PositiveInt, list[schemas.VSOLDashboardONUOutSchema]] = {}


def _build_snmp_client(
    olt: models.OLTModel,
    expected_vendor: utilities.Vendor | None = None,
    *,
    require_v2c: bool = True,
) -> clients.SNMPClient:
    olt_label = olt.name or olt.ip_address

    if not bool(olt.is_active):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OLT '{olt_label}' está inativa.",
        )

    if expected_vendor is not None and str(olt.vendor) != expected_vendor:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fabricante '{olt.vendor}' não suportado.",
        )

    raw_version = str(olt.snmp_version)
    if raw_version == "2c":
        snmp_version: utilities.SNMPVersion = "2c"
    elif raw_version == "1" and not require_v2c:
        snmp_version = "1"
    else:
        detail = (
            f"OLT '{olt_label}' precisa usar SNMPv2c para esta operação (atual: '{raw_version}')."
            if require_v2c and raw_version == "1"
            else f"Versão SNMP '{raw_version}' não suportada para a OLT '{olt_label}'."
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail,
        )

    try:
        plain_community = (
            schemas.get_fernet().decrypt(str(olt.snmp_community).encode()).decode()
        )
    except InvalidToken as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Falha ao descriptografar a community SNMP da OLT '{olt_label}'.",
        ) from exc

    return clients.SNMPClient(
        hostname=str(olt.ip_address),
        community=plain_community,
        port=int(olt.snmp_port),  # type: ignore
        version=snmp_version,
    )


async def _get_datacom_onus(
    olt: models.OLTModel,
) -> list[schemas.DatacomDashboardONUOutSchema]:
    items = {}
    client = _build_snmp_client(olt=olt, expected_vendor=utilities.Vendor.DATACOM)

    async with client:
        onuif_descr, onuif_type, onuif_name, onuif_oper_status = await asyncio.gather(
            client.bulk_walk(oid=_OID_DATACOM_ONU_DESCR),
            client.bulk_walk(oid=_OID_DATACOM_ONU_TYPE),
            client.bulk_walk(oid=_OID_DATACOM_ONU_NAME),
            client.bulk_walk(oid=_OID_DATACOM_ONU_STATUS),
        )

    for snmp_index, type_ in onuif_type.items():
        if type_ == _DATACOM_ONU_GPON_TYPE_CODE:
            items[snmp_index] = {"snmp_index": snmp_index}

    for snmp_index, description in onuif_descr.items():
        if (
            snmp_index in items
            and (match := _GPON_RE.search(description.strip())) is not None
        ):
            items[snmp_index]["olt_id"] = olt.id
            items[snmp_index]["snmp_index"] = snmp_index
            items[snmp_index]["chassis"] = int(match.group(1))
            items[snmp_index]["slot"] = int(match.group(2))
            items[snmp_index]["pon"] = int(match.group(3))
            items[snmp_index]["onu"] = int(match.group(4))

    for snmp_index, onu_name in onuif_name.items():
        if snmp_index in items:
            items[snmp_index]["name"] = onu_name

    for snmp_index, status_ in onuif_oper_status.items():
        if snmp_index in items:
            items[snmp_index]["status"] = status_

    return [schemas.DatacomDashboardONUOutSchema(**item) for item in items.values()]


async def _get_fiberhome_onus(
    olt: models.OLTModel,
) -> list[schemas.FiberHomeDashboardONUOutSchema]:
    items = {}
    client = _build_snmp_client(olt=olt, expected_vendor=utilities.Vendor.FIBERHOME)

    async with client:
        onuif_slot, onuif_pon, onuif_onu_id, onuif_status = await asyncio.gather(
            client.bulk_walk(oid=_OID_FIBERHOME_ONU_SLOT),
            client.bulk_walk(oid=_OID_FIBERHOME_ONU_PON),
            client.bulk_walk(oid=_OID_FIBERHOME_ONU_ONU_ID),
            client.bulk_walk(oid=_OID_FIBERHOME_ONU_STATUS),
        )

    for snmp_index, slot in onuif_slot.items():
        items[snmp_index] = {"olt_id": olt.id, "snmp_index": snmp_index, "slot": slot}

    for snmp_index, pon in onuif_pon.items():
        if snmp_index in items:
            items[snmp_index]["pon"] = pon

    for snmp_index, onu in onuif_onu_id.items():
        if snmp_index in items:
            items[snmp_index]["onu"] = onu

    for snmp_index, status_ in onuif_status.items():
        if snmp_index in items:
            items[snmp_index]["status"] = status_

    return [schemas.FiberHomeDashboardONUOutSchema(**item) for item in items.values()]


async def _get_vsol_onus(
    olt: models.OLTModel,
) -> list[schemas.VSOLDashboardONUOutSchema]:
    items = {}
    client = _build_snmp_client(olt=olt, expected_vendor=utilities.Vendor.VSOL)

    async with client:
        onuif_phase, onuif_auth_info = await asyncio.gather(
            client.bulk_walk(oid=_OID_VSOL_ONU_PHASE),
            client.bulk_walk(oid=_OID_VSOL_ONU_AUTH_INFO),
        )

    for id, status_ in onuif_phase.items():
        items[id] = {
            "olt_id": olt.id,
            "id": id,
            "pon": int(id.split(".")[0]),
            "onu": int(id.split(".")[1]),
            "status": status_,
        }

    for id, serial_number in onuif_auth_info.items():
        if id in items:
            items[id]["serial_number"] = serial_number

    return [schemas.VSOLDashboardONUOutSchema(**item) for item in items.values()]


def _sort_datacom_onus(
    onus: list[schemas.DatacomDashboardONUOutSchema],
    sort_by: utilities.SortDatacomDashboardBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.DatacomDashboardONUOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "snmp_index":
        return sorted(onus, key=lambda onu: int(onu.snmp_index), reverse=is_desc)

    if sort_by == "chassis":
        return sorted(
            onus, key=lambda onu: (onu.chassis, int(onu.snmp_index)), reverse=is_desc
        )

    if sort_by == "pon":
        return sorted(
            onus, key=lambda onu: (onu.pon, int(onu.snmp_index)), reverse=is_desc
        )

    if sort_by == "onu":
        return sorted(
            onus, key=lambda onu: (onu.onu, int(onu.snmp_index)), reverse=is_desc
        )

    if sort_by == "name":
        with_name = sorted(
            (onu for onu in onus if onu.name is not None),
            key=lambda onu: ((onu.name or "").lower(), int(onu.snmp_index)),
            reverse=is_desc,
        )
        without_name = sorted(
            (onu for onu in onus if onu.name is None),
            key=lambda onu: int(onu.snmp_index),
            reverse=is_desc,
        )
        return with_name + without_name

    return sorted(
        onus, key=lambda onu: (onu.status, int(onu.snmp_index)), reverse=is_desc
    )


def _sort_fiberhome_onus(
    onus: list[schemas.FiberHomeDashboardONUOutSchema],
    sort_by: utilities.SortFiberHomeDashboardBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.FiberHomeDashboardONUOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "snmp_index":
        return sorted(onus, key=lambda onu: int(onu.snmp_index), reverse=is_desc)

    if sort_by == "slot":
        return sorted(
            onus, key=lambda onu: (onu.slot, int(onu.snmp_index)), reverse=is_desc
        )

    if sort_by == "pon":
        return sorted(
            onus, key=lambda onu: (onu.pon, int(onu.snmp_index)), reverse=is_desc
        )

    if sort_by == "onu":
        return sorted(
            onus, key=lambda onu: (onu.onu, int(onu.snmp_index)), reverse=is_desc
        )

    return sorted(
        onus, key=lambda onu: (onu.status, int(onu.snmp_index)), reverse=is_desc
    )


def _sort_vsol_onus(
    onus: list[schemas.VSOLDashboardONUOutSchema],
    sort_by: utilities.SortVSOLDashboardBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.VSOLDashboardONUOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "onu":
        return sorted(onus, key=lambda onu: int(onu.onu), reverse=is_desc)

    if sort_by == "pon":
        return sorted(onus, key=lambda onu: (onu.pon, int(onu.onu)), reverse=is_desc)

    if sort_by == "serial_number":
        return sorted(
            onus, key=lambda onu: (onu.serial_number.lower(), onu.onu), reverse=is_desc
        )

    return sorted(onus, key=lambda onu: (onu.status, int(onu.onu)), reverse=is_desc)


async def get_datacom_dashboards(
    db: AsyncSession,
    olt_id: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortDatacomDashboardBy,
    sort_order: utilities.SortOrderQueryParameter,
    chassis: PositiveInt | None = None,
    slot: PositiveInt | None = None,
    pon: PositiveInt | None = None,
    onu: NonNegativeInt | None = None,
    name: str | None = None,
    status: utilities.DatacomDashboardStatusLabel | None = None,
) -> tuple[NonNegativeInt, list[schemas.DatacomDashboardONUOutSchema]]:
    if olt_id not in _datacom_onus or not bool(len(_datacom_onus.items())):
        olt = await cruds.get_olt_by(db=db, id=olt_id)
        onus = await _get_datacom_onus(olt)
        _datacom_onus[olt_id] = onus
    else:
        onus = _datacom_onus[olt_id]

    if chassis is not None:
        onus = [entry for entry in onus if chassis == entry.chassis]

    if slot is not None:
        onus = [entry for entry in onus if slot == entry.slot]

    if pon is not None:
        onus = [entry for entry in onus if pon == entry.pon]

    if onu is not None:
        onus = [entry for entry in onus if onu == entry.onu]

    if name is not None and name.strip():
        name_filter = name.strip().lower()
        onus = [
            entry
            for entry in onus
            if entry.name is not None
            and entry.name.strip()
            and name_filter in entry.name.lower()
        ]

    if status is not None:
        onus = [entry for entry in onus if status == entry.status]

    onus = _sort_datacom_onus(onus=onus, sort_by=sort_by, sort_order=sort_order)
    item_count = len(onus)
    offset = (page - 1) * limit
    paginated_onus = onus[offset : offset + limit]

    return item_count, paginated_onus


async def get_fiberhome_dashboards(
    db: AsyncSession,
    olt_id: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortFiberHomeDashboardBy,
    sort_order: utilities.SortOrderQueryParameter,
    slot: PositiveInt | None = None,
    pon: PositiveInt | None = None,
    onu: NonNegativeInt | None = None,
    status: utilities.FiberHomeDashboardStatusLabel | None = None,
) -> tuple[NonNegativeInt, list[schemas.FiberHomeDashboardONUOutSchema]]:
    if olt_id not in _fiberhome_onus or not bool(len(_fiberhome_onus.items())):
        olt = await cruds.get_olt_by(db=db, id=olt_id)
        onus = await _get_fiberhome_onus(olt)
        _fiberhome_onus[olt_id] = onus
    else:
        onus = _fiberhome_onus[olt_id]

    if slot is not None:
        onus = [entry for entry in onus if slot == entry.slot]

    if pon is not None:
        onus = [entry for entry in onus if pon == entry.pon]

    if onu is not None:
        onus = [entry for entry in onus if onu == entry.onu]

    if status is not None:
        onus = [entry for entry in onus if status == entry.status]

    onus = _sort_fiberhome_onus(onus=onus, sort_by=sort_by, sort_order=sort_order)
    item_count = len(onus)
    offset = (page - 1) * limit
    paginated_onus = onus[offset : offset + limit]

    return item_count, paginated_onus


async def get_vsol_dashboards(
    db: AsyncSession,
    olt_id: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortVSOLDashboardBy,
    sort_order: utilities.SortOrderQueryParameter,
    pon: PositiveInt | None = None,
    onu: NonNegativeInt | None = None,
    serial_number: str | None = None,
    status: utilities.VSOLDashboardStatusLabel | None = None,
) -> tuple[NonNegativeInt, list[schemas.VSOLDashboardONUOutSchema]]:
    if olt_id not in _vsol_onus or not bool(len(_vsol_onus.items())):
        olt = await cruds.get_olt_by(db=db, id=olt_id)
        onus = await _get_vsol_onus(olt)
        _vsol_onus[olt_id] = onus
    else:
        onus = _vsol_onus[olt_id]

    if pon is not None:
        onus = [entry for entry in onus if pon == entry.pon]

    if onu is not None:
        onus = [entry for entry in onus if onu == entry.onu]

    if serial_number is not None and serial_number.strip():
        filter = serial_number.strip().lower()
        onus = [entry for entry in onus if filter in entry.serial_number.lower()]

    if status is not None:
        onus = [entry for entry in onus if status == entry.status]

    onus = _sort_vsol_onus(onus=onus, sort_by=sort_by, sort_order=sort_order)
    item_count = len(onus)
    offset = (page - 1) * limit
    paginated_onus = onus[offset : offset + limit]

    return item_count, paginated_onus


async def _update_datacom_olt(
    olt: models.OLTModel,
) -> tuple[PositiveInt, list[schemas.DatacomDashboardONUOutSchema] | None]:
    async with _snmp_semaphore:
        try:
            return olt.id, await _get_datacom_onus(olt)  # type: ignore
        except (OSError, RuntimeError, ValueError, HTTPException) as exc:
            logger.warning("Falha ao atualizar OLT Datacom %s: %s", olt.id, exc)
            return olt.id, None  # type: ignore


async def update_datacom_dashboards() -> None:
    async with asynccontextmanager(database.get_db)() as db:
        stmt = select(models.OLTModel).where(
            models.OLTModel.is_active == True,
            models.OLTModel.vendor == utilities.Vendor.DATACOM,
        )
        olts = (await db.execute(stmt)).scalars().all()

        results = await asyncio.gather(
            *(_update_datacom_olt(olt) for olt in olts),
            return_exceptions=True,
        )

        for result in results:
            if isinstance(result, asyncio.CancelledError):
                raise result
            if isinstance(result, BaseException):
                logger.error(
                    "Erro inesperado ao atualizar dashboards Datacom: %s", result
                )
                continue
            olt_id, onus = result
            if onus is not None:
                _datacom_onus[olt_id] = onus


async def _update_fiberhome_olt(
    olt: models.OLTModel,
) -> tuple[PositiveInt, list[schemas.FiberHomeDashboardONUOutSchema] | None]:
    async with _snmp_semaphore:
        try:
            return olt.id, await _get_fiberhome_onus(olt)  # type: ignore
        except (OSError, RuntimeError, ValueError, HTTPException) as exc:
            logger.warning("Falha ao atualizar OLT FiberHome %s: %s", olt.id, exc)
            return olt.id, None  # type: ignore


async def update_fiberhome_dashboards() -> None:
    async with asynccontextmanager(database.get_db)() as db:
        stmt = select(models.OLTModel).where(
            models.OLTModel.is_active == True,
            models.OLTModel.vendor == utilities.Vendor.FIBERHOME,
        )
        olts = (await db.execute(stmt)).scalars().all()

        results = await asyncio.gather(
            *(_update_fiberhome_olt(olt) for olt in olts),
            return_exceptions=True,
        )

        for result in results:
            if isinstance(result, asyncio.CancelledError):
                raise result
            if isinstance(result, BaseException):
                logger.error(
                    "Erro inesperado ao atualizar dashboards FiberHome: %s", result
                )
                continue
            olt_id, onus = result
            if onus is not None:
                _fiberhome_onus[olt_id] = onus


async def _update_vsol_olt(
    olt: models.OLTModel,
) -> tuple[PositiveInt, list[schemas.VSOLDashboardONUOutSchema] | None]:
    async with _snmp_semaphore:
        try:
            return olt.id, await _get_vsol_onus(olt)  # type: ignore
        except (OSError, RuntimeError, ValueError, HTTPException) as exc:
            logger.warning("Falha ao atualizar OLT V-SOL %s: %s", olt.id, exc)
            return olt.id, None  # type: ignore


async def update_vsol_dashboards() -> None:
    async with asynccontextmanager(database.get_db)() as db:
        stmt = select(models.OLTModel).where(
            models.OLTModel.is_active == True,
            models.OLTModel.vendor == utilities.Vendor.VSOL,
        )
        olts = (await db.execute(stmt)).scalars().all()

        results = await asyncio.gather(
            *(_update_vsol_olt(olt) for olt in olts),
            return_exceptions=True,
        )

        for result in results:
            if isinstance(result, asyncio.CancelledError):
                raise result
            if isinstance(result, BaseException):
                logger.error(
                    "Erro inesperado ao atualizar dashboards V-SOL: %s", result
                )
                continue
            olt_id, onus = result
            if onus is not None:
                _vsol_onus[olt_id] = onus
