from enum import IntEnum, StrEnum
from typing import Literal


class DatacomDashboardStatusCode(IntEnum):
    UP = 1
    DOWN = 2
    TESTING = 3
    UNKNOWN = 4
    DORMANT = 5
    NOT_PRESENT = 6
    LOWER_LAYER_DOWN = 7


class DatacomDashboardStatusLabel(StrEnum):
    UP = "Up"
    DOWN = "Down"
    TESTING = "Testing"
    UNKNOWN = "Unknown"
    DORMANT = "Dormant"
    NOT_PRESENT = "Not Present"
    LOWER_LAYER_DOWN = "Lower Layer Down"


class FiberHomeDashboardStatusCode(IntEnum):
    LOS = 0
    ONLINE = 1
    POWER_FAILURE = 2
    OFFLINE = 3
    PON_FIBER_BREAK = 4
    SECONDARY_PON_FIBER_BREAK = 6


class FiberHomeDashboardStatusLabel(StrEnum):
    LOS = "LOS"
    ONLINE = "Online"
    POWER_FAILURE = "Power Failure"
    OFFLINE = "Offline"
    PON_FIBER_BREAK = "PON Fiber Break"
    SECONDARY_PON_FIBER_BREAK = "Secondary PON Fiber Break"


type SortDatacomDashboardBy = Literal[
    "snmp_index", "chassis", "slot", "pon", "onu", "name", "status"
]


type SortFiberHomeDashboardBy = Literal["snmp_index", "slot", "pon", "onu", "status"]
