import datetime as dt

from pydantic import BaseModel, Field, PositiveInt


class FiberHomeSlotOutSchema(BaseModel):
    id: PositiveInt = Field(description="Slot number.", examples=[1])
    exist: str = Field(
        description="Indicates whether a card is physically present in the slot.",
        examples=["YES"],
    )
    config: str = Field(
        description="Configured card type for the slot.", examples=["GCOB"]
    )
    detect: str = Field(
        description="Detected card type in the slot.", examples=["GCOB"]
    )
    detail: str = Field(
        description="Comparison detail between configured and detected card types.",
        examples=["MATCH"],
    )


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
    st: str = Field(description="Status (ST) of the ONU.", examples=["A"])
    lic: PositiveInt = Field(description="LIC of the ONU.", examples=[1234])
    ost: str = Field(description="OST of the ONU.", examples=["up"])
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


class FiberHomePONOutSchema(BaseModel):
    id: PositiveInt = Field(description="PON port identifier.", examples=[1])
    slot: PositiveInt = Field(
        description="Slot number where the PON is located.", examples=[12]
    )
    status: str = Field(description="Operational status of the PON.", examples=["ON"])


class FiberHomePONAlarmOutSchema(BaseModel):
    slot: PositiveInt = Field(
        description="Slot number where the ONU is connected.", examples=[12]
    )
    pon: PositiveInt = Field(
        description="PON port number where the ONU is connected.", examples=[123]
    )
    onu: PositiveInt = Field(description="ONU number.", examples=[1234])
    status: str = Field(
        description="Alarm status reported for the ONU.", examples=["ON"]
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
    code: PositiveInt = Field(description="Alarm code.", examples=[1001])
    begintime: dt.datetime = Field(
        description="Alarm start timestamp.",
        examples=["2026-12-18T10:00:00"],
    )
    endtime: dt.datetime | None = Field(
        default=None,
        description="Alarm end timestamp, if cleared.",
        examples=["2026-12-18T10:30:00"],
    )
