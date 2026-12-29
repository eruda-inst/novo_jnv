from pydantic import BaseModel, Field, NonNegativeInt, PositiveInt, field_serializer

from noname.v1 import utilities


class DatacomDashboardONUOutSchema(BaseModel):
    olt_id: PositiveInt = Field(
        description="Identifier of the OLT the ONU belongs to.", examples=[1]
    )
    snmp_index: str = Field(
        description="SNMP index of the ONU row in the Datacom ONU interface table.",
        examples=["87654321"],
    )
    chassis: PositiveInt = Field(
        description="Chassis number parsed from the ONU interface description.",
        examples=[1],
    )
    slot: PositiveInt = Field(
        description="Slot number parsed from the ONU interface description.",
        examples=[1],
    )
    pon: PositiveInt = Field(
        description="PON port number parsed from the ONU interface description.",
        examples=[12],
    )
    onu: NonNegativeInt = Field(
        description="ONU number parsed from the ONU interface description.",
        examples=[123],
    )
    name: str | None = Field(
        default=None,
        description="ONU name as reported over SNMP, or `null` when unavailable.",
        examples=["onu.name"],
    )
    status: utilities.DatacomDashboardStatusCode = Field(
        description="Operational status of the ONU, serialized as its label.",
        examples=[utilities.DatacomDashboardStatusLabel.UP],
    )

    @field_serializer("status")
    def label_status(
        self, value: utilities.DatacomDashboardStatusCode
    ) -> utilities.DatacomDashboardStatusLabel:
        Codes = utilities.DatacomDashboardStatusCode
        Labels = utilities.DatacomDashboardStatusLabel
        map = {
            Codes.UP: Labels.UP,
            Codes.DOWN: Labels.DOWN,
            Codes.TESTING: Labels.TESTING,
            Codes.UNKNOWN: Labels.UNKNOWN,
            Codes.DORMANT: Labels.DORMANT,
            Codes.NOT_PRESENT: Labels.NOT_PRESENT,
            Codes.LOWER_LAYER_DOWN: Labels.LOWER_LAYER_DOWN,
        }
        return map[value]


class FiberHomeDashboardONUOutSchema(BaseModel):
    olt_id: PositiveInt = Field(
        description="Identifier of the OLT the ONU belongs to.", examples=[1]
    )
    snmp_index: str = Field(
        description="SNMP index of the ONU row in the Datacom ONU interface table.",
        examples=["87654321"],
    )
    slot: PositiveInt = Field(
        description="Slot number parsed from the ONU interface description.",
        examples=[1],
    )
    pon: PositiveInt = Field(
        description="PON port number parsed from the ONU interface description.",
        examples=[12],
    )
    onu: NonNegativeInt = Field(
        description="ONU number parsed from the ONU interface description.",
        examples=[123],
    )
    status: utilities.FiberHomeDashboardStatusCode = Field(
        description="Operational status of the ONU, serialized as its label.",
        examples=[utilities.FiberHomeDashboardStatusLabel.ONLINE],
    )

    @field_serializer("status")
    def label_status(
        self, value: utilities.FiberHomeDashboardStatusCode
    ) -> utilities.FiberHomeDashboardStatusLabel:
        Codes = utilities.FiberHomeDashboardStatusCode
        Labels = utilities.FiberHomeDashboardStatusLabel
        map = {
            Codes.LOS: Labels.LOS,
            Codes.OFFLINE: Labels.OFFLINE,
            Codes.ONLINE: Labels.ONLINE,
            Codes.PON_FIBER_BREAK: Labels.PON_FIBER_BREAK,
            Codes.POWER_FAILURE: Labels.POWER_FAILURE,
            Codes.SECONDARY_PON_FIBER_BREAK: Labels.SECONDARY_PON_FIBER_BREAK,
        }
        return map[value]


class VSOLDashboardONUOutSchema(BaseModel):
    olt_id: PositiveInt = Field(
        description="Identifier of the OLT the ONU belongs to.", examples=[1]
    )
    pon: PositiveInt = Field(
        description="PON port number parsed from the ONU interface description.",
        examples=[12],
    )
    onu: NonNegativeInt = Field(
        description="ONU number parsed from the ONU interface description.",
        examples=[123],
    )
    serial_number: str = Field(
        description="Serial number of the ONU.", examples=["TDTC35185d18"]
    )
    status: utilities.VSOLDashboardStatusCode = Field(
        description="Operational status of the ONU, serialized as its label.",
        examples=[utilities.VSOLDashboardStatusLabel.WORKING],
    )

    @field_serializer("status")
    def label_status(
        self, value: utilities.VSOLDashboardStatusCode
    ) -> utilities.VSOLDashboardStatusLabel:
        Codes = utilities.VSOLDashboardStatusCode
        Labels = utilities.VSOLDashboardStatusLabel
        map = {
            Codes.LOS: Labels.LOS,
            Codes.OFFLINE: Labels.OFFLINE,
            Codes.AUTH_FAIL: Labels.AUTH_FAIL,
            Codes.LOGGING: Labels.LOGGING,
            Codes.SYNC_MIB: Labels.SYNC_MIB,
            Codes.WORKING: Labels.WORKING,
            Codes.DYING_GASP: Labels.DYING_GASP,
        }
        return map[value]
