"""initialization of initial roles

Revision ID: 4c49162541b8
Revises: d669843053fb
Create Date: 2026-11-30 15:20:47.537143

"""

from collections.abc import Sequence
from typing import Final, TypedDict

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "4c49162541b8"
down_revision: str | Sequence[str] | None = "d669843053fb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


Role = TypedDict("Role", {"code": str, "name": str, "description": str})

ROLES: Final[list[Role]] = [
    # usuarios_administrador
    {
        "code": "usuarios_administrador",
        "name": "Administrador de usuários",
        "description": "Permite criar, ver, editar e apagar usuários.",
    },
    # permissoes_administrador
    {
        "code": "permissoes_administrador",
        "name": "Administrador de permissões",
        "description": "Permite criar, ver, editar e apagar permissões.",
    },
    # perfis_administrador
    {
        "code": "perfis_administrador",
        "name": "Administrador de perfis",
        "description": "Permite criar, ver, editar e apagar perfis.",
    },
    # olts_administrador
    {
        "code": "olts_administrador",
        "name": "Administrador de OLTs",
        "description": "Permite criar, ver, editar e apagar OLTs.",
    },
    # datacom_administrador
    {
        "code": "datacom_administrador",
        "name": "Administrador de OLTs Datacom",
        "description": "Permite executar comandos de criação, deleção, edição e visualização em OLTs Datacom.",
    },
    # fiberhome_administrador
    {
        "code": "fiberhome_administrador",
        "name": "Administrador de OLTs FiberHome",
        "description": "Permite executar comandos de criação, deleção, edição e visualização em OLTs FiberHome.",
    },
    # vsol_administrador
    {
        "code": "vsol_administrador",
        "name": "Administrador de OLTs V-SOL",
        "description": "Permite executar comandos de criação, deleção, edição e visualização em OLTs V-SOL.",
    },
    # dashboards_analista
    {
        "code": "dashboards_analista",
        "name": "Analista de dashboards",
        "description": "Permite ver métricas e gráficos de dashboards.",
    },
    # administrador
    {
        "code": "administrador",
        "name": "Administrador",
        "description": "Permite controle total ao sistema.",
    },
    # super_administrador
    {
        "code": "super_administrador",
        "name": "Super administrador",
        "description": "Permite privilégios superiores a um administrador.",
    },
]


def upgrade() -> None:
    for role in ROLES:
        op.execute(
            sa.text("""
                INSERT INTO roles (code, name, description)
                SELECT :code, :name, :description
                WHERE NOT EXISTS (SELECT 1 FROM roles WHERE code = :code);
            """).bindparams(
                code=role["code"],
                name=role["name"],
                description=role["description"],
            )
        )


def downgrade() -> None:
    for role in ROLES:
        op.execute(
            sa.text("""
                DELETE FROM roles WHERE code = :code;
            """).bindparams(
                code=role["code"],
            )
        )
