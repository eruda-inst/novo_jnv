from sqlalchemy import TIMESTAMP, Boolean, Column, Integer, String, func, text

from noname.v1 import database


class OLTModel(database.Base):
    __tablename__ = "olts"

    id = Column(type_=Integer, primary_key=True)
    ip_address = Column(type_=String, nullable=False, unique=True)
    protocol = Column(type_=String, nullable=False, index=True)
    port = Column(type_=Integer, nullable=False, index=True)
    snmp_port = Column(type_=Integer, nullable=False, index=True)
    snmp_community = Column(type_=String, nullable=False, index=True)
    snmp_version = Column(type_=String, nullable=False, index=True)
    username = Column(type_=String, nullable=False)
    password = Column(type_=String, nullable=False)
    enable_password = Column(type_=String, nullable=False)
    vendor = Column(type_=String, nullable=False, index=True)
    model = Column(type_=String, index=True)
    name = Column(type_=String)
    mac_address = Column(type_=String, unique=True)
    pop_id = Column(type_=Integer, unique=True)
    is_active = Column(
        type_=Boolean, server_default=text("true"), index=True, nullable=False
    )
    created_at = Column(
        type_=TIMESTAMP(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at = Column(type_=TIMESTAMP(timezone=True), onupdate=func.now())
