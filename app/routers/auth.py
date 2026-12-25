from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from kombu.exceptions import OperationalError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_db
from app.models import User
from app.schemas.auth import (
    GetOtpRequest,
    MessageResponse,
    TokenResponse,
    ValidateOtpRequest,
)
from app.services.jwt import create_access_token
from app.services.otp import check_otp, generate_otp, save_otp
from app.tasks import send_otp_email_task

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/get_otp", response_model=MessageResponse)
async def get_otp(data: GetOtpRequest, db: AsyncSession = Depends(get_db)):
    email = data.email.lower()

    user = await db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email)
        db.add(user)
        await db.commit()

    otp = generate_otp()
    await save_otp(email, otp)
    try:
        await run_in_threadpool(
            send_otp_email_task.apply_async,
            args=[email, otp],
            argsrepr=repr([email, "******"]),
            expires=settings.otp_ttl_minutes * 60,
        )
    except OperationalError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Не удалось отправить письмо, попробуйте позже",
        )

    return MessageResponse(detail="Код отправлен на почту")


@router.post("/validate_otp", response_model=TokenResponse)
async def validate_otp(data: ValidateOtpRequest, db: AsyncSession = Depends(get_db)):
    email = data.email.lower()

    user = await db.scalar(select(User).where(User.email == email))
    if user is None or not await check_otp(email, data.otp):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный или просроченный код",
        )

    if user.confirmed_at is None:
        user.confirmed_at = datetime.now(timezone.utc)
        await db.commit()

    return TokenResponse(access_token=create_access_token(user.id))
