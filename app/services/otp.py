import secrets

from app.config import settings
from app.redis import redis_client

OTP_LENGTH = 6


def _key(email: str) -> str:
    return f"otp:{email}"


def generate_otp() -> str:
    if settings.default_otp_code:
        return settings.default_otp_code
    return "".join(secrets.choice("0123456789") for _ in range(OTP_LENGTH))


async def save_otp(email: str, otp: str) -> None:
    await redis_client.set(_key(email), otp, ex=settings.otp_ttl_minutes * 60)


async def check_otp(email: str, otp: str) -> bool:
    saved = await redis_client.get(_key(email))
    if saved is None or not secrets.compare_digest(saved, otp):
        return False
    await redis_client.delete(_key(email))
    return True
