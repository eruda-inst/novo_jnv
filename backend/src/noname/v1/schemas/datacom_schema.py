import datetime as dt
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt, field_serializer

from noname.v1 import config, utilities


class DatacomSlotOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the slot.", examples=[1])
    model: str = Field(
        description="Product model of the slot.", examples=["1GPON+1GX+1GT+1XS"]
    )
    role: utilities.DatacomSlotRole = Field(
        description="Operational role of the slot.",
        examples=[utilities.DatacomSlotRole.ACTIVE],
    )
    status: utilities.DatacomSlotStatus = Field(
        description="Operational status of the slot.",
        examples=[utilities.DatacomSlotStatus.READY],
    )
    firmware_version: str = Field(
        description="Firmware version running on the slot.",
        examples=["1.2.3-456-7-abcdef01234"],
    )


class DatacomPONOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the PON.", examples=[1])
    slot: PositiveInt = Field(
        description="Slot number where the PON is connected.", examples=[12]
    )
    ds_fec: utilities.EnabledDisabled = Field(
        description="Downstream FEC status of the PON port.",
        examples=[utilities.EnabledDisabled.ENABLED],
    )
    us_fec: utilities.EnabledDisabled = Field(
        description="Upstream FEC status of the PON port.",
        examples=[utilities.EnabledDisabled.ENABLED],
    )
    admin: utilities.EnabledDisabled = Field(
        description="Administrative status of the PON port.",
        examples=[utilities.EnabledDisabled.ENABLED],
    )
    link: utilities.UpDown = Field(
        description="Operational link status of the PON port.",
        examples=[utilities.UpDown.UP],
    )
    transceiver_type: str | None = Field(
        default=None,
        description="Transceiver type installed in the PON port.",
        examples=["taclink-datacom-custom"],
    )


class DatacomONUOutSchema(BaseModel):
    id: NonNegativeInt = Field(description="ID of the ONU.", examples=[1])
    slot: PositiveInt = Field(
        description="Slot number where the ONU is connected.", examples=[12]
    )
    pon: PositiveInt = Field(
        description="PON port number where the ONU is connected.", examples=[123]
    )
    serial: str = Field(
        min_length=12,
        max_length=12,
        description="Serial number of the ONU.",
        examples=["ABCDEF123456"],
    )
    oper_state: utilities.UpDown = Field(
        description="Operational state of the ONU.", examples=[utilities.UpDown.UP]
    )
    software_download_state: str = Field(
        description="Software download state of the ONU.",
        examples=["Download in progress (45%)"],
    )
    name: str | None = Field(
        default=None, description="Name of the ONU.", examples=["nameoftheonu"]
    )


class DatacomAlarmOutSchema(BaseModel):
    id: NonNegativeInt = Field(description="ID of the alarmed ONU.", examples=[1])
    slot: PositiveInt = Field(
        description="Slot number where the ONU is connected.", examples=[12]
    )
    pon: PositiveInt = Field(
        description="PON port number where the ONU is connected.", examples=[123]
    )
    name: utilities.DatacomAlarmName = Field(
        description="Alarm code or identifier.",
        examples=[utilities.DatacomAlarmName.GPON_LOSI],
    )
    info: str = Field(
        description="Human-readable description of the alarm condition.",
        examples=["ONU Loss of signal."],
    )
    time: dt.datetime = Field(
        description="Timestamp when the alarm was raised.",
        examples=["2024-01-15T10:30:00Z"],
    )
    unstable: utilities.DatacomAlarmUnstable = Field(
        description="Indicates whether the alarm state is unstable.",
        examples=[utilities.DatacomAlarmUnstable.TRUE],
    )
    severity: utilities.DatacomAlarmSeverity = Field(
        description="Severity level of the alarm.",
        examples=[utilities.DatacomAlarmSeverity.CRITICAL],
    )

    @field_serializer("time")
    def serialize_timestamps(self, value: dt.datetime) -> dt.datetime:
        return value.astimezone(tz=ZoneInfo(config.settings.timezone))
