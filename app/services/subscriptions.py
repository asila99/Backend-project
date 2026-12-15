from sqlalchemy import Row, delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import InstrumentedAttribute, Session

from app.models import NotificationType, User, UserSubscription
from app.schemas.pagination import PageParams
from app.services.notifications import notify


def subscribe(db: Session, subscriber_id: int, target_id: int) -> None:
    created = db.scalar(
        insert(UserSubscription)
        .values(subscriber_id=subscriber_id, target_id=target_id)
        .on_conflict_do_nothing(index_elements=["subscriber_id", "target_id"])
        .returning(UserSubscription.subscriber_id)
    )
    if created is not None:
        notify(
            db,
            type=NotificationType.NEW_SUBSCRIBER,
            recipient_id=target_id,
            actor_id=subscriber_id,
        )


def unsubscribe(db: Session, subscriber_id: int, target_id: int) -> None:
    db.execute(
        delete(UserSubscription).where(
            UserSubscription.subscriber_id == subscriber_id,
            UserSubscription.target_id == target_id,
        )
    )


def _list_users(
    db: Session,
    *,
    owner_column: InstrumentedAttribute[int],
    listed_column: InstrumentedAttribute[int],
    user_id: int,
    params: PageParams,
) -> tuple[list[Row], int]:
    total = db.scalar(select(func.count()).where(owner_column == user_id))

    if params.order == "desc":
        order_by = (UserSubscription.created_at.desc(), User.id.desc())
    else:
        order_by = (UserSubscription.created_at.asc(), User.id.asc())

    items = db.execute(
        select(
            User.id,
            User.first_name,
            User.last_name,
            UserSubscription.created_at.label("subscribed_at"),
        )
        .join(UserSubscription, listed_column == User.id)
        .where(owner_column == user_id)
        .order_by(*order_by)
        .limit(params.limit)
        .offset(params.offset)
    ).all()
    return list(items), total


def list_subscribers(db: Session, user_id: int, params: PageParams) -> tuple[list[Row], int]:
    return _list_users(
        db,
        owner_column=UserSubscription.target_id,
        listed_column=UserSubscription.subscriber_id,
        user_id=user_id,
        params=params,
    )


def list_subscriptions(db: Session, user_id: int, params: PageParams) -> tuple[list[Row], int]:
    return _list_users(
        db,
        owner_column=UserSubscription.subscriber_id,
        listed_column=UserSubscription.target_id,
        user_id=user_id,
        params=params,
    )
