from enum import StrEnum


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
