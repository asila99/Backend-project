from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '7e455319baea'
down_revision: Union[str, Sequence[str], None] = '9feacbb356ec'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('user_subscriptions',
    sa.Column('subscriber_id', sa.Integer(), nullable=False),
    sa.Column('target_id', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('subscriber_id <> target_id', name='ck_user_subscriptions_not_self'),
    sa.ForeignKeyConstraint(['subscriber_id'], ['users.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['target_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('subscriber_id', 'target_id')
    )
    op.create_index('ix_user_subscriptions_target_id_created_at', 'user_subscriptions', ['target_id', 'created_at'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_user_subscriptions_target_id_created_at', table_name='user_subscriptions')
    op.drop_table('user_subscriptions')
