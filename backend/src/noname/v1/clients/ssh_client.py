import asyncio
from types import TracebackType
from typing import Self

import paramiko

from noname.v1 import utilities


class SSHClient:
    def __init__(
        self,
        hostname: str,
        username: str,
        password: str,
        port: int = utilities.Port.SSH,
        timeout: float = 30.0,
    ) -> None:
        self.hostname = hostname
        self.port = port
        self.username = username
        self.password = password
        self.timeout = timeout

        self._client = paramiko.SSHClient()
        self._client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    async def __aenter__(self) -> Self:
        await asyncio.to_thread(
            self._client.connect,
            hostname=self.hostname,
            port=self.port,
            username=self.username,
            password=self.password,
            timeout=self.timeout,
            auth_timeout=self.timeout,
            banner_timeout=self.timeout,
            look_for_keys=False,
            allow_agent=False,
        )
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        await asyncio.to_thread(self._client.close)

    async def send_command(self, command: str) -> str:
        return await asyncio.to_thread(self._exec, command)

    def _exec(self, command: str) -> str:
        _, stdout, stderr = self._client.exec_command(
            command=command,
            timeout=self.timeout,
        )
        output = stdout.read().decode(errors="replace")
        error = stderr.read().decode(errors="replace")
        exit_status = stdout.channel.recv_exit_status()

        if exit_status != 0:
            raise RuntimeError(
                f"Comando falhou (exit={exit_status}): {error or command}"
            )

        return output
