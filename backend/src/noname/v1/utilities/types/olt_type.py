from enum import StrEnum
from typing import Literal


class Vendor(StrEnum):
    DATACOM = "datacom"
    FIBERHOME = "fiberhome"
    VSOL = "vsol"


type SortOLTsBy = Literal[
    "id",
    "ip_address",
    "protocol",
    "port",
    "username",
    "vendor",
    "model",
    "name",
    "mac_address",
    "pop_id",
    "is_active",
    "created_at",
    "updated_at",
]
