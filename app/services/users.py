from sqlalchemy import Row, func, select
from sqlalchemy.orm import Session

from app.models import Post, User, UserSubscription


def get_public_profile(db: Session, user_id: int) -> Row | None:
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
    return db.execute(
        select(
            User.id,
            User.first_name,
            User.last_name,
            User.created_at,
            subscribers_count.label("subscribers_count"),
            subscriptions_count.label("subscriptions_count"),
            public_posts_count.label("public_posts_count"),
        ).where(User.id == user_id)
    ).one_or_none()
