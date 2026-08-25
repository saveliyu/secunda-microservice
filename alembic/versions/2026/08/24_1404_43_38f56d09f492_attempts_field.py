"""attempts field

Revision ID: 38f56d09f492
Revises: b8990f6690c4
Create Date: 2026-08-24 14:04:43.503581

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "38f56d09f492"
down_revision: Union[str, Sequence[str], None] = "b8990f6690c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("payment", sa.Column("attempts", sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("payment", "attempts")
