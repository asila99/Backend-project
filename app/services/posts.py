from sqlalchemy import Select, delete, func, null, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload, with_expression

from app.models import (
    Comment,
    NotificationType,
    Post,
    PostReaction,
    ReactionType,
    UserSubscription,
)
from app.schemas.pagination import PageParams
from app.services.notifications import notify
from app.schemas.post import PostListParams


def _reactions_count(reaction_type: ReactionType):
    return (
        select(func.count())
        .where(PostReaction.post_id == Post.id, PostReaction.type == reaction_type)
        .correlate(Post)
        .scalar_subquery()
    )


def _comments_count():
    return (
        select(func.count())
        .where(Comment.post_id == Post.id, Comment.deleted_at.is_(None))
        .correlate(Post)
        .scalar_subquery()
    )


def can_view(post: Post, user_id: int | None) -> bool:
    return post.is_public or post.author_id == user_id


def _with_stats(query: Select, user_id: int | None) -> Select:
    if user_id is None:
        my_reaction = null()
    else:
        my_reaction = (
            select(PostReaction.type)
            .where(PostReaction.post_id == Post.id, PostReaction.user_id == user_id)
            .correlate(Post)
            .scalar_subquery()
        )

    return query.options(
        joinedload(Post.author),
        with_expression(Post.likes_count, _reactions_count(ReactionType.LIKE)),
        with_expression(Post.dislikes_count, _reactions_count(ReactionType.DISLIKE)),
        with_expression(Post.my_reaction, my_reaction),
        with_expression(Post.comments_count, _comments_count()),
    ).execution_options(populate_existing=True)


async def get_post_with_stats(db: AsyncSession, post_id: int, user_id: int | None) -> Post | None:
    return await db.scalar(_with_stats(select(Post).where(Post.id == post_id), user_id))


async def _paginate(
    db: AsyncSession, query: Select, params: PageParams, user_id: int | None
) -> tuple[list[Post], int]:
    total = await db.scalar(select(func.count()).select_from(query.subquery()))

    if params.order == "desc":
        order_by = (Post.created_at.desc(), Post.id.desc())
    else:
        order_by = (Post.created_at.asc(), Post.id.asc())

    result = await db.scalars(
        _with_stats(query, user_id)
        .order_by(*order_by)
        .limit(params.limit)
        .offset(params.offset)
    )
    return list(result.all()), total


async def list_posts(
    db: AsyncSession, params: PostListParams, *, only_public: bool, user_id: int | None
) -> tuple[list[Post], int]:
    query: Select = select(Post)
    if only_public:
        query = query.where(Post.is_public)
    if params.author_id is not None:
        query = query.where(Post.author_id == params.author_id)
    if params.search:
        query = query.where(Post.title.icontains(params.search, autoescape=True))
    return await _paginate(db, query, params, user_id)


async def list_feed(db: AsyncSession, params: PageParams, *, user_id: int) -> tuple[list[Post], int]:
    target_ids = select(UserSubscription.target_id).where(
        UserSubscription.subscriber_id == user_id
    )
    query = select(Post).where(Post.is_public, Post.author_id.in_(target_ids))
    return await _paginate(db, query, params, user_id)


async def set_reaction(db: AsyncSession, post: Post, user_id: int, reaction_type: ReactionType) -> None:
    stmt = insert(PostReaction).values(post_id=post.id, user_id=user_id, type=reaction_type)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_post_reactions_user_post",
        set_={"type": stmt.excluded.type, "updated_at": func.now()},
        where=PostReaction.type != stmt.excluded.type,
    ).returning(PostReaction.type)
    if await db.scalar(stmt) == ReactionType.LIKE:
        await notify(
            db,
            type=NotificationType.POST_LIKE,
            recipient_id=post.author_id,
            actor_id=user_id,
            post_id=post.id,
        )


async def remove_reaction(db: AsyncSession, post_id: int, user_id: int) -> None:
    await db.execute(
        delete(PostReaction).where(
            PostReaction.post_id == post_id, PostReaction.user_id == user_id
        )
    )
