from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.dependencies import get_current_user
from app.models import User
from app.schemas.pagination import PageParams
from app.schemas.subscription import SubscriptionUserList
from app.schemas.user import UserPublicRead
from app.services.notifications import commit_and_send_emails
from app.services.subscriptions import (
    list_subscribers,
    list_subscriptions,
    subscribe,
    unsubscribe,
)
from app.services.users import get_public_profile

router = APIRouter(prefix="/users/{user_id}", tags=["subscriptions"])


async def _check_user_exists(db: AsyncSession, user_id: int) -> None:
    if await db.get(User, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")


@router.put("/subscription", response_model=UserPublicRead)
async def subscribe_to_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Нельзя подписаться на самого себя",
        )
    await _check_user_exists(db, user_id)
    await subscribe(db, subscriber_id=current_user.id, target_id=user_id)
    await commit_and_send_emails(db)
    return await get_public_profile(db, user_id, current_user.id)


@router.delete("/subscription", status_code=status.HTTP_204_NO_CONTENT)
async def unsubscribe_from_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_user_exists(db, user_id)
    await unsubscribe(db, subscriber_id=current_user.id, target_id=user_id)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/subscribers", response_model=SubscriptionUserList)
async def get_subscribers(
    user_id: int,
    params: Annotated[PageParams, Query()],
    db: AsyncSession = Depends(get_db),
):
    await _check_user_exists(db, user_id)
    items, total = await list_subscribers(db, user_id, params)
    return SubscriptionUserList(
        items=items, total=total, limit=params.limit, offset=params.offset
    )


@router.get("/subscriptions", response_model=SubscriptionUserList)
async def get_subscriptions(
    user_id: int,
    params: Annotated[PageParams, Query()],
    db: AsyncSession = Depends(get_db),
):
    await _check_user_exists(db, user_id)
    items, total = await list_subscriptions(db, user_id, params)
    return SubscriptionUserList(
        items=items, total=total, limit=params.limit, offset=params.offset
    )
