from enum import IntEnum, StrEnum


class Protocol(StrEnum):
    SSH = "ssh"
    TELNET = "telnet"


class Port(IntEnum):
    SSH = 22
    TELNET = 23


class Vendor(StrEnum):
    DATACOM = "datacom"
    FIBERHOME = "fiberhome"
    VSOL = "vsol"
