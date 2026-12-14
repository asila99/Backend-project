from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.post import AuthorRead


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    parent_id: int | None
    depth: int
    text: str | None
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    author: AuthorRead | None
    replies_count: int

    @model_validator(mode="after")
    def hide_deleted(self):
        if self.is_deleted:
            self.text = None
            self.author = None
        return self


class CommentList(BaseModel):
    items: list[CommentRead]
    total: int
    limit: int
    offset: int


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=5000)
    parent_id: int | None = Field(default=None, description="ID комментария, на который отвечаем")


class CommentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=5000)


class CommentListParams(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    order: Literal["asc", "desc"] = Field(default="asc", description="Сортировка по дате создания")
