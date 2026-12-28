import asyncio
import re
from typing import Final

from cryptography.fernet import InvalidToken
from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import clients, models, schemas, utilities

_GPON_RE: Final[re.Pattern[str]] = re.compile(
    r"(?ai)\b(\d+)/(\d+)/(\d+)-(?:onu)-(\d+)\b"
)

_OID_DATACOM_ONU_DESCR: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.3"
_OID_DATACOM_ONU_TYPE: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.4"
_OID_ONU_DATACOM_NAME: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.5"
_OID_ONU_DATACOM_STATUS: Final[str] = "1.3.6.1.4.1.3709.3.6.2.1.1.7"

_ONU_GPON_TYPE_CODE: Final[PositiveInt] = 270


_datacom_onus: dict[PositiveInt, list[schemas.DatacomDashboardONUOutSchema]] = {}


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
    items = []
    onus: list[schemas.DatacomDashboardONUOutSchema] = []
    client = _build_snmp_client(olt=olt, expected_vendor=utilities.Vendor.DATACOM)

    async with client:
        onuif_descr, onuif_type, onuif_name, onuif_oper_status = await asyncio.gather(
            client.bulk_walk(oid=_OID_DATACOM_ONU_DESCR),
            client.bulk_walk(oid=_OID_DATACOM_ONU_TYPE),
            client.bulk_walk(oid=_OID_ONU_DATACOM_NAME),
            client.bulk_walk(oid=_OID_ONU_DATACOM_STATUS),
        )

    for snmp_index, type_ in onuif_type.items():
        if type_ == _ONU_GPON_TYPE_CODE:
            items.append({"snmp_index": snmp_index})

    for snmp_index, description in onuif_descr.items():
        if (
            item := next(
                (item for item in items if item["snmp_index"] == snmp_index),
                None,
            )
        ) is not None:
            if (match := _GPON_RE.search(description.strip())) is None:
                continue

            item["olt_id"] = olt.id
            item["snmp_index"] = snmp_index
            item["chassis"] = int(match.group(1))
            item["slot"] = int(match.group(2))
            item["pon"] = int(match.group(3))
            item["onu"] = int(match.group(4))

    for snmp_index, onu_name in onuif_name.items():
        if (
            item := next(
                (item for item in items if item["snmp_index"] == snmp_index),
                None,
            )
        ) is not None:
            item["name"] = onu_name

    for snmp_index, status_code in onuif_oper_status.items():
        if (
            item := next(
                (item for item in items if item["snmp_index"] == snmp_index),
                None,
            )
        ) is not None:
            item["status"] = status_code

    onus = [schemas.DatacomDashboardONUOutSchema(**item) for item in items]

    return onus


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
            onus,
            key=lambda onu: (onu.chassis, int(onu.snmp_index)),
            reverse=is_desc,
        )

    if sort_by == "pon":
        return sorted(
            onus,
            key=lambda onu: (onu.pon, int(onu.snmp_index)),
            reverse=is_desc,
        )

    if sort_by == "onu":
        return sorted(
            onus,
            key=lambda onu: (onu.onu, int(onu.snmp_index)),
            reverse=is_desc,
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
        onus,
        key=lambda onu: (onu.status, int(onu.snmp_index)),
        reverse=is_desc,
    )


def get_datacom_dashboard(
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
    if olt_id not in _datacom_onus:
        return 0, []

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


async def get_dashboards(db: AsyncSession):
    stmt = select(models.OLTModel).where(models.OLTModel.is_active == True)
    olts = (await db.execute(stmt)).scalars().all()

    for olt in olts:
        if bool(olt.vendor == utilities.Vendor.DATACOM):
            _datacom_onus[olt.id] = await _get_datacom_onus(olt)  # type: ignore
