import datetime as dt
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, NonNegativeInt, field_serializer

from noname.v1 import config


class DatacomPONOutSchema(BaseModel):
    interface: str = Field(
        description="Interface identifier of the PON port.",
        examples=["1/1/1"],
    )
    ds_fec: str = Field(
        description="Downstream FEC status of the PON port.",
        examples=["Enabled"],
    )
    us_fec: str = Field(
        description="Upstream FEC status of the PON port.",
        examples=["Enabled"],
    )
    admin: str = Field(
        description="Administrative status of the PON port.",
        examples=["Enabled"],
    )
    link: str = Field(
        description="Operational link status of the PON port.",
        examples=["Up"],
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
