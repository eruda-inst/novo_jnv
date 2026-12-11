from collections.abc import Sequence

from fastapi import HTTPException, status

from noname.v1 import clients, models, schemas, utilities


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


async def _run_command(
    olt: models.OLTModel,
    command: str,
    directory: str | None = None,
) -> str:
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
    directory: str | None = None,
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
