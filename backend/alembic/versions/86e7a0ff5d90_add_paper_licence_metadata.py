
"""add paper licence metadata

Revision ID: 86e7a0ff5d90
Revises: 57e3a439e611
Create Date: 2026-12-08 10:09:38.017418

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '86e7a0ff5d90'
down_revision: Union[str, Sequence[str], None] = '57e3a439e611'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        'papers',
        sa.Column('pmcid', sa.String(length=30), nullable=True),
    )

    op.add_column(
        'papers',
        sa.Column('license_type', sa.String(length=100), nullable=True),
    )

    op.add_column(
        'papers',
        sa.Column('license_url', sa.String(length=2048), nullable=True),
    )

    op.add_column(
        'papers',
        sa.Column('license_source', sa.String(length=100), nullable=True),
    )

    op.add_column(
        'papers',
        sa.Column(
            'license_verified',
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )

    op.add_column(
        'papers',
        sa.Column('redistribution_allowed', sa.Boolean(), nullable=True),
    )

    op.add_column(
        'papers',
        sa.Column(
            'full_text_available',
            sa.Boolean(),
            server_default=sa.false(),
            nullable=False,
        ),
    )

    op.create_unique_constraint(
        'uq_papers_pmcid',
        'papers',
        ['pmcid'],
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        'uq_papers_pmcid',
        'papers',
        type_='unique',
    )

    op.drop_column('papers', 'full_text_available')
    op.drop_column('papers', 'redistribution_allowed')
    op.drop_column('papers', 'license_verified')
    op.drop_column('papers', 'license_source')
    op.drop_column('papers', 'license_url')
    op.drop_column('papers', 'license_type')
    op.drop_column('papers', 'pmcid')
