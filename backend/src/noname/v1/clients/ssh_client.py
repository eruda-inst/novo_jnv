import asyncio
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import TracebackType
from typing import Final, Self

import paramiko

from noname.v1 import utilities

_CSI_RE: Final[re.Pattern[str]] = re.compile(r"\x1b\[([0-?]*)([ -/]*)([@-~])")
_TOKEN_RE: Final[re.Pattern[str]] = re.compile(
    r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]|[\r\n\t\x08]|[^\x1b\r\n\t\x08]+"
)
_MORE_TAIL_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:--+\s*More\s*--+(?:\s*\([^)\n]*\))?|Press any key to continue(?:\s*\([^)\n]*\))?)\s*$",
    re.IGNORECASE,
)
_MORE_INLINE_RE: Final[re.Pattern[str]] = re.compile(
    r"[ \t]*(?:--+\s*More\s*--+(?:\s*\([^)\n]*\))?|Press any key to continue(?:\s*\([^)\n]*\))?)[ \t]*",
    re.IGNORECASE,
)
_ANY_PROMPT_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:^|\n)[ \t]*[\w.-]+(?:\([^)\r\n]+\))?[>#][ \t]*$"
)
_CONFIG_PROMPT_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:^|\n)[ \t]*[\w.-]+\(config[^)\r\n]*\)#[ \t]*$"
)
_ENABLE_PROMPT_OR_PASSWORD_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:^|\n)[ \t]*(?:[^\n]*[Pp]assword:[ \t]*|[\w.-]+#[ \t]*)$"
)
_ENABLE_RESULT_RE: Final[re.Pattern[str]] = re.compile(
    r"(?:^|\n)[ \t]*(?:[^\n]*[Pp]assword:[ \t]*|[\w.-]+#[ \t]*|[\w.-]+>[ \t]*)$"
)


def _clean_terminal_text(text: str) -> str:
    normalized = text.replace("\x00", "").replace("\r\n", "\n")
    lines: list[str] = []
    line_chars: list[str] = []
    col = 0

    for match in _TOKEN_RE.finditer(normalized):
        token = match.group(0)

        if token == "\n":
            lines.append("".join(line_chars).rstrip())
            line_chars.clear()
            col = 0
        elif token == "\r":
            col = 0
        elif token == "\x08":
            col = max(0, col - 1)
        elif token == "\t":
            col = ((col // 8) + 1) * 8
        elif token.startswith("\x1b["):
            csi_match = _CSI_RE.fullmatch(token)
            if csi_match is None:
                continue

            params, _, final = csi_match.groups()
            if final == "C":
                step = int(params) if params.isdigit() else 1
                col += max(1, step)
            elif final == "D":
                step = int(params) if params.isdigit() else 1
                col = max(0, col - max(1, step))
            elif final in ("G", "`"):
                target = int(params) if params.isdigit() else 1
                col = max(0, target - 1)
            elif final in ("H", "f"):
                parts = params.split(";")
                target = int(parts[1]) if len(parts) >= 2 and parts[1].isdigit() else 1
                col = max(0, target - 1)
            elif final == "K":
                mode = int(params) if params.isdigit() else 0
                if mode == 0:
                    del line_chars[col:]
                elif mode == 1:
                    for idx in range(min(col + 1, len(line_chars))):
                        line_chars[idx] = " "
                elif mode == 2:
                    line_chars.clear()
        elif token.startswith("\x1b"):
            continue
        else:
            if col > len(line_chars):
                line_chars.extend(" " * (col - len(line_chars)))

            end = col + len(token)
            if end <= len(line_chars):
                line_chars[col:end] = list(token)
            else:
                if col < len(line_chars):
                    del line_chars[col:]
                line_chars.extend(token)
            col = end

    lines.append("".join(line_chars).rstrip())
    return "\n".join(lines)


class InteractiveShell:
    def __init__(
        self,
        channel: paramiko.Channel,
        timeout: float = 30.0,
    ) -> None:
        self._channel = channel
        self._timeout = timeout
        self._channel.settimeout(timeout)

    async def initialize(
        self,
        enable_password: str | None = None,
        configure_terminal: bool = False,
    ) -> None:
        await asyncio.to_thread(
            self._initialize_sync,
            enable_password,
            configure_terminal,
        )

    async def send_command(self, command: str) -> str:
        return await asyncio.to_thread(self._send_command_sync, command)

    async def close(self) -> None:
        await asyncio.to_thread(self._channel.close)

    def _initialize_sync(
        self,
        enable_password: str | None,
        configure_terminal: bool,
    ) -> None:
        banner = self._read_until(_ANY_PROMPT_RE, stage="prompt inicial")
        current_prompt = self._extract_last_line(banner)

        if current_prompt.endswith(">"):
            self._channel.sendall(b"enable\r")
            enable_response = self._read_until(
                _ENABLE_PROMPT_OR_PASSWORD_RE,
                stage="resposta do comando 'enable'",
            )
            last_line = self._extract_last_line(enable_response)

            if last_line.lower().endswith("password:"):
                if not enable_password:
                    raise RuntimeError(
                        "A OLT solicitou senha para 'enable', mas nenhuma senha foi informada."
                    )

                self._channel.sendall(f"{enable_password}\r".encode())
                auth_result = self._read_until(
                    _ENABLE_RESULT_RE,
                    stage="autenticação do modo enable",
                )
                auth_last_line = self._extract_last_line(auth_result)

                if not auth_last_line.endswith("#"):
                    raise RuntimeError(
                        "Falha na autenticação do modo enable (senha incorreta ou acesso negado)."
                    )

        if configure_terminal:
            self._channel.sendall(b"configure terminal\r")
            self._read_until(
                _CONFIG_PROMPT_RE,
                stage="entrada em 'configure terminal'",
            )

    def _send_command_sync(self, command: str) -> str:
        clean_cmd = command.strip()
        self._channel.sendall(f"{clean_cmd}\r".encode())
        raw_output = self._read_until(
            _ANY_PROMPT_RE,
            stage=f"execução do comando '{clean_cmd}'",
        )
        return self._strip_echo_and_prompt(raw_output, clean_cmd)

    def _read_until(self, pattern: re.Pattern[str], stage: str) -> str:
        chunks: list[str] = []
        raw_tail = ""

        while True:
            try:
                data = self._channel.recv(4096)
            except TimeoutError as exc:
                cleaned_tail = _clean_terminal_text(raw_tail)[-300:]
                raise TimeoutError(
                    f"Timeout ({self._timeout}s) aguardando {stage}. "
                    f"Últimos dados recebidos: {cleaned_tail!r}"
                ) from exc

            if not data:
                current = _clean_terminal_text("".join(chunks))
                raise ConnectionError(
                    f"Conexão SSH encerrada pela OLT em {stage}. "
                    f"Saída parcial: {current[-300:]!r}"
                )

            text = data.decode(errors="replace")
            chunks.append(text)
            raw_tail = (raw_tail + text)[-1024:]
            cleaned_tail = _clean_terminal_text(raw_tail)

            if _MORE_TAIL_RE.search(cleaned_tail):
                raw_tail = ""
                self._channel.sendall(b" ")
                continue

            if pattern.search(cleaned_tail):
                full_output = _clean_terminal_text("".join(chunks))
                return _MORE_INLINE_RE.sub("", full_output)

    @staticmethod
    def _extract_last_line(text: str) -> str:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return lines[-1] if lines else ""

    @staticmethod
    def _strip_echo_and_prompt(output: str, command: str) -> str:
        lines = output.splitlines()

        if lines and lines[0].strip() == command:
            lines = lines[1:]

        if lines and _ANY_PROMPT_RE.match(lines[-1].strip()):
            lines = lines[:-1]

        return "\n".join(lines).strip()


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
        try:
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
        except TimeoutError as exc:
            raise TimeoutError(
                f"Timeout ({self.timeout}s) ao conectar via SSH em {self.hostname}:{self.port}."
            ) from exc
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

    @asynccontextmanager
    async def shell(
        self,
        enable_password: str | None = None,
        configure_terminal: bool = False,
    ) -> AsyncIterator[InteractiveShell]:
        channel = await asyncio.to_thread(
            self._client.invoke_shell,
            width=512,
            height=512,
        )
        interactive = InteractiveShell(channel=channel, timeout=self.timeout)
        try:
            await interactive.initialize(
                enable_password=enable_password,
                configure_terminal=configure_terminal,
            )
            yield interactive
        finally:
            await interactive.close()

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
