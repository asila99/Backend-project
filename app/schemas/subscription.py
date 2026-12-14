from datetime import datetime

from pydantic import BaseModel

from app.schemas.post import AuthorRead


class SubscriptionUserRead(AuthorRead):
    subscribed_at: datetime


class SubscriptionUserList(BaseModel):
    items: list[SubscriptionUserRead]
    total: int
    limit: int
    offset: int
