from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func, true
from sqlalchemy.orm import Mapped, mapped_column, query_expression, relationship

from app.db import Base
from app.models.post_reaction import ReactionType
from app.models.user import User


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    text: Mapped[str] = mapped_column(Text)
    is_public: Mapped[bool] = mapped_column(server_default=true())
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    author: Mapped[User] = relationship()

    likes_count: Mapped[int] = query_expression()
    dislikes_count: Mapped[int] = query_expression()
    my_reaction: Mapped[ReactionType | None] = query_expression()
    comments_count: Mapped[int] = query_expression()
