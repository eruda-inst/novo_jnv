import datetime as dt

from pydantic import BaseModel, Field, PositiveInt

from noname.v1 import utilities


class VSOLPONOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the PON port.", examples=[1])
    description: str | None = Field(
        default=None,
        description="Description of the PON port.",
        examples=["GPON0/1:1"],
    )
    status: utilities.VSOLPONStatus = Field(
        description="Operational status of the PON port.",
        examples=[utilities.VSOLPONStatus.UP],
    )
    duplex: utilities.VSOLPONDuplex | None = Field(
        default=None,
        description="Duplex mode of the PON port.",
        examples=[utilities.VSOLPONDuplex.FULL],
    )
    speed: utilities.VSOLPONSpeed | None = Field(
        default=None,
        description="Speed of the PON port.",
        examples=[utilities.VSOLPONSpeed.M1000],
    )
    type: utilities.VSOLPONType = Field(
        description="Interface type of the PON port.",
        examples=[utilities.VSOLPONType.BASE1000_X],
    )


class VSOLONUOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the ONU.", examples=[1])
    admin_state: utilities.VSOLONUEnableDisable = Field(
        description="Administrative state of the ONU.",
        examples=[utilities.VSOLONUEnableDisable.ENABLE],
    )
    omcc_state: utilities.VSOLONUEnableDisable = Field(
        description="OMCC state of the ONU.",
        examples=[utilities.VSOLONUEnableDisable.ENABLE],
    )
    phase_state: utilities.VSOLONUPhaseState = Field(
        description="Phase state of the ONU.",
        examples=[utilities.VSOLONUPhaseState.WORKING],
    )
    channel: str = Field(
        description="Channel (serial number) of the ONU.",
        min_length=12,
        max_length=12,
        examples=["ABCDEFG12345"],
    )
    model: str = Field(description="Model of the ONU.", examples=["AB123"])
    profile: str = Field(description="Profile of the ONU.", examples=["default"])
    mode: utilities.VSOLONUMode = Field(
        description="Mode of the ONU.", examples=[utilities.VSOLONUMode.SN]
    )


class VSOLAlarmOutSchema(BaseModel):
    date: dt.date = Field(
        description="Date when the alarm occurred.", examples=["2026-12-31"]
    )
    time: dt.time = Field(
        description="Time when the alarm occurred.", examples=["12:34:56"]
    )
    severity: utilities.VSOLAlarmSeverity = Field(
        description="Severity level of the alarm.",
        examples=[utilities.VSOLAlarmSeverity.MAJOR],
    )
    event_type: utilities.VSOLAlarmEventType = Field(
        description="Event type of the alarm.",
        examples=[utilities.VSOLAlarmEventType.ONU_PORT_LOS],
    )
    pon: PositiveInt | None = Field(
        default=None,
        description="ID of the PON port associated with the alarm.",
        examples=[1],
    )
    onu: PositiveInt | None = Field(
        default=None,
        description="ID of the ONU associated with the alarm.",
        examples=[12],
    )
    serial: str | None = Field(
        default=None,
        min_length=12,
        max_length=12,
        description="Serial number of the ONU associated with the alarm.",
        examples=["ABCDefg12345"],
    )
    info: str | None = Field(
        default=None,
        description="Additional details about the alarm.",
        examples=["LAN1 LINK DOWN"],
    )
    is_resolved: bool | None = Field(
        default=None, description="Whether the alarm is resolved.", examples=[True]
    )
