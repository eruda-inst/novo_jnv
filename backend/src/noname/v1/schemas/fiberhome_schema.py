import datetime as dt
from enum import StrEnum

from pydantic import BaseModel, Field, PositiveInt, field_serializer

from noname.v1 import utilities


class FiberHomeSlotOutSchema(BaseModel):
    id: PositiveInt = Field(description="Slot number.", examples=[1])
    exist: utilities.FiberHomeSlotExist | None = Field(
        default=None,
        description="Indicates whether a card is physically present in the slot.",
        examples=[utilities.FiberHomeSlotExist.YES],
    )
    config: utilities.FiberHomeSlotConfig | None = Field(
        default=None,
        description="Configured card type for the slot.",
        examples=[utilities.FiberHomeSlotConfig.GCOB],
    )
    detect: utilities.FiberHomeSlotDetect | None = Field(
        default=None,
        description="Detected card type in the slot.",
        examples=[utilities.FiberHomeSlotDetect.GCOB],
    )
    detail: utilities.FiberHomeSlotDetail | None = Field(
        default=None,
        description="Comparison detail between configured and detected card types.",
        examples=[utilities.FiberHomeSlotDetail.MATCH],
    )

    @field_serializer("exist", "config", "detect", "detail")
    def convert_to_null(self, value: str) -> str | None:
        if value != "---":
            return value
        return None


class FiberHomeONUOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the ONU.", examples=[1])
    slot: PositiveInt = Field(
        description="Slot number where the ONU is connected.", examples=[12]
    )
    pon: PositiveInt = Field(
        description="PON port number where the ONU is connected.", examples=[123]
    )
    onu_type: str = Field(
        description="Type or model of the ONU.", examples=["1234-05-A6"]
    )
    st: utilities.FiberHomeONUSTCode = Field(
        description="Status (ST) of the ONU.",
        examples=[utilities.FiberHomeONUSTLabel.AUTHORIZED],
    )
    lic: PositiveInt = Field(description="LIC of the ONU.", examples=[1234])
    ost: utilities.FiberHomeONUOSTCode = Field(
        description="OST of the ONU.", examples=[utilities.FiberHomeONUOSTCode.UP]
    )
    phy_id: str = Field(
        description="Physical ID of the ONU.", examples=["ABCdef123456"]
    )
    phy_pwd: str | None = Field(
        min_length=1,
        max_length=10,
        default=None,
        description="Physical password of the ONU.",
        examples=["abcdefg"],
    )
    logic_id: str | None = Field(
        min_length=1,
        max_length=24,
        default=None,
        description="Logical ID of the ONU.",
        examples=["abcdefgh"],
    )
    logic_pwd: str | None = Field(
        min_length=1,
        max_length=12,
        default=None,
        description="Logical password of the ONU.",
        examples=["abcdefghi"],
    )

    @field_serializer("st")
    def label_st(
        self, value: utilities.FiberHomeONUSTCode
    ) -> utilities.FiberHomeONUSTLabel:
        return {
            utilities.FiberHomeONUSTCode.AUTHORIZED: utilities.FiberHomeONUSTLabel.AUTHORIZED,
            utilities.FiberHomeONUSTCode.PREAUTHORIZED: utilities.FiberHomeONUSTLabel.PREAUTHORIZED,
            utilities.FiberHomeONUSTCode.SYSTEM_RESERVED: utilities.FiberHomeONUSTLabel.SYSTEM_RESERVED,
        }[value]

    @field_serializer("ost")
    def label_ost(
        self, value: utilities.FiberHomeONUOSTCode
    ) -> utilities.FiberHomeONUOSTLabel:
        return {
            utilities.FiberHomeONUOSTCode.UP: utilities.FiberHomeONUOSTLabel.UP,
            utilities.FiberHomeONUOSTCode.DOWN: utilities.FiberHomeONUOSTLabel.DOWN,
        }[value]


class FiberHomePONOutSchema(BaseModel):
    id: PositiveInt = Field(description="PON port identifier.", examples=[1])
    slot: PositiveInt = Field(
        description="Slot number where the PON is located.", examples=[12]
    )
    status: utilities.OnOff = Field(
        description="Operational status of the PON.", examples=[utilities.OnOff.ON]
    )


class FiberHomePONAlarmOutSchema(BaseModel):
    slot: PositiveInt = Field(
        description="Slot number where the ONU is connected.", examples=[12]
    )
    pon: PositiveInt = Field(
        description="PON port number where the ONU is connected.", examples=[123]
    )
    onu: PositiveInt = Field(description="ONU number.", examples=[1234])
    status: utilities.FiberHomePONAlarmStatus = Field(
        description="Alarm status reported for the ONU.",
        examples=[utilities.FiberHomePONAlarmStatus.ACTIVE],
    )


class FiberHomeONUAlarmOutSchema(BaseModel):
    id: PositiveInt = Field(description="Alarm identifier.", examples=[1])
    slot: PositiveInt = Field(
        description="Slot number where the ONU is connected.", examples=[12]
    )
    pon: PositiveInt = Field(
        description="PON port number where the ONU is connected.", examples=[123]
    )
    onu: PositiveInt = Field(description="ONU number.", examples=[1234])
    description: str = Field(description="Alarm description.", examples=["LOS"])
    code: PositiveInt = Field(description="Alarm code.", examples=[12345])
    begintime: dt.datetime = Field(
        description="Alarm start timestamp.",
        examples=["2026-12-18T10:00:00"],
    )
    endtime: dt.datetime | None = Field(
        default=None,
        description="Alarm end timestamp, if cleared.",
        examples=["2026-12-18T10:30:00"],
    )
