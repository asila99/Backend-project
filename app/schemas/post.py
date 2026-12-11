from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.post_reaction import ReactionType


class AuthorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str | None
    last_name: str | None


class PostRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    text: str
    is_public: bool
    created_at: datetime
    updated_at: datetime
    author: AuthorRead
    likes_count: int
    dislikes_count: int
    my_reaction: ReactionType | None
    comments_count: int


class PostList(BaseModel):
    items: list[PostRead]
    total: int
    limit: int
    offset: int


class PostCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=1)
    is_public: bool = True


class PostUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    text: str | None = Field(default=None, min_length=1)
    is_public: bool | None = None

    @field_validator("title", "text", "is_public")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("Поле не может быть null")
        return value


class PostListParams(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    search: str | None = Field(default=None, min_length=1, description="Поиск по заголовку")
    author_id: int | None = None
    order: Literal["desc", "asc"] = Field(default="desc", description="Сортировка по дате создания")


class ReactionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: ReactionType
