"""TikTok video to the inbox

Revision ID: 0039
Revises: 0038
Create Date: 2026-12-10 13:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0039"
down_revision: str | Sequence[str] | None = "0038"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_STATES = "state IN ('scheduled', 'published', 'to_post_by_hand', 'posted_by_hand')"
NEW_STATES = (
    "state IN ('scheduled', 'published', 'in_inbox', 'to_post_by_hand', "
    "'posted_by_hand')"
)


def upgrade() -> None:
    """Upgrade schema."""
    # The video goes to the TikTok inbox instead of Direct Post, so a person
    # can add sound or music in the app (team request R25); it then waits
    # "in_inbox" until someone presses Posted.
    op.add_column(
        "tiktok_posts",
        sa.Column("to_inbox", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.drop_constraint("ck_tiktok_posts_state", "tiktok_posts", type_="check")
    op.create_check_constraint("ck_tiktok_posts_state", "tiktok_posts", NEW_STATES)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "UPDATE tiktok_posts SET state = 'to_post_by_hand' WHERE state = 'in_inbox'"
    )
    op.drop_constraint("ck_tiktok_posts_state", "tiktok_posts", type_="check")
    op.create_check_constraint("ck_tiktok_posts_state", "tiktok_posts", OLD_STATES)
    op.drop_column("tiktok_posts", "to_inbox")
