"""Seed initial tags

Revision ID: 4b92b979b058
Revises: 380a411d3d5d
Create Date: 2026-12-12 13:36:30.643751

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4b92b979b058'
down_revision: Union[str, Sequence[str], None] = '380a411d3d5d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    tags_table = sa.table(
        'tags',
        sa.column('id', sa.Integer),
        sa.column('name', sa.String),
    )

    op.bulk_insert(tags_table, [
        {"name": "python"},
        {"name": "fastapi"},
        {"name": "sqlalchemy"},
        {"name": "alembic"},
        {"name": "postgresql"},
    ])


def downgrade() -> None:
    """Downgrade schema."""
    tags_table = sa.table(
        'tags',
        sa.column('id', sa.Integer),
        sa.column('name', sa.String),
    )
    op.execute(tags_table.delete().where(tags_table.c.name.in_([
        "python", "fastapi", "sqlalchemy", "alembic", "postgresql"
    ])))
