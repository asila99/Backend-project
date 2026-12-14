from typing import Literal

from pydantic import BaseModel, Field


class PageParams(BaseModel):
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)
    order: Literal["desc", "asc"] = Field(default="desc", description="Сортировка по дате создания")
