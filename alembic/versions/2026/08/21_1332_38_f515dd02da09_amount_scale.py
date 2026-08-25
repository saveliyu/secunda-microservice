"""amount scale

Revision ID: f515dd02da09
Revises: e2bfbccad0f6
Create Date: 2026-08-21 13:32:38.031045

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "f515dd02da09"
down_revision: Union[str, Sequence[str], None] = "e2bfbccad0f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column(
        "payment",
        "amount",
        existing_type=sa.NUMERIC(precision=19, scale=4),
        type_=sa.Numeric(precision=19, scale=2),
        existing_nullable=False,
    )
    # ### end Alembic commands ###


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        "payment",
        "amount",
        existing_type=sa.Numeric(precision=19, scale=2),
        type_=sa.NUMERIC(precision=19, scale=4),
        existing_nullable=False,
    )
