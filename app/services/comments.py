from sqlalchemy import ColumnElement, Select, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased, joinedload, with_expression

from app.models import MAX_COMMENT_DEPTH, Comment, NotificationType, Post
from app.schemas.comment import CommentListParams
from app.services.notifications import notify


class InvalidParentError(Exception):
    pass


_Reply = aliased(Comment)


def _with_details(query: Select) -> Select:
    replies_count = (
        select(func.count())
        .where(_Reply.parent_id == Comment.id)
        .correlate(Comment)
        .scalar_subquery()
    )
    return query.options(
        joinedload(Comment.author),
        with_expression(Comment.replies_count, replies_count),
    ).execution_options(populate_existing=True)


async def _lock(db: AsyncSession, comment_id: int, *, shared: bool = False) -> Comment | None:
    return await db.scalar(
        select(Comment)
        .where(Comment.id == comment_id)
        .with_for_update(read=shared)
        .execution_options(populate_existing=True)
    )


async def get_comment(db: AsyncSession, comment_id: int) -> Comment | None:
    return await db.scalar(
        _with_details(select(Comment).where(Comment.id == comment_id)).options(
            joinedload(Comment.post)
        )
    )


async def _list(
    db: AsyncSession, condition: ColumnElement[bool], params: CommentListParams
) -> tuple[list[Comment], int]:
    total = await db.scalar(select(func.count()).where(condition))

    if params.order == "desc":
        order_by = (Comment.created_at.desc(), Comment.id.desc())
    else:
        order_by = (Comment.created_at.asc(), Comment.id.asc())

    result = await db.scalars(
        _with_details(select(Comment).where(condition))
        .order_by(*order_by)
        .limit(params.limit)
        .offset(params.offset)
    )
    return list(result.all()), total


async def list_root_comments(
    db: AsyncSession, post_id: int, params: CommentListParams
) -> tuple[list[Comment], int]:
    return await _list(db, (Comment.post_id == post_id) & Comment.parent_id.is_(None), params)


async def list_replies(
    db: AsyncSession, parent_id: int, params: CommentListParams
) -> tuple[list[Comment], int]:
    return await _list(db, Comment.parent_id == parent_id, params)


async def create_comment(
    db: AsyncSession, *, post: Post, author_id: int, text: str, parent_id: int | None
) -> Comment:
    depth = 1
    parent = None
    if parent_id is not None:
        parent = await _lock(db, parent_id, shared=True)
        if parent is None or parent.post_id != post.id:
            raise InvalidParentError("Родительский комментарий не найден в этой публикации")
        if parent.is_deleted:
            raise InvalidParentError("Нельзя ответить на удалённый комментарий")
        if parent.depth >= MAX_COMMENT_DEPTH:
            raise InvalidParentError(
                f"Достигнута максимальная глубина вложенности ({MAX_COMMENT_DEPTH})"
            )
        depth = parent.depth + 1

    comment = Comment(
        post_id=post.id, author_id=author_id, text=text, parent_id=parent_id, depth=depth
    )
    db.add(comment)
    await db.flush()

    if parent is None:
        await notify(
            db,
            type=NotificationType.POST_COMMENT,
            recipient_id=post.author_id,
            actor_id=author_id,
            post_id=post.id,
            comment_id=comment.id,
        )
    else:
        await notify(
            db,
            type=NotificationType.COMMENT_REPLY,
            recipient_id=parent.author_id,
            actor_id=author_id,
            post_id=post.id,
            comment_id=comment.id,
        )
    return comment


async def _has_replies(db: AsyncSession, comment_id: int) -> bool:
    return await db.scalar(select(exists().where(Comment.parent_id == comment_id)))


async def delete_comment(db: AsyncSession, comment_id: int) -> None:
    comment = await _lock(db, comment_id)
    if comment is None or comment.is_deleted:
        return

    while comment is not None:
        if await _has_replies(db, comment.id):
            if not comment.is_deleted:
                comment.text = None
                comment.deleted_at = func.now()
            return

        parent_id = comment.parent_id
        await db.delete(comment)
        await db.flush()
        if parent_id is None:
            return
        parent = await _lock(db, parent_id)
        comment = parent if parent is not None and parent.is_deleted else None
