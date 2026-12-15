import logging

from sqlalchemy import event, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, joinedload

from app.db import SessionLocal
from app.models import Notification, NotificationType
from app.schemas.notification import NotificationListParams
from app.tasks import send_notification_email_task

logger = logging.getLogger(__name__)

_PENDING_EMAILS = "pending_notification_emails"


def notify(
    db: Session,
    *,
    type: NotificationType,
    recipient_id: int,
    actor_id: int,
    post_id: int | None = None,
    comment_id: int | None = None,
) -> None:
    if recipient_id == actor_id:
        return
    notification_id = db.scalar(
        insert(Notification)
        .values(
            type=type,
            recipient_id=recipient_id,
            actor_id=actor_id,
            post_id=post_id,
            comment_id=comment_id,
        )
        .on_conflict_do_nothing()
        .returning(Notification.id)
    )
    if notification_id is not None:
        db.info.setdefault(_PENDING_EMAILS, []).append(notification_id)


@event.listens_for(SessionLocal, "after_commit")
def _enqueue_emails(session: Session) -> None:
    for notification_id in session.info.pop(_PENDING_EMAILS, []):
        try:
            send_notification_email_task.delay(notification_id)
        except Exception:
            logger.exception("Не удалось поставить письмо об уведомлении %s в очередь", notification_id)


@event.listens_for(SessionLocal, "after_soft_rollback")
def _drop_pending_emails(session: Session, previous_transaction) -> None:
    session.info.pop(_PENDING_EMAILS, None)


def list_notifications(
    db: Session, user_id: int, params: NotificationListParams
) -> tuple[list[Notification], int]:
    condition = Notification.recipient_id == user_id
    if params.unread_only:
        condition &= Notification.read_at.is_(None)

    total = db.scalar(select(func.count()).where(condition))

    if params.order == "desc":
        order_by = (Notification.created_at.desc(), Notification.id.desc())
    else:
        order_by = (Notification.created_at.asc(), Notification.id.asc())

    items = db.scalars(
        select(Notification)
        .where(condition)
        .options(joinedload(Notification.actor))
        .order_by(*order_by)
        .limit(params.limit)
        .offset(params.offset)
    ).all()
    return list(items), total


def count_unread(db: Session, user_id: int) -> int:
    return db.scalar(
        select(func.count()).where(
            Notification.recipient_id == user_id, Notification.read_at.is_(None)
        )
    )


def mark_read(db: Session, user_id: int, notification_id: int) -> bool:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.recipient_id == user_id
        )
    )
    if notification is None:
        return False
    if notification.read_at is None:
        notification.read_at = func.now()
    return True


def mark_all_read(db: Session, user_id: int) -> None:
    db.execute(
        update(Notification)
        .where(Notification.recipient_id == user_id, Notification.read_at.is_(None))
        .values(read_at=func.now())
    )
