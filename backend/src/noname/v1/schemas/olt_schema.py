import datetime as dt
from functools import lru_cache
from typing import Self
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PositiveInt,
    field_serializer,
    field_validator,
    model_validator,
)

from noname.v1 import config, utilities


@lru_cache
def get_fernet() -> Fernet:
    key = config.settings.olt_password_secret_key.get_secret_value().encode()
    return Fernet(key)


class OLTInSchema(BaseModel):
    ip_address: str = Field(
        description="IP address used to connect to and manage the OLT.",
        examples=["127.0.0.1"],
    )
    protocol: utilities.Protocol | None = Field(
        default=utilities.Protocol.SSH,
        description="Remote access protocol used to communicate with the OLT.",
        examples=[utilities.Protocol.SSH],
    )
    port: PositiveInt | None = Field(
        default=None,
        description="TCP port number for the remote management connection.",
        examples=[utilities.Port.SSH],
    )
    snmp_port: PositiveInt | None = Field(
        default=utilities.Port.SNMP,
        description="UDP port number used for SNMP communication with the OLT.",
        examples=[utilities.Port.SNMP],
    )
    snmp_community: str = Field(
        description="SNMP community string used to authenticate SNMP requests to the OLT.",
        examples=["admin123"],
    )
    snmp_version: utilities.SNMPVersion | None = Field(
        default="2c",
        description="SNMP protocol version used to communicate with the OLT.",
        examples=["2c"],
    )
    username: str = Field(
        description="Username for authenticating to the OLT management interface.",
        examples=["admin"],
    )
    password: str = Field(
        description="Password for authenticating to the OLT management interface.",
        examples=["admin123"],
    )
    enable_password: str | None = Field(
        default=None,
        description="Password for entering privileged (enable) mode on the OLT management interface.",
        examples=["admin321"],
    )
    vendor: str = Field(
        description="Manufacturer or vendor of the OLT hardware.",
        examples=["XYZ"],
    )
    model: str | None = Field(
        default=None,
        description="Hardware model designation of the OLT.",
        examples=["ABC"],
    )
    name: str | None = Field(
        default=None,
        description="Human-readable name or label identifying the OLT.",
        examples=["JKL"],
    )
    mac_address: str | None = Field(
        default=None,
        description="MAC address of the OLT management interface.",
        examples=["00:1A:2B:3C:4D:5E"],
    )
    pop_id: PositiveInt | None = Field(
        default=None,
        description="Identifier of the Point of Presence (PoP) where the OLT is installed.",
        examples=[1],
    )
    is_active: bool | None = Field(
        default=True,
        description="Indicates whether the OLT is currently active and enabled in the system.",
        examples=[True],
    )

    @field_validator("password", "enable_password", "snmp_community")
    @classmethod
    def encypt(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return get_fernet().encrypt(value.encode()).decode()

    @model_validator(mode="after")
    def resolve_enable_password(self) -> Self:
        if self.enable_password is None:
            self.enable_password = self.password
        return self

    @model_validator(mode="after")
    def resolve_port_from_protocol(self) -> Self:
        if self.port is not None:
            return self

        effective_protocol = self.protocol or utilities.Protocol.TELNET
        if effective_protocol == utilities.Protocol.TELNET:
            self.port = utilities.Port.TELNET
        elif effective_protocol == utilities.Protocol.SSH:
            self.port = utilities.Port.SSH

        return self


class OLTOutSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: PositiveInt = Field(description="ID of the OLT.", examples=[1])
    ip_address: str = Field(
        description="IP address used to connect to and manage the OLT.",
        examples=["127.0.0.1"],
    )
    protocol: utilities.Protocol | None = Field(
        default=utilities.Protocol.SSH,
        description="Remote access protocol used to communicate with the OLT.",
        examples=[utilities.Protocol.SSH],
    )
    port: PositiveInt | None = Field(
        default=utilities.Port.SSH,
        description="TCP port number for the remote management connection.",
        examples=[utilities.Port.SSH],
    )
    snmp_port: PositiveInt | None = Field(
        default=utilities.Port.SNMP,
        description="UDP port number used for SNMP communication with the OLT.",
        examples=[utilities.Port.SNMP],
    )
    snmp_version: utilities.SNMPVersion | None = Field(
        default="2c",
        description="SNMP protocol version used to communicate with the OLT.",
        examples=["2c"],
    )
    username: str = Field(
        description="Username for authenticating to the OLT management interface.",
        examples=["admin"],
    )
    vendor: str = Field(
        description="Manufacturer or vendor of the OLT hardware.", examples=["XYZ"]
    )
    model: str | None = Field(
        default=None,
        description="Hardware model designation of the OLT.",
        examples=["ABC"],
    )
    name: str | None = Field(
        default=None,
        description="Human-readable name or label identifying the OLT.",
        examples=["JKL"],
    )
    mac_address: str | None = Field(
        default=None,
        description="MAC address of the OLT management interface.",
        examples=["00:1A:2B:3C:4D:5E"],
    )
    pop_id: PositiveInt | None = Field(
        default=None,
        description="Identifier of the Point of Presence (PoP) where the OLT is installed.",
        examples=[12],
    )
    is_active: bool | None = Field(
        default=True,
        description="Indicates whether the OLT is currently active and enabled in the system.",
        examples=[True],
    )
    created_at: dt.datetime = Field(
        description="Timestamp when the OLT was created.",
        examples=["2024-01-15T10:30:00Z"],
    )
    updated_at: dt.datetime | None = Field(
        default=None,
        description="Timestamp when the OLT was last updated.",
        examples=["2024-01-15T10:30:00Z"],
    )

    @field_serializer("created_at", "updated_at")
    def serialize_timestamps(self, value: dt.datetime | None) -> dt.datetime | None:
        if value is not None:
            return value.astimezone(tz=ZoneInfo(config.settings.timezone))
        return value


class OLTUpdateSchema(BaseModel):
    ip_address: str | None = Field(
        default=None,
        description="IP address used to connect to and manage the OLT.",
        examples=["127.0.0.1"],
    )
    protocol: utilities.Protocol | None = Field(
        default=None,
        description="Remote access protocol used to communicate with the OLT.",
        examples=[utilities.Protocol.SSH],
    )
    port: PositiveInt | None = Field(
        default=None,
        description="TCP port number for the remote management connection.",
        examples=[utilities.Port.SSH],
    )
    snmp_port: PositiveInt | None = Field(
        default=None,
        description="UDP port number used for SNMP communication with the OLT.",
        examples=[utilities.Port.SNMP],
    )
    snmp_community: str | None = Field(
        default=None,
        description="SNMP community string used to authenticate SNMP requests to the OLT.",
        examples=["admin123"],
    )
    snmp_version: utilities.SNMPVersion | None = Field(
        default=None,
        description="SNMP protocol version used to communicate with the OLT.",
        examples=["2c"],
    )
    username: str | None = Field(
        default=None,
        description="Username for authenticating to the OLT management interface.",
        examples=["admin"],
    )
    password: str | None = Field(
        default=None,
        description="Password for authenticating to the OLT management interface.",
        examples=["admin123"],
    )
    enable_password: str | None = Field(
        default=None,
        description="Password for entering privileged (enable) mode on the OLT management interface.",
        examples=["admin321"],
    )
    vendor: str | None = Field(
        default=None,
        description="Manufacturer or vendor of the OLT hardware.",
        examples=["XYZ"],
    )
    model: str | None = Field(
        default=None,
        description="Hardware model designation of the OLT.",
        examples=["ABC"],
    )
    name: str | None = Field(
        default=None,
        description="Human-readable name or label identifying the OLT.",
        examples=["JKL"],
    )
    mac_address: str | None = Field(
        default=None,
        description="MAC address of the OLT management interface.",
        examples=["00:1A:2B:3C:4D:5E"],
    )
    pop_id: PositiveInt | None = Field(
        default=None,
        description="Identifier of the Point of Presence (PoP) where the OLT is installed.",
        examples=[1],
    )
    is_active: bool | None = Field(
        default=None,
        description="Indicates whether the OLT is currently active and enabled in the system.",
        examples=[True],
    )

    @field_validator("password", "enable_password", "snmp_community")
    @classmethod
    def encrypt(cls, value: str | None) -> str | None:
        if value is not None:
            return get_fernet().encrypt(value.encode()).decode()
        return None
