from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas.pagination import PageParams
from app.schemas.post import PostList
from app.services.posts import list_feed

router = APIRouter(prefix="/feed", tags=["feed"])


@router.get("", response_model=PostList)
async def get_feed(
    params: Annotated[PageParams, Query()],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items, total = await list_feed(db, params, user_id=current_user.id)
    return PostList(items=items, total=total, limit=params.limit, offset=params.offset)
