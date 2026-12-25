from sqlalchemy import Boolean, Row, func, null, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Post, User, UserSubscription


async def get_public_profile(db: AsyncSession, user_id: int, viewer_id: int | None = None) -> Row | None:
    subscribers_count = (
        select(func.count())
        .where(UserSubscription.target_id == User.id)
        .correlate(User)
        .scalar_subquery()
    )
    subscriptions_count = (
        select(func.count())
        .where(UserSubscription.subscriber_id == User.id)
        .correlate(User)
        .scalar_subquery()
    )
    public_posts_count = (
        select(func.count())
        .where(Post.author_id == User.id, Post.is_public)
        .correlate(User)
        .scalar_subquery()
    )
    if viewer_id is None or viewer_id == user_id:
        is_subscribed = null().cast(Boolean)
    else:
        is_subscribed = (
            select(UserSubscription.subscriber_id)
            .where(
                UserSubscription.subscriber_id == viewer_id,
                UserSubscription.target_id == User.id,
            )
            .correlate(User)
            .exists()
        )
    result = await db.execute(
        select(
            User.id,
            User.first_name,
            User.last_name,
            User.created_at,
            subscribers_count.label("subscribers_count"),
            subscriptions_count.label("subscriptions_count"),
            public_posts_count.label("public_posts_count"),
            is_subscribed.label("is_subscribed"),
        ).where(User.id == user_id)
    )
    return result.one_or_none()
