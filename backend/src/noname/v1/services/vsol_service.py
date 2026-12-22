import asyncio
import datetime as dt
import re
from collections.abc import Sequence
from typing import Final

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import clients, cruds, models, schemas, utilities

_ALARM_SEVERITY_ORDER: Final[dict[str, int]] = {
    "critical": 0,
    "major": 1,
    "warning": 2,
    "notice": 3,
}

_ONU_STATE_RE: Final[re.Pattern[str]] = re.compile(
    r"(\w+\d+/\d+:\d+)\s+(\w+)\s+(\w+)\s+(\w+)\s+(\S+)"
)

_ONU_INFO_RE: Final[re.Pattern[str]] = re.compile(
    r"(\w+\d+/\d+:\d+)\s+(\S+)\s+(\w+)\s+(\w+)\s+(\S+)"
)

_PON_RE: Final[re.Pattern[str]] = re.compile(
    r"(?m)^(?P<port>GPON0/[1-8])\s+(?P<desc>.*?)\s{2,}(?P<status>up|down)\s+(?P<duplex>\S*)\s+(?P<speed>\S*)\s+(?P<type>\S+)\s*$"
)

_ALARM_RE: Final[re.Pattern[str]] = re.compile(
    r"(?aim)^(\d{4}/\d{2}/\d{2})[ \t]+(\d{2}:\d{2}:\d{2})[ \t]+(\w+)[ \t]{2,}(\w+(?:[ \t]\w+)*)[ \t]{2,}(?:PON[ \t]+(\d+/\d+)[ \t]*)?(?:ONU[ \t]+(\d+)[ \t]*)?(?:sn[ \t]+(\w+)[ \t]*)?(.+?)?[ \t]*$"
)


def _validate_vsol_olt(olt: models.OLTModel) -> str:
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

    if str(olt.vendor) != utilities.Vendor.VSOL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Fabricante '{olt.vendor}' não suportado.",
        )

    return str(olt_label)


def _build_ssh_client(olt: models.OLTModel) -> tuple[clients.SSHClient, str]:
    _validate_vsol_olt(olt)

    fernet = schemas.get_fernet()
    plain_password = fernet.decrypt(str(olt.password).encode()).decode()
    plain_enable_password = fernet.decrypt(str(olt.enable_password).encode()).decode()

    client = clients.SSHClient(
        hostname=str(olt.ip_address),
        port=int(olt.port),  # type: ignore
        username=str(olt.username),
        password=plain_password,
    )

    return client, plain_enable_password


async def _run_command(olt: models.OLTModel, command: str) -> str:
    ssh_client, enable_password = _build_ssh_client(olt)

    try:
        async with (
            ssh_client as ssh,
            ssh.shell(
                enable_password=enable_password,
                configure_terminal=True,
            ) as shell,
        ):
            return await shell.send_command(command)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc


async def _run_commands(olt: models.OLTModel, commands: Sequence[str]) -> list[str]:
    ssh_client, enable_password = _build_ssh_client(olt)
    outputs: list[str] = []

    try:
        async with (
            ssh_client as ssh,
            ssh.shell(
                enable_password=enable_password,
                configure_terminal=True,
            ) as shell,
        ):
            for command in commands:
                outputs.append(await shell.send_command(command))
        return outputs
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc


def _sort_pons(
    pons: list[schemas.VSOLPONOutSchema],
    sort_by: utilities.SortVSOLPONsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.VSOLPONOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(pons, key=lambda pon: pon.id, reverse=is_desc)

    if sort_by == "description":
        with_description = sorted(
            (pon for pon in pons if pon.description is not None),
            key=lambda pon: ((pon.description or "").lower(), pon.id),
            reverse=is_desc,
        )
        without_description = sorted(
            (pon for pon in pons if pon.description is None),
            key=lambda pon: pon.id,
            reverse=is_desc,
        )
        return with_description + without_description

    if sort_by == "status":
        return sorted(
            pons, key=lambda pon: (pon.status.lower(), pon.id), reverse=is_desc
        )

    if sort_by == "duplex":
        with_duplex = sorted(
            (pon for pon in pons if pon.duplex is not None),
            key=lambda pon: ((pon.duplex or "").lower(), pon.id),
            reverse=is_desc,
        )
        without_duplex = sorted(
            (pon for pon in pons if pon.duplex is None),
            key=lambda pon: pon.id,
            reverse=is_desc,
        )
        return with_duplex + without_duplex

    if sort_by == "speed":
        with_speed = sorted(
            (pon for pon in pons if pon.speed is not None),
            key=lambda pon: ((pon.speed or "").lower(), pon.id),
            reverse=is_desc,
        )
        without_speed = sorted(
            (pon for pon in pons if pon.speed is None),
            key=lambda pon: pon.id,
            reverse=is_desc,
        )
        return with_speed + without_speed

    return sorted(pons, key=lambda pon: (pon.type.lower(), pon.id), reverse=is_desc)


def _sort_onus(
    onus: list[schemas.VSOLONUOutSchema],
    sort_by: utilities.SortVSOLONUsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.VSOLONUOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "id":
        return sorted(onus, key=lambda onu: onu.id, reverse=is_desc)

    if sort_by == "admin_state":
        return sorted(
            onus, key=lambda onu: (onu.admin_state.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "omcc_state":
        return sorted(
            onus, key=lambda onu: (onu.omcc_state.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "phase_state":
        return sorted(
            onus, key=lambda onu: (onu.phase_state.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "channel":
        return sorted(
            onus, key=lambda onu: (onu.channel.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "model":
        return sorted(
            onus, key=lambda onu: (onu.model.lower(), onu.id), reverse=is_desc
        )

    if sort_by == "profile":
        return sorted(
            onus, key=lambda onu: (onu.profile.lower(), onu.id), reverse=is_desc
        )

    return sorted(onus, key=lambda onu: (onu.mode.lower(), onu.id), reverse=is_desc)


def _sort_alarms(
    alarms: list[schemas.VSOLAlarmOutSchema],
    sort_by: utilities.SortVSOLAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
) -> list[schemas.VSOLAlarmOutSchema]:
    is_desc = sort_order == "desc"

    if sort_by == "date":
        return sorted(
            alarms,
            key=lambda alarm: (alarm.date, alarm.time),
            reverse=is_desc,
        )

    if sort_by == "time":
        return sorted(
            alarms,
            key=lambda alarm: (alarm.time, alarm.date),
            reverse=is_desc,
        )

    if sort_by == "severity":
        return sorted(
            alarms,
            key=lambda alarm: (
                _ALARM_SEVERITY_ORDER.get(
                    alarm.severity.lower(), len(_ALARM_SEVERITY_ORDER)
                ),
                alarm.date,
                alarm.time,
            ),
            reverse=is_desc,
        )

    if sort_by == "event_type":
        return sorted(
            alarms,
            key=lambda alarm: (alarm.event_type.lower(), alarm.date, alarm.time),
            reverse=is_desc,
        )

    if sort_by == "pon":
        with_pon = sorted(
            (alarm for alarm in alarms if alarm.pon is not None),
            key=lambda alarm: (alarm.pon, alarm.date, alarm.time),
            reverse=is_desc,
        )
        without_pon = sorted(
            (alarm for alarm in alarms if alarm.pon is None),
            key=lambda alarm: (alarm.date, alarm.time),
            reverse=is_desc,
        )
        return with_pon + without_pon

    if sort_by == "onu":
        with_onu = sorted(
            (alarm for alarm in alarms if alarm.onu is not None),
            key=lambda alarm: (alarm.onu, alarm.date, alarm.time),
            reverse=is_desc,
        )
        without_onu = sorted(
            (alarm for alarm in alarms if alarm.onu is None),
            key=lambda alarm: (alarm.date, alarm.time),
            reverse=is_desc,
        )
        return with_onu + without_onu

    if sort_by == "serial":
        with_serial = sorted(
            (alarm for alarm in alarms if alarm.serial is not None),
            key=lambda alarm: (
                (alarm.serial or "").lower(),
                alarm.date,
                alarm.time,
            ),
            reverse=is_desc,
        )
        without_serial = sorted(
            (alarm for alarm in alarms if alarm.serial is None),
            key=lambda alarm: (alarm.date, alarm.time),
            reverse=is_desc,
        )
        return with_serial + without_serial

    if sort_by == "info":
        with_info = sorted(
            (alarm for alarm in alarms if alarm.info is not None),
            key=lambda alarm: ((alarm.info or "").lower(), alarm.date, alarm.time),
            reverse=is_desc,
        )
        without_info = sorted(
            (alarm for alarm in alarms if alarm.info is None),
            key=lambda alarm: (alarm.date, alarm.time),
            reverse=is_desc,
        )
        return with_info + without_info

    with_resolved = sorted(
        (alarm for alarm in alarms if alarm.is_resolved is not None),
        key=lambda alarm: (bool(alarm.is_resolved), alarm.date, alarm.time),
        reverse=is_desc,
    )
    without_resolved = sorted(
        (alarm for alarm in alarms if alarm.is_resolved is None),
        key=lambda alarm: (alarm.date, alarm.time),
        reverse=is_desc,
    )
    return with_resolved + without_resolved


async def get_vsol_pons(
    db: utilities.DatabaseDependency,
    olt_id: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortVSOLPONsBy,
    sort_order: utilities.SortOrderQueryParameter,
    description: str | None = None,
    status: str | None = None,
    duplex: str | None = None,
    speed: str | None = None,
    type: str | None = None,
) -> tuple[NonNegativeInt, list[schemas.VSOLPONOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    output = await _run_command(olt=olt, command="show interface brief")
    pons: list[schemas.VSOLPONOutSchema] = []

    for line in output.splitlines():
        if (match := _PON_RE.search(line.strip())) is None:
            continue

        pons.append(
            schemas.VSOLPONOutSchema(
                id=int(match.group(1).split("/")[1]),
                description=match.group(2) if match.group(2) else None,
                status=match.group(3),
                duplex=match.group(4) if match.group(4) else None,
                speed=match.group(5) if match.group(5) else None,
                type=match.group(6),
            )
        )

    if description is not None and description.strip():
        description_filter = description.strip().lower()
        pons = [
            pon
            for pon in pons
            if pon.description is not None
            and description_filter in pon.description.lower()
        ]

    if status is not None and status.strip():
        status_filter = status.strip().lower()
        pons = [pon for pon in pons if status_filter in pon.status.lower()]

    if duplex is not None and duplex.strip():
        duplex_filter = duplex.strip().lower()
        pons = [
            pon
            for pon in pons
            if pon.duplex is not None and duplex_filter in pon.duplex.lower()
        ]

    if speed is not None and speed.strip():
        speed_filter = speed.strip().lower()
        pons = [
            pon
            for pon in pons
            if pon.speed is not None and speed_filter in pon.speed.lower()
        ]

    if type is not None and type.strip():
        type_filter = type.strip().lower()
        pons = [pon for pon in pons if type_filter in pon.type.lower()]

    pons = _sort_pons(pons=pons, sort_by=sort_by, sort_order=sort_order)
    total_count = len(pons)
    offset = (page - 1) * limit
    paginated_pons = pons[offset : offset + limit]

    return total_count, paginated_pons


async def get_vsol_onus(
    db: utilities.DatabaseDependency,
    olt_id: PositiveInt,
    pon: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortVSOLONUsBy,
    sort_order: utilities.SortOrderQueryParameter,
    admin_state: str | None = None,
    omcc_state: str | None = None,
    phase_state: str | None = None,
    channel: str | None = None,
    model: str | None = None,
    profile: str | None = None,
    mode: str | None = None,
) -> tuple[NonNegativeInt, list[schemas.VSOLONUOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)

    state_output, info_output = await asyncio.gather(
        _run_command(olt=olt, command=f"show onu state {pon}"),
        _run_command(olt=olt, command=f"show onu info {pon}"),
    )

    state_lines = [
        line.strip()
        for line in state_output.splitlines()
        if _ONU_STATE_RE.search(line) is not None
    ]
    info_lines = [
        line.strip()
        for line in info_output.splitlines()
        if _ONU_INFO_RE.search(line) is not None
    ]

    onus: list[schemas.VSOLONUOutSchema] = []

    for state_line, info_line in zip(state_lines, info_lines, strict=True):
        state_fields = state_line.split()
        info_fields = info_line.split()

        onus.append(
            schemas.VSOLONUOutSchema(
                id=int(state_fields[0].split(":")[1]),
                admin_state=state_fields[1],
                omcc_state=state_fields[2],
                phase_state=state_fields[3],
                channel=state_fields[4],
                model=info_fields[1],
                profile=info_fields[2],
                mode=info_fields[3],
            )
        )

    if admin_state is not None and admin_state.strip():
        admin_state_filter = admin_state.strip().lower()
        onus = [onu for onu in onus if admin_state_filter in onu.admin_state.lower()]

    if omcc_state is not None and omcc_state.strip():
        omcc_state_filter = omcc_state.strip().lower()
        onus = [onu for onu in onus if omcc_state_filter in onu.omcc_state.lower()]

    if phase_state is not None and phase_state.strip():
        phase_state_filter = phase_state.strip().lower()
        onus = [onu for onu in onus if phase_state_filter in onu.phase_state.lower()]

    if channel is not None and channel.strip():
        channel_filter = channel.strip().lower()
        onus = [onu for onu in onus if channel_filter in onu.channel.lower()]

    if model is not None and model.strip():
        model_filter = model.strip().lower()
        onus = [onu for onu in onus if model_filter in onu.model.lower()]

    if profile is not None and profile.strip():
        profile_filter = profile.strip().lower()
        onus = [onu for onu in onus if profile_filter in onu.profile.lower()]

    if mode is not None and mode.strip():
        mode_filter = mode.strip().lower()
        onus = [onu for onu in onus if mode_filter in onu.mode.lower()]

    onus = _sort_onus(onus=onus, sort_by=sort_by, sort_order=sort_order)
    total_count = len(onus)
    offset = (page - 1) * limit
    paginated_onus = onus[offset : offset + limit]

    return total_count, paginated_onus


async def get_vsol_alarms(
    db: AsyncSession,
    olt_id: PositiveInt,
    page: PositiveInt,
    limit: PositiveInt,
    sort_by: utilities.SortVSOLAlarmsBy,
    sort_order: utilities.SortOrderQueryParameter,
    start_date: dt.date | None = None,
    end_date: dt.date | None = None,
    start_time: dt.time | None = None,
    end_time: dt.time | None = None,
    severity: str | None = None,
    event_type: str | None = None,
    pon: PositiveInt | None = None,
    onu: PositiveInt | None = None,
    serial: str | None = None,
    info: str | None = None,
    is_resolved: bool | None = None,
) -> tuple[NonNegativeInt, list[schemas.VSOLAlarmOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    command = "show syslog" if severity == "all" else f"show syslog level {severity}"
    output = await _run_command(olt=olt, command=command)
    alarms: list[schemas.VSOLAlarmOutSchema] = []

    for line in output.splitlines():
        if (match := _ALARM_RE.search(line.strip())) is None:
            continue

        alarm_onu = int(match.group(6)) if match.group(6) is not None else None

        alarms.append(
            schemas.VSOLAlarmOutSchema(
                date=dt.date.fromisoformat(match.group(1).replace("/", "-")),
                time=dt.time.fromisoformat(match.group(2)),
                severity=match.group(3),
                event_type=match.group(4),
                pon=int(match.group(5).split("/")[1])
                if match.group(5) is not None
                else None,
                onu=alarm_onu,
                serial=match.group(7) if match.group(7) is not None else None,
                info=match.group(8) if match.group(8) is not None else None,
            )
        )

    for alarm in alarms:
        if alarm.onu is None:
            continue
        alarm.is_resolved = bool(
            list(
                filter(
                    lambda eligible_alarm: (
                        alarm.onu == eligible_alarm.onu
                        and eligible_alarm.event_type == "ONU Online"
                    ),
                    alarms,
                )
            )
        )

    if start_date is not None:
        alarms = [alarm for alarm in alarms if start_date < alarm.date]

    if end_date is not None:
        alarms = [alarm for alarm in alarms if end_date >= alarm.date]

    if start_time is not None:
        alarms = [alarm for alarm in alarms if start_time < alarm.time]

    if end_time is not None:
        alarms = [alarm for alarm in alarms if end_time >= alarm.time]

    if event_type is not None and event_type.strip():
        filter_event_type = event_type.strip().lower()
        alarms = [
            alarm for alarm in alarms if filter_event_type in alarm.event_type.lower()
        ]

    if pon is not None:
        alarms = [alarm for alarm in alarms if pon == alarm.pon]

    if onu is not None:
        alarms = [alarm for alarm in alarms if onu == alarm.onu]

    if serial is not None and serial.strip():
        filter_serial = serial.strip().lower()
        alarms = [
            alarm
            for alarm in alarms
            if alarm.serial is not None and filter_serial in alarm.serial.lower()
        ]

    if info is not None and info.strip():
        filter_info = info.strip().lower()
        alarms = [
            alarm
            for alarm in alarms
            if alarm.info is not None and filter_info in alarm.info.lower()
        ]

    if is_resolved is not None:
        alarms = [alarm for alarm in alarms if alarm.is_resolved == is_resolved]

    alarms = _sort_alarms(alarms=alarms, sort_by=sort_by, sort_order=sort_order)
    total_count = len(alarms)
    offset = (page - 1) * limit
    paginated_alarms = alarms[offset : offset + limit]

    return total_count, paginated_alarms
