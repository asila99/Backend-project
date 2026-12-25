from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.celery_app import celery_app
from app.db import WorkerSessionLocal
from app.models import Notification, Post
from app.services.email import TemporaryEmailError, send_notification_email, send_otp_email

EMAIL_RETRY = {
    "autoretry_for": (TemporaryEmailError,),
    "max_retries": 5,
    "retry_backoff": 2,
    "retry_backoff_max": 120,
    "retry_jitter": True,
}


@celery_app.task(**EMAIL_RETRY)
def send_otp_email_task(email: str, otp: str) -> None:
    send_otp_email(email, otp)


@celery_app.task(**EMAIL_RETRY)
def send_notification_email_task(notification_id: int) -> None:
    with WorkerSessionLocal() as db:
        notification = db.scalar(
            select(Notification)
            .where(Notification.id == notification_id)
            .options(joinedload(Notification.actor), joinedload(Notification.recipient))
        )
        if notification is None or notification.recipient.confirmed_at is None:
            return
        actor = notification.actor
        actor_name = " ".join(filter(None, [actor.first_name, actor.last_name])) or f"Пользователь #{actor.id}"
        post_title = db.scalar(select(Post.title).where(Post.id == notification.post_id))
        email = notification.recipient.email
        notification_type = notification.type.value

    send_notification_email(email, notification_type, actor_name, post_title)
