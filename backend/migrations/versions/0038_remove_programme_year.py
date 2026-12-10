"""remove Programme and Year

Revision ID: 0038
Revises: 0037
Create Date: 2026-12-10 09:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0038"
down_revision: str | Sequence[str] | None = "0037"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # The team dropped Programme and Year (#179); Makers snapshots keep theirs.
    op.drop_constraint("ck_users_student_fields", "users", type_="check")
    op.drop_column("users", "programme")
    op.drop_column("users", "year")
    op.drop_index("uq_programmes_name_lower", table_name="programmes")
    op.drop_table("programmes")
    op.drop_column("vives_login_settings", "programme_claim")
    op.drop_column("vives_login_settings", "year_claim")


def downgrade() -> None:
    """Downgrade schema: the columns come back, the values don't."""
    op.add_column(
        "vives_login_settings",
        sa.Column("year_claim", sa.String(100), nullable=False, server_default="year"),
    )
    op.add_column(
        "vives_login_settings",
        sa.Column(
            "programme_claim",
            sa.String(100),
            nullable=False,
            server_default="programme",
        ),
    )
    op.create_table(
        "programmes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_programmes_name_lower",
        "programmes",
        [sa.text("lower(name)")],
        unique=True,
    )
    op.execute("INSERT INTO programmes (name) VALUES ('Electronics-ICT')")
    op.add_column("users", sa.Column("programme", sa.String(100), nullable=True))
    op.add_column("users", sa.Column("year", sa.String(20), nullable=True))
    op.execute(
        "UPDATE users SET programme = 'Electronics-ICT', year = '1' "
        "WHERE role = 'student'"
    )
    op.create_check_constraint(
        "ck_users_student_fields",
        "users",
        "(role = 'student') = (programme IS NOT NULL AND year IS NOT NULL)",
    )
