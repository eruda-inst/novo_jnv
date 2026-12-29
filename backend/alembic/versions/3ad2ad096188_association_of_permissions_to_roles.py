"""association of permissions to roles

Revision ID: 3ad2ad096188
Revises: 4c49162541b8
Create Date: 2026-11-30 15:36:52.058270

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "3ad2ad096188"
down_revision: str | Sequence[str] | None = "4c49162541b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ROLE_PERMISSIONS: dict[str, list[str]] = {
    # Users
    "usuarios_administrador": [
        "usuarios:criar",
        "usuarios:ver",
        "usuarios:editar",
        "usuarios:apagar",
    ],
    # Permissions
    "permissoes_administrador": [
        "permissoes:criar",
        "permissoes:ver",
        "permissoes:editar",
        "permissoes:apagar",
    ],
    # Roles
    "perfis_administrador": [
        "perfis:criar",
        "perfis:ver",
        "perfis:editar",
        "perfis:apagar",
    ],
    # OLTS
    "olts_administrador": [
        "olts:criar",
        "olts:ver",
        "olts:editar",
        "olts:apagar",
    ],
    # Datacom
    "datacom_administrador": [
        "datacom:criar",
        "datacom:ver",
        "datacom:editar",
        "datacom:apagar",
    ],
    # FiberHome
    "fiberhome_administrador": [
        "fiberhome:criar",
        "fiberhome:ver",
        "fiberhome:editar",
        "fiberhome:apagar",
    ],
    # V-SOL
    "vsol_administrador": [
        "vsol:criar",
        "vsol:ver",
        "vsol:editar",
        "vsol:apagar",
    ],
    # Dashboard
    "dashboards_analista": ["dashboards:ver"],
    # Administrator
    "administrador": [
        # Users
        "usuarios:criar",
        "usuarios:ver",
        "usuarios:editar",
        "usuarios:apagar",
        # Permissions
        "permissoes:criar",
        "permissoes:ver",
        "permissoes:editar",
        "permissoes:apagar",
        # Roles
        "perfis:criar",
        "perfis:ver",
        "perfis:editar",
        "perfis:apagar",
        # OLTs
        "olts:criar",
        "olts:ver",
        "olts:editar",
        "olts:apagar",
        # Datacom
        "datacom:criar",
        "datacom:ver",
        "datacom:editar",
        "datacom:apagar",
        # FiberHome
        "fiberhome:criar",
        "fiberhome:ver",
        "fiberhome:editar",
        "fiberhome:apagar",
        # V-SOL
        "vsol:criar",
        "vsol:ver",
        "vsol:editar",
        "vsol:apagar",
        # Dashboards
        "dashboards:ver",
    ],
    # Super administrador
    "super_administrador": [
        # Users
        "usuarios:criar",
        "usuarios:ver",
        "usuarios:editar",
        "usuarios:apagar",
        # Permissions
        "permissoes:criar",
        "permissoes:ver",
        "permissoes:editar",
        "permissoes:apagar",
        # Roles
        "perfis:criar",
        "perfis:ver",
        "perfis:editar",
        "perfis:apagar",
        # OLTs
        "olts:criar",
        "olts:ver",
        "olts:editar",
        "olts:apagar",
        # Datacom
        "datacom:criar",
        "datacom:ver",
        "datacom:editar",
        "datacom:apagar",
        # FiberHome
        "fiberhome:criar",
        "fiberhome:ver",
        "fiberhome:editar",
        "fiberhome:apagar",
        # V-SOL
        "vsol:criar",
        "vsol:ver",
        "vsol:editar",
        "vsol:apagar",
        # Dashboards
        "dashboards:ver",
    ],
}


def upgrade() -> None:
    for role_code, permission_codes in ROLE_PERMISSIONS.items():
        for permission_code in permission_codes:
            op.execute(
                sa.text("""
                    INSERT INTO roles_permissions (role_id, permission_id)
                    SELECT r.id, p.id
                    FROM roles r, permissions p
                    WHERE r.code = :role_code
                        AND p.code = :permission_code
                        AND NOT EXISTS (
                            SELECT 1
                            FROM roles_permissions rp
                            WHERE rp.role_id = r.id
                            AND rp.permission_id = p.id
                        );
                """).bindparams(
                    role_code=role_code,
                    permission_code=permission_code,
                )
            )


def downgrade() -> None:
    for role_code, permission_codes in ROLE_PERMISSIONS.items():
        for permission_code in permission_codes:
            op.execute(
                sa.text("""
                    DELETE FROM roles_permissions
                    WHERE role_id = (
                        SELECT id FROM roles WHERE code = :role_code
                    )
                    AND permission_id = (
                        SELECT id FROM permissions WHERE code = :permission_code
                    );
                """).bindparams(
                    role_code=role_code,
                    permission_code=permission_code,
                )
            )
