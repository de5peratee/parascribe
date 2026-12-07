from celery import Celery
from celery.signals import worker_process_init

from ..config import settings
from ..db import init_db

celery_app = Celery(
    "parascribe",
    broker=settings.redis_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_track_started=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_always_eager=settings.tasks_eager,
    broker_connection_retry_on_startup=True,
)


@worker_process_init.connect
def initialize_worker(**_kwargs) -> None:
    init_db()
