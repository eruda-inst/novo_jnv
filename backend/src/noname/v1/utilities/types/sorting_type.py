from typing import Literal

type SortUsersBy = Literal[
    "id", "full_name", "email", "is_active", "created_at", "updated_at"
]

type SortPermissionsBy = Literal[
    "id", "name", "code", "is_active", "created_at", "updated_at"
]

type SortRolesBy = Literal[
    "id", "code", "name", "is_active", "created_at", "updated_at"
]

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


type SortDatacomSlotsBy = Literal["id", "model", "role", "status", "firmware_version"]


type SortDatacomPONsBy = Literal[
    "id", "ds_fec", "us_fec", "admin", "link", "transceiver_type"
]

type SortDatacomONUsBy = Literal[
    "id", "serial", "oper_state", "software_download_state", "name"
]

type SortDatacomAlarmsBy = Literal["name", "time", "unstable", "severity"]


type SortFiberHomeSlotsBy = Literal["id", "exist", "config", "detect", "detail"]

type SortFiberHomePONsBy = Literal["id", "status"]

type SortFiberHomeONUsBy = Literal[
    "id", "onu_type", "st", "lic", "ost", "phy_id", "phy_pwd", "logic_id", "logic_pwd"
]

type SortFiberHomePONAlarmsBy = Literal["onu", "status"]

type SortFiberHomeONUAlarmsBy = Literal[
    "id", "slot", "pon", "onu", "description", "code", "begintime", "endtime"
]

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
