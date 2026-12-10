"""Guests who became a Member or Client of the same Project stop being Guests

Revision ID: 0040
Revises: 0039
Create Date: 2026-12-10 19:30:00

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0040"
down_revision: str | Sequence[str] | None = "0039"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Their Guest row would keep the Chat open after they leave the team or
    # stop following the Project (audit, 2026-12-10).
    op.execute(
        """
        DELETE FROM chat_guests g
        USING users u
        WHERE u.id = g.user_id AND u.project_id = g.project_id
        """
    )
    op.execute(
        """
        DELETE FROM chat_guests g
        USING project_clients c
        WHERE c.client_id = g.user_id AND c.project_id = g.project_id
        """
    )


def downgrade() -> None:
    # The removed rows were duplicates of a Member or Client link.
    pass
