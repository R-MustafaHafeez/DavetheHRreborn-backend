from django.urls import path
from .views import (
    ResumeUploadView, BulkResumeUploadView,
    ResumeListView, ResumeDetailView, ResumeDownloadView,
    ResumeProgressView,
)

urlpatterns = [
    path("upload/",              ResumeUploadView.as_view(),      name="resume-upload"),
    path("bulk-upload/",         BulkResumeUploadView.as_view(),  name="resume-bulk-upload"),
    path("",                     ResumeListView.as_view(),         name="resume-list"),
    path("<uuid:pk>/",           ResumeDetailView.as_view(),       name="resume-detail"),
    path("<uuid:pk>/download/",  ResumeDownloadView.as_view(),     name="resume-download"),
    path("<uuid:pk>/progress/",  ResumeProgressView.as_view(),     name="resume-progress"),
]
