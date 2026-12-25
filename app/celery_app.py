from celery import Celery
from celery.signals import worker_process_init

from app.config import settings
from app.db import worker_engine

celery_app = Celery("app", broker=settings.celery_broker_url, include=["app.tasks"])
celery_app.conf.update(
    task_ignore_result=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
)


@worker_process_init.connect
def reset_db_pool(**_):
    worker_engine.dispose(close=False)
