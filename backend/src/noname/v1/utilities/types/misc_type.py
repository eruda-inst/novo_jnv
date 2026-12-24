from enum import IntEnum, StrEnum


class Protocol(StrEnum):
    SSH = "ssh"
    TELNET = "telnet"


class Port(IntEnum):
    SSH = 22
    TELNET = 23
    SNMP = 161


class EnabledDisabled(StrEnum):
    ENABLED = "Enabled"
    DISABLED = "Disabled"


class UpDown(StrEnum):
    UP = "Up"
    DOWN = "Down"


class OnOff(StrEnum):
    ON = "ON"
    OFF = "OFF"
