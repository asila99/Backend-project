from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, SmallInteger, Text, func
from sqlalchemy.orm import Mapped, mapped_column, query_expression, relationship

from app.db import Base
from app.models.post import Post
from app.models.user import User

MAX_COMMENT_DEPTH = 3


class Comment(Base):
    __tablename__ = "comments"
    __table_args__ = (
        Index("ix_comments_post_id_created_at", "post_id", "created_at"),
        Index("ix_comments_parent_id_created_at", "parent_id", "created_at"),
        CheckConstraint(f"depth BETWEEN 1 AND {MAX_COMMENT_DEPTH}", name="ck_comments_depth_range"),
        CheckConstraint("(parent_id IS NULL) = (depth = 1)", name="ck_comments_root_depth"),
        CheckConstraint("deleted_at IS NOT NULL OR text IS NOT NULL", name="ck_comments_text_present"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"))
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("comments.id", ondelete="CASCADE")
    )
    depth: Mapped[int] = mapped_column(SmallInteger, server_default="1")
    text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    author: Mapped[User] = relationship()
    post: Mapped[Post] = relationship()

    replies_count: Mapped[int] = query_expression()

    @property
    def is_deleted(self) -> bool:
        return self.deleted_at is not None
