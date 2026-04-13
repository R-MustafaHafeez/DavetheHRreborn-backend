# Ensure the Celery app is always imported when Django starts
# so that shared_task uses this app and picks up CELERY_BROKER_URL.
from celery_app import app as celery_app  # noqa: F401

__all__ = ('celery_app',)
