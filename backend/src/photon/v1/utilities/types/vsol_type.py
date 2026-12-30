from enum import StrEnum
from typing import Literal


class VSOLPONStatus(StrEnum):
    UP = "up"
    DOWN = "down"


class VSOLPONType(StrEnum):
    GPON = "GPON"
    EPON = "EPON"
    XGSPON = "XGSPON"
    XGPON = "XGPON"
    GPON_ONUID = "GPON-ONUID"
    BASE100_FX = "100Base-FX"
    BASE1000_X = "1000Base-X"
    BASE1000_SX_LX = "1000Base-SX/LX"
    G10E_SFP_PLUS = "10GE SFP+"
    G10BASE_SR_LR = "10GBase-SR/LR"
    BASE10_T = "10Base-T"
    BASE100_TX = "100Base-TX"
    BASE1000_T = "1000Base-T"
    G10BASE_T = "10GBase-T"


class VSOLPONDuplex(StrEnum):
    FULL = "Full"
    HALF = "Half"
    AUTO = "auto"


class VSOLPONSpeed(StrEnum):
    M10 = "10M"
    M100 = "100M"
    M1000 = "1000M"
    G1 = "1G"
    M2500 = "2500M"
    M10000 = "10000M"
    G10 = "10G"
    AUTO = "auto"


class VSOLONUEnableDisable(StrEnum):
    ENABLE = "enable"
    DISABLE = "disable"


class VSOLONUPhaseState(StrEnum):
    WORKING = "working"
    OFFLINE = "offline"
    DYINGGASP = "dyinggasp"
    CONFIG_FAIL = "configFail"


class VSOLONUMode(StrEnum):
    SN = "sn"
    LOID = "loid"
    PASSWORD = "password"
    PWD = "pwd"
    SN_PWD = "sn-pwd"
    LOID_PWD = "loid-pwd"


class VSOLAlarmSeverity(StrEnum):
    CRITICAL = "critical"
    MAJOR = "major"
    WARNING = "warning"
    NOTICE = "notice"


class VSOLAlarmEventType(StrEnum):
    ONU_PORT_LOS = "ONU Port Los"
    ONU_ONLINE = "ONU Online"
    ONU_OFFLINE = "ONU Offline"
    USER_LOGIN = "User Login"
    USER_LOGOUT = "User Logout"
    ONU_DYING_GASP = "ONU Dying Gasp"


type SortVSOLPONsBy = Literal["id", "description", "status", "duplex", "speed", "type"]

type SortVSOLONUsBy = Literal[
    "id",
    "admin_state",
    "omcc_state",
    "phase_state",
    "channel",
    "model",
    "profile",
    "mode",
]

type SortVSOLAlarmsBy = Literal[
    "date",
    "time",
    "severity",
    "event_type",
    "pon",
    "onu",
    "serial",
    "info",
    "is_resolved",
]
