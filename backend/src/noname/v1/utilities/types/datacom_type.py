from enum import StrEnum
from typing import Literal


class DatacomSlotStatus(StrEnum):
    READY = "Ready"
    BLOCKED = "Blocked"


class DatacomSlotRole(StrEnum):
    ACTIVE = "Active"
    STANDBY = "Standby"
    LINE_CARD = "Line Card"
    STANDALONE = "Standalone"
    MASTER_PRIMARY = "Master / Primary"
    MEMBER_SLAVE = "Member / Slave"
    NONE = "None"


class DatacomONUSoftwareDownloadState(StrEnum):
    IN_PROGRESS = "Download in progress"
    COMPLETE = "Complete"
    NONE = "None"


class DatacomAlarmName(StrEnum):
    GPON_DGI = "GPON_DGi"
    GPON_LOSI = "GPON_LOSi"
    GPON_DFI = "GPON_DFi"
    GPON_DOWI = "GPON_DOWi"
    GPON_LCDGI = "GPON_LCDGi"
    GPON_LOAI = "GPON_LOAi"
    GPON_LOAMI = "GPON_LOAMi"
    GPON_LOBI = "GPON_LOBi"
    GPON_LOFI = "GPON_LOFi"
    GPON_LOOCI = "GPON_LOOCi"
    GPON_LOPCI = "GPON_LOPCi"
    GPON_MISI = "GPON_MISi"
    GPON_ONU_AUTO_PROV_FAIL = "GPON_ONU_AUTO_PROV_FAIL"
    GPON_ONU_DOWN = "GPON_ONU_DOWN"
    GPON_ONU_EQUIP_FAILURE = "GPON_ONU_EQUIP_FAILURE"
    GPON_ONU_PASSWORD_MISMATCH = "GPON_ONU_PASSWORD_MISMATCH"
    GPON_ONU_SELF_TEST_FAILURE = "GPON_ONU_SELF_TEST_FAILURE"
    GPON_PEEI = "GPON_PEEi"
    GPON_RDII = "GPON_RDIi"
    GPON_SDI = "GPON_SDi"
    GPON_SFI = "GPON_SFi"
    GPON_SUFI = "GPON_SUFi"


class DatacomAlarmUnstable(StrEnum):
    TRUE = "true"
    FALSE = "false"


class DatacomAlarmSeverity(StrEnum):
    CRITICAL = "CRITICAL"
    MAJOR = "MAJOR"
    MINOR = "MINOR"


type SortDatacomSlotsBy = Literal["id", "model", "role", "status", "firmware_version"]

type SortDatacomPONsBy = Literal[
    "id", "ds_fec", "us_fec", "admin", "link", "transceiver_type"
]

type SortDatacomONUsBy = Literal[
    "id", "serial", "oper_state", "software_download_state", "name"
]

type SortDatacomAlarmsBy = Literal["name", "time", "unstable", "severity"]
