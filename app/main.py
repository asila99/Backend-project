import logging

from fastapi import FastAPI

from app.config import settings
from app.routers import auth, comments, feed, notifications, posts, subscriptions, users

logger = logging.getLogger("uvicorn.error")

if settings.test_mode:
    logger.warning("TEST_MODE включён: письма не отправляются, OTP-коды пишутся в лог")
if settings.default_otp_code:
    logger.warning("DEFAULT_OTP_CODE задан: все OTP-коды одинаковые, не используйте это в продакшене")

app = FastAPI()
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(subscriptions.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(feed.router)
app.include_router(notifications.router)


@app.get("/")
def root():
    return {"status": "ok"}
