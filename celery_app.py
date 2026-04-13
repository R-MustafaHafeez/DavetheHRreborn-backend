import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hr_backend.settings')

app = Celery('hr_backend')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks([
    'apps.resumes',
    'apps.candidates',
    'apps.calls',
    'apps.emails',
])
