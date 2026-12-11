import datetime as dt
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt, field_serializer

from noname.v1 import config


class DatacomSlotOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the slot.", examples=[1])
    model: str = Field(
        description="Product model of the slot.", examples=["1GPON+1GX+1GT+1XS"]
    )
    role: str = Field(description="Operational role of the slot.", examples=["Active"])
    status: str = Field(
        description="Operational status of the slot.", examples=["Ready"]
    )
    firmware_version: str = Field(
        description="Firmware version running on the slot.",
        examples=["1.2.3-456-7-abcdef01234"],
    )


class DatacomPONOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the PON.", examples=[1])
    ds_fec: str = Field(
        description="Downstream FEC status of the PON port.", examples=["Enabled"]
    )
    us_fec: str = Field(
        description="Upstream FEC status of the PON port.", examples=["Enabled"]
    )
    admin: str = Field(
        description="Administrative status of the PON port.", examples=["Enabled"]
    )
    link: str = Field(
        description="Operational link status of the PON port.", examples=["Up"]
    )
    transceiver_type: str | None = Field(
        default=None,
        description="Transceiver type installed in the PON port.",
        examples=["taclink-datacom-custom"],
    )


class DatacomONUOutSchema(BaseModel):
    id: NonNegativeInt = Field(description="ID of the ONU.", examples=[1])
    serial: str = Field(
        min_length=12,
        max_length=12,
        description="Serial number of the ONU.",
        examples=["ABCDEF123456"],
    )
    ost: str = Field(description="OST of the ONU.", examples=["Up"])
    name: str | None = Field(
        default=None, description="Name of the ONU.", examples=["nameoftheonu"]
    )


class DatacomAlarmOutSchema(BaseModel):
    type: str | None = Field(
        default=None,
        description="Type of the alarmed resource.",
        examples=["onu"],
    )
    source_value: str | None = Field(
        default=None,
        description="Identifier of the alarm source interface or ONU.",
        examples=["gpon-1/1/1/1"],
    )
    name: str | None = Field(
        default=None,
        description="Alarm code or identifier.",
        examples=["GPON_LOSi"],
    )
    info: str | None = Field(
        default=None,
        description="Human-readable description of the alarm condition.",
        examples=["ONU Loss of signal."],
    )
    time: dt.datetime | None = Field(
        default=None,
        description="Timestamp when the alarm was raised.",
        examples=["2024-01-15T10:30:00Z"],
    )
    unstable: bool | None = Field(
        default=None,
        description="Indicates whether the alarm state is unstable.",
        examples=[False],
    )
    severity: str | None = Field(
        default=None,
        description="Severity level of the alarm.",
        examples=["CRITICAL"],
    )

    @field_serializer("time")
    def serialize_timestamps(self, value: dt.datetime | None) -> dt.datetime | None:
        if value is not None:
            return value.astimezone(tz=ZoneInfo(config.settings.timezone))
        return value
