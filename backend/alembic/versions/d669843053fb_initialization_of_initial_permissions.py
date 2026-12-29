"""initialization of initial permissions

Revision ID: d669843053fb
Revises: cf48d20fc623
Create Date: 2026-11-30 14:47:56.105261

"""

from collections.abc import Sequence
from typing import Final, TypedDict

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d669843053fb"
down_revision: str | Sequence[str] | None = "cf48d20fc623"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


Permission = TypedDict("Permission", {"name": str, "code": str, "description": str})

PERMISSIONS: Final[list[Permission]] = [
    # Users
    {
        "name": "Criar usuários",
        "code": "usuarios:criar",
        "description": "Permite criar usuários.",
    },
    {
        "name": "Ver usuários",
        "code": "usuarios:ver",
        "description": "Permite ver usuários.",
    },
    {
        "name": "Editar usuários",
        "code": "usuarios:editar",
        "description": "Permite editar usuários.",
    },
    {
        "name": "Apagar usuários",
        "code": "usuarios:apagar",
        "description": "Permite apagar usuários.",
    },
    # Permissions
    {
        "name": "Criar permissões",
        "code": "permissoes:criar",
        "description": "Permite criar permissões.",
    },
    {
        "name": "Ver permissões",
        "code": "permissoes:ver",
        "description": "Permite ver permissões.",
    },
    {
        "name": "Editar permissões",
        "code": "permissoes:editar",
        "description": "Permite editar permissões.",
    },
    {
        "name": "Apagar permissões",
        "code": "permissoes:apagar",
        "description": "Permite apagar permissões.",
    },
    # Roles
    {
        "name": "Criar perfis",
        "code": "perfis:criar",
        "description": "Permite criar perfis.",
    },
    {"name": "Ver perfis", "code": "perfis:ver", "description": "Permite ver perfis."},
    {
        "name": "Editar perfis",
        "code": "perfis:editar",
        "description": "Permite editar perfis.",
    },
    {
        "name": "Apagar perfis",
        "code": "perfis:apagar",
        "description": "Permite apagar perfis.",
    },
    # OLTs
    {
        "name": "Criar OLTs",
        "code": "olts:criar",
        "description": "Permite criar OLTs.",
    },
    {"name": "Ver OLTs", "code": "olts:ver", "description": "Permite ver OLTs."},
    {
        "name": "Editar OLTs",
        "code": "olts:editar",
        "description": "Permite editar OLTs.",
    },
    {
        "name": "Apagar OLTs",
        "code": "olts:apagar",
        "description": "Permite apagar OLTs.",
    },
    # Datacom
    {
        "name": "Criar OLTs Datacom",
        "code": "datacom:criar",
        "description": "Permite executar comandos de criação em OLTs Datacom.",
    },
    {
        "name": "Ver OLTs Datacom",
        "code": "datacom:ver",
        "description": "Permite executar comandos de visualização em OLTs Datacom.",
    },
    {
        "name": "Editar OLTs Datacom",
        "code": "datacom:editar",
        "description": "Permite executar comandos de edição em OLTs Datacom.",
    },
    {
        "name": "Apagar OLTs Datacom",
        "code": "datacom:apagar",
        "description": "Permite executar comandos de deleção em OLTs Datacom.",
    },
    # FiberHome
    {
        "name": "Criar OLTs FiberHome",
        "code": "fiberhome:criar",
        "description": "Permite executar comandos de criação em OLTs FiberHome.",
    },
    {
        "name": "Ver OLTs FiberHome",
        "code": "fiberhome:ver",
        "description": "Permite executar comandos de visualização em OLTs FiberHome.",
    },
    {
        "name": "Editar OLTs FiberHome",
        "code": "fiberhome:editar",
        "description": "Permite executar comandos de edição em OLTs FiberHome.",
    },
    {
        "name": "Apagar OLTs FiberHome",
        "code": "fiberhome:apagar",
        "description": "Permite executar comandos de deleção em OLTs FiberHome.",
    },
    # V-SOL
    {
        "name": "Criar OLTs V-SOL",
        "code": "vsol:criar",
        "description": "Permite executar comandos de criação em OLTs V-SOL.",
    },
    {
        "name": "Ver OLTs V-SOL",
        "code": "vsol:ver",
        "description": "Permite executar comandos de visualização em OLTs V-SOL.",
    },
    {
        "name": "Editar OLTs V-SOL",
        "code": "vsol:editar",
        "description": "Permite executar comandos de edição em OLTs V-SOL.",
    },
    {
        "name": "Apagar OLTs V-SOL",
        "code": "vsol:apagar",
        "description": "Permite executar comandos de deleção em OLTs V-SOL.",
    },
    # Dashboards
    {
        "name": "Ver dashboards",
        "code": "dashboards:ver",
        "description": "Permite ver métricas e gráficos de dashboards.",
    },
]


def upgrade() -> None:
    for permission in PERMISSIONS:
        op.execute(
            sa.text("""
                INSERT INTO permissions (name, code, description)
                SELECT :name, :code, :description
                WHERE NOT EXISTS (SELECT 1 FROM permissions WHERE code = :code);
            """).bindparams(
                name=permission["name"],
                code=permission["code"],
                description=permission["description"],
            )
        )


def downgrade() -> None:
    for permission in PERMISSIONS:
        op.execute(
            sa.text("""
                DELETE FROM permissions WHERE code = :code;
            """).bindparams(
                code=permission["code"],
            )
        )
