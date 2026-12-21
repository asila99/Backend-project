from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    first_name: str | None
    last_name: str | None
    created_at: datetime
    confirmed_at: datetime | None


class UserPublicRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str | None
    last_name: str | None
    created_at: datetime
    subscribers_count: int
    subscriptions_count: int
    public_posts_count: int
    is_subscribed: bool | None = Field(
        default=None, description="Подписан ли текущий пользователь; null для гостя и своего профиля"
    )


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
