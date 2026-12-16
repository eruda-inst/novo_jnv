from pydantic import BaseModel, Field, PositiveInt


class VSOLONUOutSchema(BaseModel):
    id: PositiveInt = Field(description="ID of the ONU.", examples=[1])
    admin_state: str = Field(
        description="Administrative state of the ONU.", examples=["enable"]
    )
    omcc_state: str = Field(description="OMCC state of the ONU.", examples=["enable"])
    phase_state: str = Field(
        description="Phase state of the ONU.", examples=["working"]
    )
    channel: str = Field(
        description="Channel (serial number) of the ONU.",
        min_length=12,
        max_length=12,
        examples=["ABCDEFG12345"],
    )
    model: str = Field(description="Model of the ONU.", examples=["AB123"])
    profile: str = Field(description="Profile of the ONU.", examples=["default"])
    mode: str = Field(description="Mode of the ONU.", examples=["sn"])
