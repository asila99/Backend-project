from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


class TokenExpiredError(Exception):
    pass


class InvalidTokenError(Exception):
    pass


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=settings.jwt_ttl_minutes),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> int:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp"]},
        )
        return int(payload["sub"])
    except jwt.ExpiredSignatureError as e:
        raise TokenExpiredError from e
    except (jwt.InvalidTokenError, ValueError) as e:
        raise InvalidTokenError from e
