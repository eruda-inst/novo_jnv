import re
from typing import Final

from cryptography.fernet import InvalidToken
from fastapi import HTTPException, status
from pydantic import PositiveInt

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
