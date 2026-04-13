from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/',        include('apps.accounts.urls')),
    path('api/jobs/',        include('apps.jobs.urls')),
    path('api/resumes/',     include('apps.resumes.urls')),
    path('api/candidates/',  include('apps.candidates.urls')),
    path('api/calls/',       include('apps.calls.urls')),
    path('api/email/',       include('apps.emails.urls')),
    path('api/interviews/',  include('apps.interviews.urls')),
    path('api/notify/',      include('apps.notifications.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT) \
  + static(settings.UPLOAD_URL, document_root=settings.UPLOAD_ROOT)
