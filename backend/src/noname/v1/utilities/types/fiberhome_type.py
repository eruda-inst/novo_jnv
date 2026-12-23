from enum import StrEnum


class FiberHomeSlotExist(StrEnum):
    YES = "YES"
    NULL = "---"


class FiberHomeSlotConfig(StrEnum):
    GCOB = "GCOB"
    GC8B = "GC8B"
    HSWA = "HSWA"
    HU1A = "HU1A"
    FAN = "FAN"
    PWR = "PWR"
    NULL = "---"


class FiberHomeSlotDetect(StrEnum):
    GCOB = "GCOB"
    GC8B = "GC8B"
    HSWA = "HSWA"
    HU1A = "HU1A"
    FAN = "FAN"
    PWR = "PWR"
    POWER = "POWER"
    NULL = "---"


class FiberHomeSlotDetail(StrEnum):
    MATCH = "MATCH"
    NO_MATCH = "NO_MATCH"
    MATCH_M = "MATCH/M"
    MATCH_S = "MATCH/S"
    NULL = "---"


class FiberHomeONUSTCode(StrEnum):
    AUTHORIZED = "A"
    PREAUTHORIZED = "P"
    SYSTEM_RESERVED = "R"


class FiberHomeONUSTLabel(StrEnum):
    AUTHORIZED = "Authorized"
    PREAUTHORIZED = "Preauthorized"
    SYSTEM_RESERVED = "System Reserved"


class FiberHomeONUOSTCode(StrEnum):
    UP = "up"
    DOWN = "dn"


class FiberHomeONUOSTLabel(StrEnum):
    UP = "Up"
    DOWN = "Down"


class FiberHomePONAlarmStatus(StrEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    LINK_LOSS = "link loss"
    POWER_DOWN = "power down"


class FiberHomeONUAlarmDescription(StrEnum):
    TX_POWER_LOW_ALARM = "TX_POWER_LOW_ALARM"
    TX_POWER_HIGH_ALARM = "TX_POWER_HIGH_ALARM"
    LINK_LOSS = "LINK_LOSS"
    RX_POWER_LOW_ALARM = "RX_POWER_LOW_ALARM"
    SUF = "SUF"
    DYING_GASP = "DYING_GASP"
