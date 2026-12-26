"""Add hr_manager and it_ops_manager roles to users and organization_invitations constraints.

Revision ID: 20261226_0006
Revises: 20261225_0005
Create Date: 2026-12-26
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261226_0006"
down_revision: str | None = "20261225_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_USER_ROLES_SQL = (
    "role IN ('super_admin', 'org_admin', 'business_manager', 'hr_manager', "
    "'data_analyst', 'support_manager', 'it_ops_manager', 'employee')"
)
_OLD_USER_ROLES_SQL = (
    "role IN ('super_admin', 'org_admin', 'business_manager', "
    "'data_analyst', 'support_manager', 'employee')"
)
_NEW_INVITE_ROLES_SQL = (
    "role IN ('org_admin', 'business_manager', 'hr_manager', 'data_analyst', "
    "'support_manager', 'it_ops_manager', 'employee')"
)
_OLD_INVITE_ROLES_SQL = (
    "role IN ('org_admin', 'business_manager', 'data_analyst', "
    "'support_manager', 'employee')"
)


def _replace_check_constraint(table_name: str, logical_name: str, sqltext: str) -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing_checks = inspector.get_check_constraints(table_name)
    full_name = f"ck_{table_name}_{logical_name}"
    matching = [c["name"] for c in existing_checks if c.get("name") in (full_name, logical_name)]

    # Use empty naming convention when dropping an already-prefixed reflected constraint name.
    with op.batch_alter_table(table_name, naming_convention={}) as batch_op:
        for cname in matching:
            batch_op.drop_constraint(cname, type_="check")
        batch_op.create_check_constraint(full_name, sqltext)


def upgrade() -> None:
    _replace_check_constraint("users", "valid_user_role", _NEW_USER_ROLES_SQL)
    _replace_check_constraint("organization_invitations", "valid_invitation_role", _NEW_INVITE_ROLES_SQL)


def downgrade() -> None:
    _replace_check_constraint("users", "valid_user_role", _OLD_USER_ROLES_SQL)
    _replace_check_constraint("organization_invitations", "valid_invitation_role", _OLD_INVITE_ROLES_SQL)
