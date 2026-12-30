import datetime as dt
import re
from collections.abc import Sequence
from typing import Final

from cryptography.fernet import InvalidToken
from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy.ext.asyncio import AsyncSession

from photon.v1 import clients, cruds, models, schemas, utilities

_SLOT_RE: Final[re.Pattern[str]] = re.compile(
    r"(?ai)(\d+)[ \t]+(YES|---)[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+)"
)
_PON_RE: Final[re.Pattern[str]] = re.compile(r"(\d+)\s+(\w+)")
_ONU_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:\d+)\s+(?:\d+)\s+(\d+)\s+(\S+)\s+(\w+)\s+(\d+)\s+(\w+)\s+(\S+)\s{0,}(\S+)?\s{0,}(\w+)?\s{0,}(\S+)?"
)
_PON_ALARM_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:SLOT)\s+(\d+)\s+(?:PON)\s+(\d+)\s+(?:ONU)\s+(\d+)\s+(?:status\s+:)\s+(\w+\s{0,}\w{0,})"
)
_ONU_ALARM_RE: Final[re.Pattern[str]] = re.compile(
    r"(\d+)\s+(\w+)\s+(\d+)\s+(?:\d+/\d+/\d+/\d+)\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})(?:\s{0,}(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}))?"
)


def _build_telnet_client(olt: models.OLTModel) -> clients.TelnetClient:
    olt_label = olt.name or olt.ip_address

    if not bool(olt.is_active):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OLT '{olt_label}' está inativa.",
        )

    if str(olt.protocol) != utilities.Protocol.TELNET:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OLT '{olt_label}' não utiliza protocolo Telnet.",
        )

    if str(olt.vendor) != utilities.Vendor.FIBERHOME:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fabricante '{olt.vendor}' não suportado.",
        )

    plainpassword = schemas.get_fernet().decrypt(str(olt.password).encode()).decode()

    return clients.TelnetClient(
        hostname=str(olt.ip_address),
        port=int(olt.port),  # type: ignore
        username=str(olt.username),
        password=plainpassword,
    )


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


async def _run_command(olt: models.OLTModel, command: str, directory: str = "/") -> str:
    client = _build_telnet_client(olt)

    try:
        async with client as telnet:
            return await telnet.send_command(command=command, directory=directory)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc


async def _run_commands(
    olt: models.OLTModel,
    commands: Sequence[str],
    directory: str = "/",
) -> list[str]:
    client = _build_telnet_client(olt)

    try:
        async with client as telnet:
            return await telnet.send_commands(commands=commands, directory=directory)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc


def _sort_slots(
    slots: list[schemas.FiberHomeSlotOutSchema],
    sort_by: utilities.SortFiberHomeSlotsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.FiberHomeSlotOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(slots, key=lambda slot: slot.id, reverse=is_desc)

    def _sort_by_field(attr: str) -> list[schemas.FiberHomeSlotOutSchema]:
        def _is_null(value: str | None) -> bool:
            return value is None or value == "---"

        with_value = sorted(
            (slot for slot in slots if not _is_null(getattr(slot, attr))),
            key=lambda slot: (str(getattr(slot, attr)).lower(), slot.id),
            reverse=is_desc,
        )
        without_value = sorted(
            (slot for slot in slots if _is_null(getattr(slot, attr))),
            key=lambda slot: slot.id,
            reverse=is_desc,
        )
        return with_value + without_value

    if sort_by == "exist":
        return _sort_by_field("exist")

    if sort_by == "config":
        return _sort_by_field("config")

    if sort_by == "detect":
        return _sort_by_field("detect")

    return _sort_by_field("detail")


def _sort_pons(
    pons: list[schemas.FiberHomePONOutSchema],
    sort_by: utilities.SortFiberHomePONsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.FiberHomePONOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(pons, key=lambda pon: pon.id, reverse=is_desc)

    return sorted(pons, key=lambda pon: (pon.status, pon.id), reverse=is_desc)


def _sort_onus(
    onus: list[schemas.FiberHomeONUOutSchema],
    sort_by: utilities.SortFiberHomeONUsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.FiberHomeONUOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(onus, key=lambda onu: onu.id, reverse=is_desc)

    if sort_by == "onu_type":
        return sorted(
            onus, key=lambda onu: (onu.onu_type.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "st":
        return sorted(onus, key=lambda onu: (onu.st, onu.id), reverse=is_desc)

    if sort_by == "lic":
        return sorted(onus, key=lambda onu: (onu.lic, onu.id), reverse=is_desc)

    if sort_by == "ost":
        return sorted(onus, key=lambda onu: (onu.ost, onu.id), reverse=is_desc)

    if sort_by == "phy_id":
        with_phy_id = sorted(
            (onu for onu in onus if onu.phy_id is not None),
            key=lambda onu: ((onu.phy_id or "").lower(), onu.id),
            reverse=is_desc,
        )
        without_phy_id = sorted(
            (onu for onu in onus if onu.phy_id is None),
            key=lambda onu: onu.id,
            reverse=is_desc,
        )
        return with_phy_id + without_phy_id

    if sort_by == "logic_id":
        with_logic_id = sorted(
            (onu for onu in onus if onu.logic_id is not None),
            key=lambda onu: ((onu.logic_id or "").lower(), onu.id),
            reverse=is_desc,
        )
        without_logic_id = sorted(
            (onu for onu in onus if onu.logic_id is None),
            key=lambda onu: onu.id,
            reverse=is_desc,
        )
        return with_logic_id + without_logic_id

    with_logic_pwd = sorted(
        (onu for onu in onus if onu.logic_pwd is not None),
        key=lambda onu: ((onu.logic_pwd or "").lower(), onu.id),
        reverse=is_desc,
    )
    without_logic_pwd = sorted(
        (onu for onu in onus if onu.logic_pwd is None),
        key=lambda onu: onu.id,
        reverse=is_desc,
    )

    return with_logic_pwd + without_logic_pwd


def _sort_pon_alarms(
    alarms: list[schemas.FiberHomePONAlarmOutSchema],
    sort_by: utilities.SortFiberHomePONAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.FiberHomePONAlarmOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "onu":
        return sorted(alarms, key=lambda pon: pon.onu, reverse=is_desc)

    return sorted(alarms, key=lambda pon: (pon.status, pon.onu), reverse=is_desc)


def _sort_onu_alarms(
    alarms: list[schemas.FiberHomeONUAlarmOutSchema],
    sort_by: utilities.SortFiberHomeONUAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.FiberHomeONUAlarmOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(alarms, key=lambda alarm: alarm.id, reverse=is_desc)

    if sort_by == "slot":
        return sorted(alarms, key=lambda alarm: (alarm.slot, alarm.id), reverse=is_desc)

    if sort_by == "pon":
        return sorted(alarms, key=lambda alarm: (alarm.pon, alarm.id), reverse=is_desc)

    if sort_by == "onu":
        return sorted(alarms, key=lambda alarm: (alarm.onu, alarm.id), reverse=is_desc)

    if sort_by == "description":
        return sorted(
            alarms,
            key=lambda alarm: (alarm.description, alarm.id),
            reverse=is_desc,
        )

    if sort_by == "code":
        return sorted(alarms, key=lambda alarm: (alarm.code, alarm.id), reverse=is_desc)

    if sort_by == "begintime":
        return sorted(
            alarms, key=lambda alarm: (alarm.begintime, alarm.id), reverse=is_desc
        )

    with_endtime = sorted(
        (alarm for alarm in alarms if alarm.endtime is not None),
        key=lambda alarm: (alarm.endtime, alarm.id),
        reverse=is_desc,
    )
    without_endtime = sorted(
        (alarm for alarm in alarms if alarm.endtime is None),
        key=lambda alarm: alarm.id,
        reverse=is_desc,
    )
    return with_endtime + without_endtime


async def get_fiberhome_slots(
    db: AsyncSession,
    olt_id: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortFiberHomeSlotsBy,
    sort_order: utilities.SortOrderQueryParameter,
    exist: utilities.FiberHomeSlotExist | None = None,
    config: utilities.FiberHomeSlotConfig | None = None,
    detect: utilities.FiberHomeSlotDetect | None = None,
    detail: utilities.FiberHomeSlotDetail | None = None,
) -> tuple[NonNegativeInt, list[schemas.FiberHomeSlotOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    output = await _run_command(olt=olt, command="showcard")
    slots: list[schemas.FiberHomeSlotOutSchema] = []

    for line in output.splitlines():
        if (match := _SLOT_RE.search(line.strip())) is None:
            continue

        slots.append(
            schemas.FiberHomeSlotOutSchema(
                id=int(match.group(1)),
                exist=utilities.FiberHomeSlotExist(match.group(2)),
                config=utilities.FiberHomeSlotConfig(match.group(3)),
                detect=utilities.FiberHomeSlotDetect(match.group(4)),
                detail=utilities.FiberHomeSlotDetail(match.group(5)),
            )
        )

    if exist is not None:
        slots = [slot for slot in slots if exist == slot.exist]

    if config is not None:
        slots = [slot for slot in slots if config == slot.config]

    if detect is not None:
        slots = [slot for slot in slots if detect == slot.detect]

    if detail is not None:
        slots = [slot for slot in slots if detail == slot.detail]

    slots = _sort_slots(slots=slots, sort_by=sort_by, sort_order=sort_order)
    item_count = len(slots)
    offset = (page - 1) * limit
    paginated_slots = slots[offset : offset + limit]

    return item_count, paginated_slots


async def get_fiberhome_pons(
    db: AsyncSession,
    olt_id: PositiveInt,
    slot: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortFiberHomePONsBy,
    sort_order: utilities.SortOrderQueryParameter,
    status: utilities.OnOff | None = None,
) -> tuple[NonNegativeInt, list[schemas.FiberHomePONOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    output = await _run_command(
        olt=olt, command=f"show pon_onoff slot {slot}", directory="card"
    )
    pons: list[schemas.FiberHomePONOutSchema] = []

    for line in output.splitlines():
        if (match := _PON_RE.search(line.strip())) is None:
            continue

        pons.append(
            schemas.FiberHomePONOutSchema(
                id=int(match.group(1)),
                slot=slot,
                status=utilities.OnOff(match.group(2)),
            )
        )

    if status is not None:
        pons = [pon for pon in pons if status == pon.status]

    pons = _sort_pons(pons=pons, sort_by=sort_by, sort_order=sort_order)
    item_count = len(pons)
    offset = (page - 1) * limit
    paginated_pons = pons[offset : offset + limit]

    return item_count, paginated_pons


async def get_fiberhome_onus(
    db: AsyncSession,
    olt_id: PositiveInt,
    slot: PositiveInt,
    pon: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortFiberHomeONUsBy,
    sort_order: utilities.SortOrderQueryParameter,
    onu_type: str | None = None,
    st: utilities.FiberHomeONUSTLabel | None = None,
    lic: PositiveInt | None = None,
    ost: utilities.FiberHomeONUOSTLabel | None = None,
    phy_id: str | None = None,
    phy_pwd: str | None = None,
    logic_id: str | None = None,
    logic_pwd: str | None = None,
) -> tuple[NonNegativeInt, list[schemas.FiberHomeONUOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    output = await _run_command(
        olt=olt, command=f"show authorization slot {slot} pon {pon}", directory="onu"
    )
    onus: list[schemas.FiberHomeONUOutSchema] = []

    for line in output.splitlines():
        if (match := _ONU_RE.search(line.strip())) is None:
            continue

        onus.append(
            schemas.FiberHomeONUOutSchema(
                slot=slot,
                pon=pon,
                id=int(match.group(1)),
                onu_type=match.group(2),
                st=utilities.FiberHomeONUSTCode(match.group(3)),
                lic=int(match.group(4)),
                ost=utilities.FiberHomeONUOSTCode(match.group(5)),
                phy_id=match.group(6),
                phy_pwd=match.group(7) if match.group(7) else None,
                logic_id=match.group(8) if match.group(8) else None,
                logic_pwd=match.group(9) if match.group(9) else None,
            )
        )

    if onu_type is not None and onu_type.strip():
        onu_type_filter = onu_type.strip().lower()
        onus = [onu for onu in onus if onu_type_filter in onu.onu_type.lower()]

    if st is not None:
        st_map = {
            utilities.FiberHomeONUSTLabel.AUTHORIZED: utilities.FiberHomeONUSTCode.AUTHORIZED,
            utilities.FiberHomeONUSTLabel.PREAUTHORIZED: utilities.FiberHomeONUSTCode.PREAUTHORIZED,
            utilities.FiberHomeONUSTLabel.SYSTEM_RESERVED: utilities.FiberHomeONUSTCode.SYSTEM_RESERVED,
        }
        st_filter = st_map[st]
        onus = [onu for onu in onus if st_filter == onu.st]

    if lic is not None:
        onus = [onu for onu in onus if lic == onu.lic]

    if ost is not None:
        ost_map = {
            utilities.FiberHomeONUOSTLabel.UP: utilities.FiberHomeONUOSTCode.UP,
            utilities.FiberHomeONUOSTLabel.DOWN: utilities.FiberHomeONUOSTCode.DOWN,
        }
        ost_filter = ost_map[ost]
        onus = [onu for onu in onus if ost_filter == onu.ost]

    if phy_id is not None and phy_id.strip():
        onu_phy_id_filter = phy_id.strip().lower()
        onus = [onu for onu in onus if onu_phy_id_filter in onu.phy_id.lower()]

    if phy_pwd is not None and phy_pwd.strip():
        phy_pwd_filter = phy_pwd.strip().lower()
        onus = [
            onu
            for onu in onus
            if onu.phy_pwd is not None and phy_pwd_filter in onu.phy_pwd.lower()
        ]

    if logic_id is not None and logic_id.strip():
        logic_id_filter = logic_id.strip().lower()
        onus = [
            onu
            for onu in onus
            if onu.logic_id is not None and logic_id_filter in onu.logic_id.lower()
        ]

    if logic_pwd is not None and logic_pwd.strip():
        logic_pwd_filter = logic_pwd.strip().lower()
        onus = [
            onu
            for onu in onus
            if onu.logic_pwd is not None and logic_pwd_filter in onu.logic_pwd.lower()
        ]

    onus = _sort_onus(onus=onus, sort_by=sort_by, sort_order=sort_order)

    item_count = len(onus)
    offset = (page - 1) * limit
    paginated_onus = onus[offset : offset + limit]

    return item_count, paginated_onus


async def get_fiberhome_pon_alarms(
    db: AsyncSession,
    olt_id: PositiveInt,
    slot: PositiveInt,
    pon: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortFiberHomePONAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
    status: utilities.FiberHomePONAlarmStatus | None = None,
) -> tuple[NonNegativeInt, list[schemas.FiberHomePONAlarmOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    output = await _run_command(
        olt=olt, command=f"show onu_state slot {slot} pon {pon}", directory="onu"
    )
    alarms: list[schemas.FiberHomePONAlarmOutSchema] = []

    for line in output.splitlines():
        if (match := _PON_ALARM_RE.search(line.strip())) is None:
            continue

        alarms.append(
            schemas.FiberHomePONAlarmOutSchema(
                slot=slot,
                pon=pon,
                onu=int(match.group(3)),
                status=utilities.FiberHomePONAlarmStatus(match.group(4)),
            )
        )

    if status is not None:
        alarms = [pon for pon in alarms if status == pon.status]

    alarms = _sort_pon_alarms(alarms=alarms, sort_by=sort_by, sort_order=sort_order)
    item_count = len(alarms)
    offset = (page - 1) * limit
    paginated_alarms = alarms[offset : offset + limit]

    return item_count, paginated_alarms


async def get_fiberhome_onu_alarms(
    db: AsyncSession,
    olt_id: PositiveInt,
    slot: PositiveInt,
    pon: PositiveInt,
    onu: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortFiberHomeONUAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
    description: utilities.FiberHomeONUAlarmDescription | None = None,
    code: str | None = None,
    begintime: dt.datetime | None = None,
    endtime: dt.datetime | None = None,
) -> tuple[NonNegativeInt, list[schemas.FiberHomeONUAlarmOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    output = await _run_command(
        olt=olt,
        command=f"show alarm current obj 1/{slot}/{pon}/{onu}",
        directory="maintenance/alarm",
    )
    alarms: list[schemas.FiberHomeONUAlarmOutSchema] = []

    for line in output.splitlines():
        if (match := _ONU_ALARM_RE.search(line.strip())) is None:
            continue

        alarms.append(
            schemas.FiberHomeONUAlarmOutSchema(
                id=int(match.group(1)),
                slot=slot,
                pon=pon,
                onu=onu,
                description=utilities.FiberHomeONUAlarmDescription(match.group(2)),
                code=match.group(3),
                begintime=dt.datetime.fromisoformat(match.group(4)),
                endtime=dt.datetime.fromisoformat(match.group(5))
                if match.group(5)
                else None,
            )
        )

    if description is not None:
        alarms = [alarm for alarm in alarms if description == alarm.description]

    if code is not None and code.strip():
        code_filter = code.strip()
        alarms = [alarm for alarm in alarms if code_filter == alarm.code]

    if begintime is not None:
        alarms = [alarm for alarm in alarms if alarm.begintime >= begintime]

    if endtime is not None:
        alarms = [
            alarm
            for alarm in alarms
            if alarm.endtime is not None and alarm.endtime <= endtime
        ]

    alarms = _sort_onu_alarms(alarms=alarms, sort_by=sort_by, sort_order=sort_order)
    item_count = len(alarms)
    offset = (page - 1) * limit
    paginated_alarms = alarms[offset : offset + limit]

    return item_count, paginated_alarms
