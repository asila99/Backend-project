from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '9feacbb356ec'
down_revision: Union[str, Sequence[str], None] = '2520feb54e79'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('comments', sa.Column('parent_id', sa.Integer(), nullable=True))
    op.add_column('comments', sa.Column('depth', sa.SmallInteger(), server_default='1', nullable=False))
    op.add_column('comments', sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True))
    op.alter_column('comments', 'text',
               existing_type=sa.TEXT(),
               nullable=True)
    op.create_index('ix_comments_parent_id_created_at', 'comments', ['parent_id', 'created_at'], unique=False)
    op.create_foreign_key('comments_parent_id_fkey', 'comments', 'comments', ['parent_id'], ['id'], ondelete='CASCADE')
    op.create_check_constraint('ck_comments_depth_range', 'comments', 'depth BETWEEN 1 AND 3')
    op.create_check_constraint('ck_comments_root_depth', 'comments', '(parent_id IS NULL) = (depth = 1)')
    op.create_check_constraint('ck_comments_text_present', 'comments', 'deleted_at IS NOT NULL OR text IS NOT NULL')


def downgrade() -> None:
    op.drop_constraint('ck_comments_text_present', 'comments', type_='check')
    op.drop_constraint('ck_comments_root_depth', 'comments', type_='check')
    op.drop_constraint('ck_comments_depth_range', 'comments', type_='check')
    op.execute("UPDATE comments SET text = '[комментарий удалён]' WHERE text IS NULL")
    op.drop_constraint('comments_parent_id_fkey', 'comments', type_='foreignkey')
    op.drop_index('ix_comments_parent_id_created_at', table_name='comments')
    op.alter_column('comments', 'text',
               existing_type=sa.TEXT(),
               nullable=False)
    op.drop_column('comments', 'deleted_at')
    op.drop_column('comments', 'depth')
    op.drop_column('comments', 'parent_id')
