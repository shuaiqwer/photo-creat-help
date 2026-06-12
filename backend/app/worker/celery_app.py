from celery import Celery

from app.core.config import settings


celery = Celery(
	"image-worker",
	broker=settings.redis_url,
	backend=settings.redis_url,
	include=["app.worker.tasks"],
)
celery.conf.task_acks_late = True
celery.conf.worker_prefetch_multiplier = 1
celery.conf.worker_concurrency = settings.celery_concurrency
celery.conf.worker_pool = settings.celery_pool
