import logging

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator, metrics

from app.config import settings
from app.metrics import track_process_usage
from app.middleware import ConcurrencyLimitMiddleware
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

app.add_middleware(
    ConcurrencyLimitMiddleware,
    limit=settings.db_pool_size,
    excluded_paths=frozenset({"/metrics"}),
)

Instrumentator(
    excluded_handlers=["/metrics"],
    should_instrument_requests_inprogress=True,
    inprogress_labels=True,
).add(
    metrics.default(
        latency_lowr_buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
    ),
    track_process_usage,
).instrument(app).expose(app, include_in_schema=False)


@app.get("/")
def root():
    return {"status": "ok"}
