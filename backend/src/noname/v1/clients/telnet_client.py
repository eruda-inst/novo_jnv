import asyncio
import re
from collections.abc import Sequence
from types import TracebackType
from typing import Final, Self

from noname.v1 import utilities

_IAC: Final[int] = 255
_DONT: Final[int] = 254
_DO: Final[int] = 253
_WONT: Final[int] = 252
_WILL: Final[int] = 251
_SB: Final[int] = 250
_SE: Final[int] = 240

_PROMPT_TARGETS: Final[tuple[str, ...]] = ("#", ">")
_ANSI_ESCAPE_RE: Final[re.Pattern[str]] = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
_MORE_PROMPT_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:--+\s*More(?:\s*\([^)]*\))?\s*--+|Press any key to continue(?:\s*\([^)]*\))?)\s*$",
    re.IGNORECASE,
)


def _normalize_directory(directory: str) -> str:
    cleaned = directory.strip()
    if cleaned.startswith("cd "):
        cleaned = cleaned[3:].strip()
    cleaned = cleaned.strip("/")
    return f"/{cleaned}" if cleaned else "/"


def _sanitize_text(text: str) -> str:
    return (
        _ANSI_ESCAPE_RE.sub("", text).replace("\x00", "").replace("\x07", "").rstrip()
    )


class TelnetClient:
    def __init__(
        self,
        hostname: str,
        username: str,
        password: str,
        port: int = utilities.Port.TELNET,
        timeout: float = 30.0,
    ) -> None:
        self.hostname = hostname
        self.port = port
        self.username = username
        self.password = password
        self.timeout = timeout

        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._iac_pending = bytearray()
        self._in_subnegotiation = False
        self._current_directory = "/"

    async def __aenter__(self) -> Self:
        try:
            await self._connect()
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
        writer = self._writer
        self._reader = None
        self._writer = None
        self._iac_pending.clear()
        self._in_subnegotiation = False
        self._current_directory = "/"

        if writer is not None:
            try:
                writer.close()
                await writer.wait_closed()
            except OSError:
                pass

    async def change_directory(self, directory: str) -> None:
        target = _normalize_directory(directory)
        if target == self._current_directory:
            return

        await self._write(f"cd {target}\r\n")
        await self._read_until(_PROMPT_TARGETS)
        self._current_directory = target

    async def send_command(
        self,
        command: str,
        directory: str | None = None,
    ) -> str:
        if directory is not None:
            await self.change_directory(directory)

        clean_command = command.strip()
        await self._write(f"{clean_command}\r\n")
        raw_output = await self._read_until(_PROMPT_TARGETS)
        return self._clean_output(raw_output=raw_output, command=clean_command)

    async def send_commands(
        self,
        commands: Sequence[str],
        directory: str | None = None,
    ) -> list[str]:
        if directory is not None:
            await self.change_directory(directory)

        return [await self.send_command(command) for command in commands]

    async def _connect(self) -> None:
        self._reader, self._writer = await asyncio.wait_for(
            asyncio.open_connection(host=self.hostname, port=self.port),
            timeout=self.timeout,
        )

        await self._read_until(("Login:", "login:"))
        await self._write(f"{self.username}\r\n")

        await self._read_until(("Password:", "password:"))
        await self._write(f"{self.password}\r\n")

        login_output = await self._read_until(
            ("User>", ">", "Admin#", "#", "Login:", "login:")
        )
        sanitized_login = _sanitize_text(login_output)
        if sanitized_login.endswith(("Login:", "login:")):
            raise PermissionError("Falha na autenticação Telnet na OLT FiberHome.")

        if not sanitized_login.endswith(("Admin#", "#")):
            await self._write("EN\r\n")
            en_output = await self._read_until(
                ("Password:", "password:", "Admin#", "#")
            )
            if _sanitize_text(en_output).endswith(("Password:", "password:")):
                await self._write(f"{self.password}\r\n")
                enable_output = await self._read_until(("Admin#", "#", "User>", ">"))
            else:
                enable_output = en_output

            if not _sanitize_text(enable_output).endswith(("Admin#", "#")):
                raise PermissionError("Falha ao entrar no modo privilegiado (EN).")

        await self._write("/\r\n")
        await self._read_until(_PROMPT_TARGETS)
        await self._write("cd service\r\n")
        await self._read_until(_PROMPT_TARGETS)
        await self._write("terminal length 0\r\n")
        await self._read_until(_PROMPT_TARGETS)
        self._current_directory = "/service"

    async def _write(self, data: str) -> None:
        if self._writer is None:
            raise ConnectionResetError("Sessão Telnet está fechada.")

        self._writer.write(data.encode("utf-8"))
        await self._writer.drain()

    async def _read_until(
        self,
        targets: Sequence[str],
        timeout: float | None = None,
    ) -> str:
        if self._reader is None or self._writer is None:
            raise ConnectionResetError("Sessão Telnet está fechada.")

        read_timeout = timeout if timeout is not None else self.timeout
        loop = asyncio.get_running_loop()
        deadline = loop.time() + read_timeout
        buffer = bytearray()

        while True:
            remaining = deadline - loop.time()
            if remaining <= 0:
                tail = repr(buffer.decode(encoding="utf-8", errors="replace")[-200:])
                raise TimeoutError(
                    f"Timeout ({read_timeout}s) aguardando {list(targets)} da OLT. "
                    f"Últimos dados recebidos: {tail}"
                )

            try:
                chunk = await asyncio.wait_for(
                    self._reader.read(4096),
                    timeout=remaining,
                )
            except TimeoutError as exc:
                tail = repr(buffer.decode(encoding="utf-8", errors="replace")[-200:])
                raise TimeoutError(
                    f"Timeout ({read_timeout}s) aguardando {list(targets)} da OLT. "
                    f"Últimos dados recebidos: {tail}"
                ) from exc

            if not chunk:
                raise ConnectionResetError("Sessão Telnet fechada pela OLT.")

            clean_chunk, iac_responses = self._process_iac(chunk)
            if iac_responses:
                self._writer.write(iac_responses)
                await self._writer.drain()

            buffer.extend(clean_chunk)
            text = buffer.decode(encoding="utf-8", errors="replace")
            sanitized = _sanitize_text(text)

            if any(sanitized.endswith(target) for target in targets):
                return text

            more_match = _MORE_PROMPT_RE.search(sanitized)
            if more_match is not None:
                cleaned_text = sanitized[: more_match.start()].rstrip() + "\n"
                buffer = bytearray(cleaned_text.encode("utf-8"))
                self._writer.write(b" ")
                await self._writer.drain()

    def _process_iac(self, data: bytes) -> tuple[bytes, bytes]:
        raw = bytes(self._iac_pending) + data
        self._iac_pending.clear()

        clean = bytearray()
        responses = bytearray()
        i = 0
        n = len(raw)

        while i < n:
            byte = raw[i]

            if self._in_subnegotiation:
                if byte == _IAC:
                    if i + 1 >= n:
                        self._iac_pending.extend(raw[i:])
                        break
                    if raw[i + 1] == _SE:
                        self._in_subnegotiation = False
                    i += 2
                    continue
                i += 1
                continue

            if byte == _IAC:
                if i + 1 >= n:
                    self._iac_pending.extend(raw[i:])
                    break

                cmd = raw[i + 1]
                if cmd == _IAC:
                    clean.append(_IAC)
                    i += 2
                    continue

                if cmd == _SB:
                    self._in_subnegotiation = True
                    i += 2
                    continue

                if cmd in (_DO, _DONT, _WILL, _WONT):
                    if i + 2 >= n:
                        self._iac_pending.extend(raw[i:])
                        break

                    opt = raw[i + 2]
                    if cmd == _DO:
                        responses.extend((_IAC, _WONT, opt))
                    elif cmd == _WILL:
                        responses.extend((_IAC, _DONT, opt))
                    i += 3
                    continue

                i += 2
                continue

            if byte == 0:
                i += 1
                continue

            clean.append(byte)
            i += 1

        return bytes(clean), bytes(responses)

    @staticmethod
    def _clean_output(raw_output: str, command: str) -> str:
        clean_text = _ANSI_ESCAPE_RE.sub("", raw_output).replace("\x00", "")
        lines = clean_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

        if lines and lines[0].strip() == command:
            lines = lines[1:]

        if lines and lines[-1].rstrip().endswith(_PROMPT_TARGETS):
            lines = lines[:-1]

        return "\n".join(lines).strip("\n")
