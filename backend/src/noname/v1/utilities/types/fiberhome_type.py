from enum import StrEnum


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
