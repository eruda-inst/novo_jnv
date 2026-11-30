"""creation of default user

Revision ID: 381755e8b575
Revises: 3ad2ad096188
Create Date: 2026-11-30 15:51:26.834775

"""

from collections.abc import Sequence
from typing import Final, TypedDict

import sqlalchemy as sa
from argon2 import PasswordHasher
from pydantic import EmailStr

from alembic import op
from noname.v1.config import settings

# revision identifiers, used by Alembic.
revision: str = "381755e8b575"
down_revision: str | Sequence[str] | None = "3ad2ad096188"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ph = PasswordHasher()

User = TypedDict(
    "User", {"email": EmailStr, "full_name": "str", "hashed_password": str}
)

DEFAULT_USER: Final[User] = {
    "email": settings.default_user_email,
    "full_name": settings.default_user_full_name,
    "hashed_password": ph.hash(settings.default_user_password.get_secret_value()),
}


def upgrade() -> None:
    op.execute(
        sa.text("""
            INSERT INTO users (full_name, email, password)
            SELECT :full_name, :email, :password
            WHERE NOT EXISTS (SELECT 1 FROM users WHERE email = :email);
        """).bindparams(
            full_name=DEFAULT_USER["full_name"],
            email=DEFAULT_USER["email"],
            password=DEFAULT_USER["hashed_password"],
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text("""
            DELETE FROM users WHERE email = :email;
        """).bindparams(
            email=DEFAULT_USER["email"],
        )
    )
