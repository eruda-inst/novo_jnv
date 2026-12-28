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


type SortDatacomDashboardBy = Literal[
    "snmp_index", "chassis", "slot", "pon", "onu", "name", "status"
]
