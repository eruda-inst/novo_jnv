import datetime as dt
import re
from typing import Final

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import clients, cruds, models, schemas, utilities

_ONU_RE: Final[re.Pattern[str]] = re.compile(
    r"\d+/\d+/\d+\s+\d+\s+\w{12}\s+(Up|Down)\s+\S+\s{0,}\S{0,}"
)
_SLOT_RE: Final[re.Pattern[str]] = re.compile(r"\d+/\d+\s+\S+\s+\w+\s+\w+\s+\S+")
_PON_RE: Final[re.Pattern[str]] = re.compile(
    r"\d+/\d+/\d+\s+\w+\s+\w+\s+\w+\s+\w+\s+\w+[-/]?\w+[-/]?\w{0,}[-/]?\w{0,}"
)
_GPON_RE: Final[re.Pattern[str]] = re.compile(r"gpon-\d+/\d+/\d+/(\d+)")
_INTERFACE_RE: Final[re.Pattern[str]] = re.compile(r"\d+/\d+/\d+")
_DATACOM_INFO_RE: Final[re.Pattern[str]] = re.compile(
    r"ONU Loss of signal|Signal loss of ONU|Receive dying gasp of ONU|Deactivate failure of ONU|Drift of (?:the )?window of ONU|Loss of GEM channel delineation|Loss of acknowledge with ONU|Loss of PLOAM for ONU|Loss of burst of ONU|Loss of frame of ONU|Loss of OMCC channel|Loss of PLOAM channel|Link mismatch of ONU|Auto provisioning fail|ONU auto provisioning fail|ONU down|The ONU has an internal problem/defect or ONU was disconnected from the PON link|ONU equipment failure|ONU password mismatch|ONU self-test failure|Physical equipment error of ONU|Remote defect indication of ONU|Signal degraded of ONU|Signal fail of ONU|Start-up failure of ONU|Transmission interference warning of ONU"
)
_DATACOM_TIME_RE: Final[re.Pattern[str]] = re.compile(
    r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC[\+-]\d"
)


def _normalize_utc(value: dt.datetime) -> dt.datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=dt.UTC)
    return value.astimezone(dt.UTC)


def _build_ssh_client(olt: models.OLTModel) -> clients.SSHClient:
    olt_label = olt.name or olt.ip_address

    if not bool(olt.is_active):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OLT '{olt_label}' está inativa.",
        )

    if str(olt.protocol) != utilities.Protocol.SSH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OLT '{olt_label}' não utiliza protocolo SSH.",
        )

    if str(olt.vendor) != utilities.Vendor.DATACOM:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fabricante '{olt.vendor}' não suportado.",
        )

    plainpassword = schemas.get_fernet().decrypt(str(olt.password).encode()).decode()

    return clients.SSHClient(
        hostname=str(olt.ip_address),
        port=int(olt.port),  # type: ignore
        username=str(olt.username),
        password=plainpassword,
    )


async def _run_command(olt: models.OLTModel, command: str) -> str:
    try:
        async with _build_ssh_client(olt) as ssh:
            return await ssh.send_command(command)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc


def _sort_datacom_slots(
    slots: list[schemas.DatacomSlotOutSchema],
    sort_by: utilities.SortDatacomSlotsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.DatacomSlotOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(slots, key=lambda slot: slot.id, reverse=is_desc)

    if sort_by == "model":
        return sorted(
            slots, key=lambda slot: (slot.model.lower(), slot.id), reverse=is_desc
        )

    if sort_by == "role":
        return sorted(
            slots, key=lambda slot: (slot.role.lower(), slot.id), reverse=is_desc
        )

    if sort_by == "status":
        return sorted(
            slots, key=lambda slot: (slot.status.lower(), slot.id), reverse=is_desc
        )

    return sorted(
        slots,
        key=lambda slot: (slot.firmware_version.lower(), slot.id),
        reverse=is_desc,
    )


def _sort_datacom_pons(
    pons: list[schemas.DatacomPONOutSchema],
    sort_by: utilities.SortDatacomPONsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.DatacomPONOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(pons, key=lambda pon: pon.id, reverse=is_desc)

    if sort_by == "ds_fec":
        return sorted(
            pons, key=lambda pon: (pon.ds_fec.lower(), pon.id), reverse=is_desc
        )

    if sort_by == "us_fec":
        return sorted(
            pons, key=lambda pon: (pon.us_fec.lower(), pon.id), reverse=is_desc
        )

    if sort_by == "admin":
        return sorted(
            pons, key=lambda pon: (pon.admin.lower(), pon.id), reverse=is_desc
        )

    if sort_by == "link":
        return sorted(pons, key=lambda pon: (pon.link.lower(), pon.id), reverse=is_desc)

    with_transceiver = sorted(
        (pon for pon in pons if pon.transceiver_type is not None),
        key=lambda pon: ((pon.transceiver_type or "").lower(), pon.id),
        reverse=is_desc,
    )
    without_transceiver = sorted(
        (pon for pon in pons if pon.transceiver_type is None),
        key=lambda pon: pon.id,
        reverse=is_desc,
    )

    return with_transceiver + without_transceiver


def _sort_datacom_onus(
    onus: list[schemas.DatacomONUOutSchema],
    sort_by: utilities.SortDatacomONUsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.DatacomONUOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(onus, key=lambda onu: onu.id, reverse=is_desc)

    if sort_by == "serial":
        return sorted(
            onus, key=lambda onu: (onu.serial.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "oper_state":
        return sorted(
            onus, key=lambda onu: (onu.oper_state.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "software_download_state":
        with_software_download_state = sorted(
            (onu for onu in onus if onu.software_download_state is not None),
            key=lambda onu: ((onu.software_download_state or "").lower(), onu.id),
            reverse=is_desc,
        )
        without_software_download_state = sorted(
            (onu for onu in onus if onu.software_download_state is None),
            key=lambda onu: onu.id,
            reverse=is_desc,
        )
        return with_software_download_state + without_software_download_state

    with_name = sorted(
        (onu for onu in onus if onu.name is not None),
        key=lambda onu: ((onu.name or "").lower(), onu.id),
        reverse=is_desc,
    )
    without_name = sorted(
        (onu for onu in onus if onu.name is None),
        key=lambda onu: onu.id,
        reverse=is_desc,
    )

    return with_name + without_name


def _sort_datacom_alarms(
    alarms: list[schemas.DatacomAlarmOutSchema],
    sort_by: utilities.SortDatacomAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.DatacomAlarmOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "time":
        return sorted(
            alarms,
            key=lambda alarm: (alarm.time, alarm.id),
            reverse=is_desc,
        )

    if sort_by == "unstable":
        return sorted(
            alarms,
            key=lambda alarm: (alarm.unstable, alarm.id),
            reverse=is_desc,
        )

    if sort_by == "name":
        with_name = sorted(
            (alarm for alarm in alarms if alarm.name is not None),
            key=lambda alarm: ((alarm.name or "").lower(), alarm.id),
            reverse=is_desc,
        )
        without_name = sorted(
            (alarm for alarm in alarms if alarm.name is None),
            key=lambda alarm: alarm.id,
            reverse=is_desc,
        )
        return with_name + without_name

    return sorted(
        alarms,
        key=lambda alarm: (alarm.severity.lower(), alarm.id),
        reverse=is_desc,
    )


async def get_datacom_slots(
    db: AsyncSession,
    olt_id: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortDatacomSlotsBy,
    sort_order: utilities.SortOrderQueryParameter,
    model: str | None = None,
    role: str | None = None,
    status: str | None = None,
    firmware_version: str | None = None,
) -> tuple[NonNegativeInt, list[schemas.DatacomSlotOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    command = "show platform | nomore"
    output = await _run_command(olt=olt, command=command)

    slots: list[schemas.DatacomSlotOutSchema] = []

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line or _SLOT_RE.match(line) is None:
            continue

        parts = line.split()

        slots.append(
            schemas.DatacomSlotOutSchema(
                id=int(parts[0].split("/")[1]),
                model=parts[1],
                role=parts[2],
                status=parts[3],
                firmware_version=parts[4],
            )
        )

    if model is not None and model.strip():
        model_filter = model.strip().lower()
        slots = [slot for slot in slots if model_filter in slot.model.lower()]

    if role is not None and role.strip():
        role_filter = role.strip().lower()
        slots = [slot for slot in slots if role_filter in slot.role.lower()]

    if status is not None and status.strip():
        status_filter = status.strip().lower()
        slots = [slot for slot in slots if status_filter in slot.status.lower()]

    if firmware_version is not None and firmware_version.strip():
        firmware_version_filter = firmware_version.strip().lower()
        slots = [
            slot
            for slot in slots
            if firmware_version_filter in slot.firmware_version.lower()
        ]

    slots = _sort_datacom_slots(slots=slots, sort_by=sort_by, sort_order=sort_order)

    item_count = len(slots)
    offset = (page - 1) * limit
    paginated_slots = slots[offset : offset + limit]

    return item_count, paginated_slots


async def get_datacom_pons(
    db: AsyncSession,
    olt_id: PositiveInt,
    slot: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortDatacomPONsBy,
    sort_order: utilities.SortOrderQueryParameter,
    ds_fec: str | None = None,
    us_fec: str | None = None,
    admin: str | None = None,
    link: str | None = None,
    transceiver_type: str | None = None,
) -> tuple[NonNegativeInt, list[schemas.DatacomPONOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    command = f"show interface gpon 1/{slot} brief | nomore"
    output = await _run_command(olt=olt, command=command)

    pons: list[schemas.DatacomPONOutSchema] = []

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        match = _PON_RE.search(line)
        if match is None:
            continue

        result = match.group()
        parts = result.split()

        pons.append(
            schemas.DatacomPONOutSchema(
                slot=int(parts[0].split("/")[1]),
                id=int(parts[0].split("/")[2]),
                ds_fec=parts[1],
                us_fec=parts[2],
                admin=parts[3],
                link=parts[4],
                transceiver_type=None if parts[5].upper() == "N/A" else parts[5],
            )
        )

    if ds_fec is not None and ds_fec.strip():
        ds_fec_filter = ds_fec.strip().lower()
        pons = [pon for pon in pons if ds_fec_filter in pon.ds_fec.lower()]

    if us_fec is not None and us_fec.strip():
        us_fec_filter = us_fec.strip().lower()
        pons = [pon for pon in pons if us_fec_filter in pon.us_fec.lower()]

    if admin is not None and admin.strip():
        admin_filter = admin.strip().lower()
        pons = [pon for pon in pons if admin_filter in pon.admin.lower()]

    if link is not None and link.strip():
        link_filter = link.strip().lower()
        pons = [pon for pon in pons if link_filter in pon.link.lower()]

    if transceiver_type is not None and transceiver_type.strip():
        transceiver_type_filter = transceiver_type.strip().lower()
        pons = [
            pon
            for pon in pons
            if pon.transceiver_type is not None
            and transceiver_type_filter in pon.transceiver_type.lower()
        ]

    pons = _sort_datacom_pons(pons=pons, sort_by=sort_by, sort_order=sort_order)

    item_count = len(pons)
    offset = (page - 1) * limit
    paginated_pons = pons[offset : offset + limit]

    return item_count, paginated_pons


async def get_datacom_onus(
    db: AsyncSession,
    olt_id: PositiveInt,
    slot: PositiveInt,
    pon: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortDatacomONUsBy,
    sort_order: utilities.SortOrderQueryParameter,
    serial: str | None = None,
    oper_state: str | None = None,
    software_download_state: str | None = None,
    name: str | None = None,
) -> tuple[NonNegativeInt, list[schemas.DatacomONUOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    command = f"show interface gpon 1/{slot}/{pon} onu | nomore"
    output = await _run_command(olt=olt, command=command)

    onus: list[schemas.DatacomONUOutSchema] = []

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        match = _ONU_RE.search(line)
        if match is None:
            continue

        result = match.group()
        parts = result.split()

        onus.append(
            schemas.DatacomONUOutSchema(
                slot=int(parts[0].split("/")[1]),
                pon=int(parts[0].split("/")[2]),
                id=int(parts[1]),
                serial=parts[2],
                oper_state=parts[3],
                software_download_state=(
                    None if parts[4].lower() == "none" else parts[4]
                ),
                name=parts[5] if len(parts) >= 6 else None,
            )
        )

    if serial is not None and serial.strip():
        serial_filter = serial.strip().lower()
        onus = [onu for onu in onus if serial_filter in onu.serial.lower()]

    if oper_state is not None and oper_state.strip():
        oper_state_filter = oper_state.strip().lower()
        onus = [onu for onu in onus if oper_state_filter in onu.oper_state.lower()]

    if software_download_state is not None and software_download_state.strip():
        software_download_state_filter = software_download_state.strip().lower()
        onus = [
            onu
            for onu in onus
            if onu.software_download_state is not None
            and software_download_state_filter in onu.software_download_state.lower()
        ]

    if name is not None and name.strip():
        name_filter = name.strip().lower()
        onus = [
            onu
            for onu in onus
            if onu.name is not None and name_filter in onu.name.lower()
        ]

    onus = _sort_datacom_onus(onus=onus, sort_by=sort_by, sort_order=sort_order)

    item_count = len(onus)
    offset = (page - 1) * limit
    paginated_onus = onus[offset : offset + limit]

    return item_count, paginated_onus


async def get_datacom_alarms(
    db: AsyncSession,
    olt_id: PositiveInt,
    slot: PositiveInt,
    pon: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortDatacomAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
    onu: NonNegativeInt | None = None,
    name: str | None = None,
    severity: str | None = None,
    unstable: bool | None = None,
    start_time: dt.datetime | None = None,
    end_time: dt.datetime | None = None,
) -> tuple[NonNegativeInt, list[schemas.DatacomAlarmOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)

    if onu is not None:
        command = f'show alarm | include "gpon-1/{slot}/{pon}/{onu} " | nomore | tab'
    else:
        command = f"show alarm | include 1/{slot}/{pon}/ | nomore | tab"

    output = await _run_command(olt=olt, command=command)

    raw_alarms = output.splitlines()
    alarms: list[schemas.DatacomAlarmOutSchema] = []

    for raw_alarm in raw_alarms:
        alarm = raw_alarm.strip()
        if not alarm:
            continue

        match_gpon = _GPON_RE.search(string=alarm)
        if match_gpon is None:
            continue

        parts = alarm.split()

        type_ = None
        name_ = None
        info = None
        time = None
        unstable_ = None
        severity = None

        if len(parts) >= 1:
            type_ = parts[0]

        if len(parts) >= 2:
            severity = parts[-1]

        if len(parts) >= 3:
            name_ = parts[2]
            unstable_ = parts[-2].lower() == "true"

        match_info = _DATACOM_INFO_RE.search(string=alarm)
        if match_info is not None:
            info = match_info.group()

        match_time = _DATACOM_TIME_RE.search(string=alarm)
        if match_time is not None:
            time = match_time.group()

        time_normalized = time[:-6] + "+00:00" if time is not None else None
        time_utc = (
            dt.datetime.fromisoformat(time_normalized)
            if time_normalized is not None
            else None
        )

        if (
            type_ is None
            or info is None
            or time_utc is None
            or unstable_ is None
            or severity is None
        ):
            continue

        alarms.append(
            schemas.DatacomAlarmOutSchema(
                id=int(match_gpon.group(1)),
                type=type_,
                name=name_,
                info=info,
                time=time_utc,
                unstable=unstable_,
                severity=severity,
            )
        )

    if name is not None and name.strip():
        name_filter = name.strip().lower()
        alarms = [
            alarm
            for alarm in alarms
            if alarm.name is not None and name_filter in alarm.name.lower()
        ]

    if severity is not None and severity.strip():
        severity_filter = severity.strip().lower()
        alarms = [
            alarm for alarm in alarms if severity_filter in alarm.severity.lower()
        ]

    if unstable is not None:
        alarms = [alarm for alarm in alarms if alarm.unstable is unstable]

    if start_time is not None:
        start_time_utc = _normalize_utc(start_time)
        alarms = [alarm for alarm in alarms if alarm.time >= start_time_utc]

    if end_time is not None:
        end_time_utc = _normalize_utc(end_time)
        alarms = [alarm for alarm in alarms if alarm.time <= end_time_utc]

    alarms = _sort_datacom_alarms(alarms=alarms, sort_by=sort_by, sort_order=sort_order)

    item_count = len(alarms)
    offset = (page - 1) * limit
    paginated_alarms = alarms[offset : offset + limit]

    return item_count, paginated_alarms
