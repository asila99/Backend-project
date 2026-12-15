from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.notification import NotificationType
from app.schemas.pagination import PageParams
from app.schemas.post import AuthorRead


class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: NotificationType
    actor: AuthorRead
    post_id: int | None
    comment_id: int | None
    is_read: bool
    created_at: datetime


class NotificationList(BaseModel):
    items: list[NotificationRead]
    total: int
    limit: int
    offset: int


class NotificationListParams(PageParams):
    unread_only: bool = False


class UnreadCount(BaseModel):
    unread_count: int
