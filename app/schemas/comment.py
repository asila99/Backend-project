from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.post import AuthorRead


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    text: str
    created_at: datetime
    updated_at: datetime
    author: AuthorRead


class CommentList(BaseModel):
    items: list[CommentRead]
    total: int
    limit: int
    offset: int


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=5000)


class CommentUpdate(CommentCreate):
    pass


class CommentListParams(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    order: Literal["asc", "desc"] = Field(default="asc", description="Сортировка по дате создания")
