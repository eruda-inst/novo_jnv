import datetime as dt
import re
from typing import Final

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt
from sqlalchemy.ext.asyncio import AsyncSession

from noname.v1 import clients, cruds, models, schemas, utilities

_ONU_RE: Final[re.Pattern[str]] = re.compile(
    r"\d+/\d+/\d+\s+\d+\s+\w{12}\s+(Up|Down)\s+\w+\s{0,}\S{0,}"
)
_GPON_RE: Final[re.Pattern[str]] = re.compile(r"gpon-\d+/\d+/\d+/(\d+)")
_DATACOM_INFO_RE: Final[re.Pattern[str]] = re.compile(
    r"ONU Loss of signal|Signal loss of ONU|Receive dying gasp of ONU|Deactivate failure of ONU|Drift of (?:the )?window of ONU|Loss of GEM channel delineation|Loss of acknowledge with ONU|Loss of PLOAM for ONU|Loss of burst of ONU|Loss of frame of ONU|Loss of OMCC channel|Loss of PLOAM channel|Link mismatch of ONU|Auto provisioning fail|ONU auto provisioning fail|ONU down|The ONU has an internal problem/defect or ONU was disconnected from the PON link|ONU equipment failure|ONU password mismatch|ONU self-test failure|Physical equipment error of ONU|Remote defect indication of ONU|Signal degraded of ONU|Signal fail of ONU|Start-up failure of ONU|Transmission interference warning of ONU"
)
_DATACOM_TIME_RE: Final[re.Pattern[str]] = re.compile(
    r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} UTC[\+-]\d"
)
_INTERFACE_RE = re.compile(r"\d+/\d+/\d+")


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


async def get_datacom_alarms(
    db: AsyncSession,
    page: PositiveInt,
    limit: PositiveInt,
    olt_id: PositiveInt,
    pon: PositiveInt,
    onu: NonNegativeInt | None = None,
) -> tuple[NonNegativeInt, list[schemas.DatacomAlarmOutSchema]]:
    olt = await cruds.get_olt_by(db=db, id=olt_id)

    if onu is not None:
        command = f'show alarm | include "gpon-1/1/{pon}/{onu} " | nomore | tab'
    else:
        command = f"show alarm | include 1/1/{pon}/ | nomore | tab"

    output = await _run_command(olt=olt, command=command)

    raw_alarms = output.splitlines()
    alarms: list[schemas.DatacomAlarmOutSchema] = []

    for raw_alarm in raw_alarms:
        alarm = raw_alarm.strip()
        if not alarm:
            continue

        parts = alarm.split()

        type_ = None
        source_value = None
        name = None
        info = None
        time = None
        unstable = None
        severity = None

        if len(parts) >= 1:
            type_ = parts[0]

        if len(parts) >= 2:
            source_value = parts[1]
            severity = parts[-1]

        if len(parts) >= 3:
            name = parts[2]
            unstable = parts[-2].lower() == "true"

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

        alarms.append(
            schemas.DatacomAlarmOutSchema(
                type=type_,
                source_value=source_value,
                name=name,
                info=info,
                time=time_utc,
                unstable=unstable,
                severity=severity,
            )
        )

    item_count = len(alarms)
    offset = (page - 1) * limit
    paginated_alarms = alarms[offset : offset + limit]

    return item_count, paginated_alarms


async def get_datacom_pon_count(
    db: AsyncSession, olt_id: PositiveInt
) -> schemas.OLTPONCountSchema:
    olt = await cruds.get_olt_by(db=db, id=olt_id)
    command = "show interface gpon brief | nomore | tab"
    output = await _run_command(olt=olt, command=command)
    raw_lines = output.splitlines()

    pon_count = 0

    for raw_line in raw_lines:
        line = raw_line.strip()
        if line:
            match = _INTERFACE_RE.search(line)
            if match is not None:
                pon_count += 1

    return schemas.OLTPONCountSchema(pon_count=pon_count)
