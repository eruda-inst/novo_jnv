import datetime as dt
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, PositiveInt, field_serializer

from noname.v1 import config


class OLTPONCountSchema(BaseModel):
    pon_count: PositiveInt = Field(description="OLT PON count.")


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
