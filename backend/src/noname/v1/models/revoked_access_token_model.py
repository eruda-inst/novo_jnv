from typing import Any

from sqlalchemy import TIMESTAMP, Column, ForeignKey, Integer, String, func

from noname.v1 import database


class RevokedAccessTokenModel(database.Base):
    __tablename__ = "revoked_access_tokens"

    jti = Column(type_=String, primary_key=True)
    expires_at = Column(type_=TIMESTAMP(timezone=True), nullable=False, index=True)
    created_at = Column(
        type_=TIMESTAMP(timezone=True), server_default=func.now(), nullable=False
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "jti": self.jti,
            "expires_at": self.expires_at,
            "created_at": self.created_at,
            "user_id": self.user_id,
        }
