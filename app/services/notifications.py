import logging

from fastapi.concurrency import run_in_threadpool
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models import Notification, NotificationType
from app.schemas.notification import NotificationListParams
from app.tasks import send_notification_email_task

logger = logging.getLogger(__name__)

_PENDING_EMAILS = "pending_notification_emails"


async def notify(
    db: AsyncSession,
    *,
    type: NotificationType,
    recipient_id: int,
    actor_id: int,
    post_id: int | None = None,
    comment_id: int | None = None,
) -> None:
    if recipient_id == actor_id:
        return
    notification_id = await db.scalar(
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


def _enqueue_emails(notification_ids: list[int]) -> None:
    for notification_id in notification_ids:
        try:
            send_notification_email_task.delay(notification_id)
        except Exception:
            logger.exception("Не удалось поставить письмо об уведомлении %s в очередь", notification_id)


async def commit_and_send_emails(db: AsyncSession) -> None:
    await db.commit()
    notification_ids = db.info.pop(_PENDING_EMAILS, [])
    if notification_ids:
        await run_in_threadpool(_enqueue_emails, notification_ids)


async def list_notifications(
    db: AsyncSession, user_id: int, params: NotificationListParams
) -> tuple[list[Notification], int]:
    condition = Notification.recipient_id == user_id
    if params.unread_only:
        condition &= Notification.read_at.is_(None)

    total = await db.scalar(select(func.count()).where(condition))

    if params.order == "desc":
        order_by = (Notification.created_at.desc(), Notification.id.desc())
    else:
        order_by = (Notification.created_at.asc(), Notification.id.asc())

    result = await db.scalars(
        select(Notification)
        .where(condition)
        .options(joinedload(Notification.actor))
        .order_by(*order_by)
        .limit(params.limit)
        .offset(params.offset)
    )
    return list(result.all()), total


async def count_unread(db: AsyncSession, user_id: int) -> int:
    return await db.scalar(
        select(func.count()).where(
            Notification.recipient_id == user_id, Notification.read_at.is_(None)
        )
    )


async def mark_read(db: AsyncSession, user_id: int, notification_id: int) -> bool:
    notification = await db.scalar(
        select(Notification).where(
            Notification.id == notification_id, Notification.recipient_id == user_id
        )
    )
    if notification is None:
        return False
    if notification.read_at is None:
        notification.read_at = func.now()
    return True


async def mark_all_read(db: AsyncSession, user_id: int) -> None:
    await db.execute(
        update(Notification)
        .where(Notification.recipient_id == user_id, Notification.read_at.is_(None))
        .values(read_at=func.now())
    )
