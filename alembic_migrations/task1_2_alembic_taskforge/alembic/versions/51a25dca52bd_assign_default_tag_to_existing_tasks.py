"""Assign default tag to existing tasks

Revision ID: 51a25dca52bd
Revises: 4b92b979b058
Create Date: 2026-12-12 13:37:39.528979

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '51a25dca52bd'
down_revision: Union[str, Sequence[str], None] = '4b92b979b058'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    conn = op.get_bind()
    result = conn.execute(
        sa.text("SELECT id FROM tags WHERE name = 'python'")
    )
    python_tag = result.fetchone()
    if not python_tag:
        return
    tag_id = python_tag[0]

    tasks = conn.execute(
        sa.text("""
            SELECT t.id FROM tasks t
            LEFT JOIN task_tags tt ON t.id = tt.task_id
            WHERE tt.task_id IS NULL
        """)
    ).fetchall()

    for task in tasks:
        conn.execute(
            sa.text("INSERT INTO task_tags (task_id, tag_id) VALUES (:tid, :tagid)"),
            {"tid": task[0], "tagid": tag_id},
        )


def downgrade() -> None:
    """Downgrade schema."""
    conn = op.get_bind()
    result = conn.execute(
        sa.text("SELECT id FROM tags WHERE name = 'python'")
    )
    python_tag = result.fetchone()
    if python_tag:
        conn.execute(
            sa.text("DELETE FROM task_tags WHERE tag_id = :tagid"),
            {"tagid": python_tag[0]},
        )
