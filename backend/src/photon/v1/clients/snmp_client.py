import asyncio
from collections.abc import Mapping, Sequence
from types import TracebackType
from typing import Any, Final, Self

from pyasn1.type import univ
from pydantic import PositiveInt
from pysnmp.hlapi.v1arch.asyncio import (
    CommunityData,
    ObjectIdentity,
    ObjectType,
    SnmpDispatcher,
    UdpTransportTarget,
    bulk_walk_cmd,
    get_cmd,
    walk_cmd,
)
from pysnmp.proto import rfc1902, rfc1905
from pysnmp.proto.errind import RequestTimedOut

from photon.v1 import utilities

_DEFAULT_TIMEOUT: Final[float] = 60.0
_DEFAULT_RETRIES: Final[int] = 1
_DEFAULT_MAX_REPETITIONS: Final[int] = 50

_MP_MODELS: Final[dict[utilities.SNMPVersion, int]] = {"1": 0, "2c": 1}


def _normalize_oid(oid: str) -> str:
    normalized = oid.strip().lstrip(".")
    if not normalized:
        raise ValueError("OID não pode ser vazio.")
    return normalized


def _convert_snmp_value(value: Any) -> utilities.SNMPValue:
    if value is None or isinstance(
        value,
        (rfc1905.NoSuchObject, rfc1905.NoSuchInstance, rfc1905.EndOfMibView, univ.Null),
    ):
        return None

    if isinstance(value, rfc1902.IpAddress):
        return str(value.prettyPrint())

    if isinstance(value, univ.Integer):
        return int(value)

    if isinstance(value, univ.OctetString):
        raw = bytes(value.asOctets())
        try:
            decoded = raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw

        if any(ord(ch) < 32 and ch not in ("\t", "\n", "\r") for ch in decoded):
            return raw

        return decoded

    if isinstance(value, univ.ObjectIdentifier):
        return str(value)

    return str(value.prettyPrint())


class SNMPClient:
    def __init__(
        self,
        hostname: str,
        community: str,
        port: PositiveInt = utilities.Port.SNMP,
        version: utilities.SNMPVersion = "2c",
        timeout: float = _DEFAULT_TIMEOUT,
        retries: int = _DEFAULT_RETRIES,
        max_repetitions: int = _DEFAULT_MAX_REPETITIONS,
    ) -> None:
        if version not in _MP_MODELS:
            raise ValueError(f"Versão SNMP não suportada: '{version}'.")
        if timeout <= 0:
            raise ValueError("timeout deve ser maior que zero.")
        if retries < 0:
            raise ValueError("retries não pode ser negativo.")
        if max_repetitions < 1:
            raise ValueError("max_repetitions deve ser maior ou igual a 1.")

        self.hostname = hostname
        self.community = community
        self.port = port
        self.version = version
        self.timeout = timeout
        self.retries = retries
        self.max_repetitions = max_repetitions

        self._auth_data = CommunityData(community, mpModel=_MP_MODELS[version])
        self._dispatcher: SnmpDispatcher | None = None
        self._transport_target: UdpTransportTarget | None = None

    async def __aenter__(self) -> Self:
        try:
            self._dispatcher = SnmpDispatcher()
            self._transport_target = await UdpTransportTarget.create(
                (self.hostname, self.port),
                timeout=self.timeout,
                retries=self.retries,
            )
        except Exception:
            await self.close()
            raise
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await self.close()

    async def close(self) -> None:
        dispatcher = self._dispatcher
        self._dispatcher = None
        self._transport_target = None

        if dispatcher is not None:
            dispatcher.transport_dispatcher.close_dispatcher()

    async def get(self, oid: str) -> utilities.SNMPValue:
        results = await self.get_many([oid])
        return results.get(oid)

    async def get_many(self, oids: Sequence[str]) -> dict[str, utilities.SNMPValue]:
        if not oids:
            return {}

        dispatcher, transport_target = self._get_session()
        normalized_map = {_normalize_oid(oid): oid for oid in oids}
        object_types = [
            ObjectType(ObjectIdentity(normalized_oid))
            for normalized_oid in normalized_map
        ]

        error_indication, error_status, error_index, var_binds = await get_cmd(
            dispatcher, self._auth_data, transport_target, *object_types
        )

        self._raise_for_snmp_error(
            error_indication=error_indication,
            error_status=error_status,
            error_index=error_index,
            var_binds=var_binds,
            context_oid=", ".join(oids),
        )

        results: dict[str, utilities.SNMPValue] = {}
        for oid_obj, val_obj in var_binds:
            full_oid = _normalize_oid(str(oid_obj))
            key = normalized_map.get(full_oid, full_oid)
            results[key] = _convert_snmp_value(val_obj)

        return results

    async def walk(
        self,
        oid: str,
        *,
        lexicographic_mode: bool = False,
        ignore_non_increasing_oid: bool = False,
    ) -> dict[str, utilities.SNMPValue]:
        dispatcher, transport_target = self._get_session()
        normalized_oid = _normalize_oid(oid)
        prefix = f"{normalized_oid}."
        results: dict[str, utilities.SNMPValue] = {}

        async for error_indication, error_status, error_index, var_binds in walk_cmd(
            dispatcher,
            self._auth_data,
            transport_target,
            ObjectType(ObjectIdentity(normalized_oid)),
            lexicographicMode=lexicographic_mode,
            ignoreNonIncreasingOid=ignore_non_increasing_oid,
        ):
            self._raise_for_snmp_error(
                error_indication=error_indication,
                error_status=error_status,
                error_index=error_index,
                var_binds=var_binds,
                context_oid=oid,
            )

            self._collect_walk_var_binds(
                var_binds=var_binds,
                base_oid=normalized_oid,
                prefix=prefix,
                results=results,
            )

        return results

    async def bulk_walk(
        self,
        oid: str,
        *,
        non_repeaters: int = 0,
        max_repetitions: int | None = None,
        lexicographic_mode: bool = False,
        ignore_non_increasing_oid: bool = False,
    ) -> dict[str, Any]:
        if self.version != "2c":
            raise ValueError("BULKWALK requer SNMPv2c.")
        if non_repeaters < 0:
            raise ValueError("non_repeaters não pode ser negativo.")

        effective_max_repetitions = (
            self.max_repetitions if max_repetitions is None else max_repetitions
        )
        if effective_max_repetitions < 1:
            raise ValueError("max_repetitions deve ser maior ou igual a 1.")

        dispatcher, transport_target = self._get_session()
        normalized_oid = _normalize_oid(oid)
        prefix = f"{normalized_oid}."
        results: dict[str, utilities.SNMPValue] = {}

        async for (
            error_indication,
            error_status,
            error_index,
            var_binds,
        ) in bulk_walk_cmd(
            dispatcher,
            self._auth_data,
            transport_target,
            non_repeaters,
            effective_max_repetitions,
            ObjectType(ObjectIdentity(normalized_oid)),
            lexicographicMode=lexicographic_mode,
            ignoreNonIncreasingOid=ignore_non_increasing_oid,
        ):
            self._raise_for_snmp_error(
                error_indication=error_indication,
                error_status=error_status,
                error_index=error_index,
                var_binds=var_binds,
                context_oid=oid,
            )

            self._collect_walk_var_binds(
                var_binds=var_binds,
                base_oid=normalized_oid,
                prefix=prefix,
                results=results,
            )

        return results

    async def bulk_walk_table(
        self,
        columns: Mapping[str, str],
        *,
        non_repeaters: int = 0,
        max_repetitions: int | None = None,
        lexicographic_mode: bool = False,
        ignore_non_increasing_oid: bool = False,
        concurrent: bool = False,
    ) -> dict[str, dict[str, utilities.SNMPValue]]:
        if not columns:
            return {}

        if concurrent:
            column_names = list(columns.keys())
            column_results = await asyncio.gather(
                *(
                    self.bulk_walk(
                        oid,
                        non_repeaters=non_repeaters,
                        max_repetitions=max_repetitions,
                        lexicographic_mode=lexicographic_mode,
                        ignore_non_increasing_oid=ignore_non_increasing_oid,
                    )
                    for oid in columns.values()
                )
            )
            pairs = list(zip(column_names, column_results, strict=True))
        else:
            pairs = []
            for name, oid in columns.items():
                column_data = await self.bulk_walk(
                    oid,
                    non_repeaters=non_repeaters,
                    max_repetitions=max_repetitions,
                    lexicographic_mode=lexicographic_mode,
                    ignore_non_increasing_oid=ignore_non_increasing_oid,
                )
                pairs.append((name, column_data))

        table: dict[str, dict[str, utilities.SNMPValue]] = {}
        for column_name, column_data in pairs:
            for index, value in column_data.items():
                table.setdefault(index, {})[column_name] = value

        return table

    def _get_session(self) -> tuple[SnmpDispatcher, UdpTransportTarget]:
        if self._dispatcher is None or self._transport_target is None:
            raise ConnectionResetError(
                "Sessão SNMP está fechada. Use 'async with SNMPClient(...)'."
            )
        return self._dispatcher, self._transport_target

    def _raise_for_snmp_error(
        self,
        *,
        error_indication: Any,
        error_status: Any,
        error_index: Any,
        var_binds: Sequence[Any],
        context_oid: str,
    ) -> None:
        if error_indication:
            if isinstance(error_indication, RequestTimedOut):
                raise TimeoutError(
                    f"Timeout ({self.timeout}s) na consulta SNMP em "
                    f"{self.hostname}:{self.port} (OID: {context_oid})."
                )
            raise ConnectionError(
                f"Erro de comunicação SNMP em {self.hostname}:{self.port} "
                f"(OID: {context_oid}): {error_indication}"
            )

        if error_status:
            idx = int(error_index) if error_index else 0
            error_oid = (
                var_binds[idx - 1][0] if 0 < idx <= len(var_binds) else context_oid
            )
            raise RuntimeError(
                f"Erro SNMP em {self.hostname}:{self.port}: "
                f"{error_status.prettyPrint()} no OID {error_oid}."
            )

    @staticmethod
    def _collect_walk_var_binds(
        *,
        var_binds: Sequence[Any],
        base_oid: str,
        prefix: str,
        results: dict[str, utilities.SNMPValue],
    ) -> None:
        for oid_obj, val_obj in var_binds:
            if isinstance(
                val_obj,
                (rfc1905.EndOfMibView, rfc1905.NoSuchObject, rfc1905.NoSuchInstance),
            ):
                continue

            full_oid = _normalize_oid(str(oid_obj))
            if full_oid.startswith(prefix):
                index = full_oid.removeprefix(prefix)
            elif full_oid == base_oid:
                index = ""
            else:
                continue

            results[index] = _convert_snmp_value(val_obj)
