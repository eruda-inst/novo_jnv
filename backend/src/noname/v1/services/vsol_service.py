import asyncio
import re
from collections.abc import Sequence
from typing import Final

from fastapi import HTTPException, status
from pydantic import NonNegativeInt, PositiveInt

from noname.v1 import clients, cruds, models, schemas, utilities

_VSOL_ONU_STATE_RE: Final[re.Pattern[str]] = re.compile(
    r"(\w+\d+/\d+:\d+)\s+(\w+)\s+(\w+)\s+(\w+)\s+(\S+)"
)

_VSOL_ONU_INFO_RE: Final[re.Pattern[str]] = re.compile(
    r"(\w+\d+/\d+:\d+)\s+(\S+)\s+(\w+)\s+(\w+)\s+(\S+)"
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


def _sort_vsol_onus(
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
        if _VSOL_ONU_STATE_RE.search(line) is not None
    ]
    info_lines = [
        line.strip()
        for line in info_output.splitlines()
        if _VSOL_ONU_INFO_RE.search(line) is not None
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

    onus = _sort_vsol_onus(onus=onus, sort_by=sort_by, sort_order=sort_order)
    total_count = len(onus)
    offset = (page - 1) * limit
    paginated_onus = onus[offset : offset + limit]

    return total_count, paginated_onus
