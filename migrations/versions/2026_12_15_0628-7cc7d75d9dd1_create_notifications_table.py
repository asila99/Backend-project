from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '7cc7d75d9dd1'
down_revision: Union[str, Sequence[str], None] = '7e455319baea'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('notifications',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('recipient_id', sa.Integer(), nullable=False),
    sa.Column('actor_id', sa.Integer(), nullable=False),
    sa.Column('type', sa.Enum('POST_LIKE', 'POST_COMMENT', 'COMMENT_REPLY', 'NEW_SUBSCRIBER', name='notification_type'), nullable=False),
    sa.Column('post_id', sa.Integer(), nullable=True),
    sa.Column('comment_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['comment_id'], ['comments.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['post_id'], ['posts.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['recipient_id'], ['users.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_notifications_actor_id'), 'notifications', ['actor_id'], unique=False)
    op.create_index(op.f('ix_notifications_comment_id'), 'notifications', ['comment_id'], unique=False)
    op.create_index(op.f('ix_notifications_post_id'), 'notifications', ['post_id'], unique=False)
    op.create_index('ix_notifications_recipient_id_created_at', 'notifications', ['recipient_id', 'created_at'], unique=False)
    op.create_index('ix_notifications_recipient_id_unread', 'notifications', ['recipient_id'], unique=False, postgresql_where=sa.text('read_at IS NULL'))
    op.create_index('uq_notifications_new_subscriber', 'notifications', ['actor_id', 'recipient_id'], unique=True, postgresql_where=sa.text("type = 'NEW_SUBSCRIBER'"))
    op.create_index('uq_notifications_post_like', 'notifications', ['actor_id', 'post_id'], unique=True, postgresql_where=sa.text("type = 'POST_LIKE'"))


def downgrade() -> None:
    op.drop_index('uq_notifications_post_like', table_name='notifications', postgresql_where=sa.text("type = 'POST_LIKE'"))
    op.drop_index('uq_notifications_new_subscriber', table_name='notifications', postgresql_where=sa.text("type = 'NEW_SUBSCRIBER'"))
    op.drop_index('ix_notifications_recipient_id_unread', table_name='notifications', postgresql_where=sa.text('read_at IS NULL'))
    op.drop_index('ix_notifications_recipient_id_created_at', table_name='notifications')
    op.drop_index(op.f('ix_notifications_post_id'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_comment_id'), table_name='notifications')
    op.drop_index(op.f('ix_notifications_actor_id'), table_name='notifications')
    op.drop_table('notifications')
    sa.Enum(name='notification_type').drop(op.get_bind(), checkfirst=True)
