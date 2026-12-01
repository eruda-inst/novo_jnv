"""association of role to default user

Revision ID: 24204c320ec5
Revises: 381755e8b575
Create Date: 2026-11-30 16:06:48.036638

"""

from collections.abc import Sequence
from typing import Final

import sqlalchemy as sa

from alembic import op
from noname.v1.config import settings

# revision identifiers, used by Alembic.
revision: str = "24204c320ec5"
down_revision: str | Sequence[str] | None = "381755e8b575"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


DEFAULT_ROLE_CODE: Final[str] = "super_administrador"


def upgrade() -> None:
    op.execute(
        sa.text("""
            INSERT INTO users_roles (user_id, role_id)
            SELECT u.id, r.id
            FROM users u
            CROSS JOIN roles r
            WHERE u.email = :email
                AND r.code = :role_code
                AND NOT EXISTS (
                    SELECT 1
                    FROM users_roles ur
                    WHERE ur.user_id = u.id
                    AND ur.role_id = r.id
                );
        """).bindparams(
            email=settings.default_user_email,
            role_code=DEFAULT_ROLE_CODE,
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text("""
            DELETE FROM users_roles
            WHERE user_id = (
                SELECT id FROM users WHERE email = :email
            )
            AND role_id = (
                SELECT id FROM roles WHERE code = :role_code
            );
        """).bindparams(
            email=settings.default_user_email,
            role_code=DEFAULT_ROLE_CODE,
        )
    )
