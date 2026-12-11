from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import Comment
from app.schemas.comment import CommentListParams


def get_comment(db: Session, comment_id: int) -> Comment | None:
    return db.scalar(
        select(Comment)
        .where(Comment.id == comment_id)
        .options(joinedload(Comment.author), joinedload(Comment.post))
        .execution_options(populate_existing=True)
    )


def list_comments(
    db: Session, post_id: int, params: CommentListParams
) -> tuple[list[Comment], int]:
    total = db.scalar(select(func.count()).where(Comment.post_id == post_id))

    if params.order == "desc":
        order_by = (Comment.created_at.desc(), Comment.id.desc())
    else:
        order_by = (Comment.created_at.asc(), Comment.id.asc())

    items = db.scalars(
        select(Comment)
        .where(Comment.post_id == post_id)
        .options(joinedload(Comment.author))
        .order_by(*order_by)
        .limit(params.limit)
        .offset(params.offset)
    ).all()
    return list(items), total
