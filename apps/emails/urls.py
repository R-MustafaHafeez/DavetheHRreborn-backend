from django.urls import path
from .views import (
    SMTPConfigListCreateView, SMTPConfigDetailView, TestSMTPView,
    EmailTemplateListCreateView, EmailTemplateDetailView,
    SendEmailView, BulkSendEmailView,
    EmailLogListView, EmailLogDetailView,
)

urlpatterns = [
    path("smtp/",                  SMTPConfigListCreateView.as_view(), name="smtp-list"),
    path("smtp/<uuid:pk>/",        SMTPConfigDetailView.as_view(),     name="smtp-detail"),
    path("smtp/<uuid:pk>/test/",   TestSMTPView.as_view(),             name="smtp-test"),
    path("templates/",             EmailTemplateListCreateView.as_view(), name="template-list"),
    path("templates/<uuid:pk>/",   EmailTemplateDetailView.as_view(),     name="template-detail"),
    path("send/",                  SendEmailView.as_view(),             name="email-send"),
    path("send-bulk/",             BulkSendEmailView.as_view(),         name="email-send-bulk"),
    path("logs/",                  EmailLogListView.as_view(),          name="email-logs"),
    path("logs/<uuid:pk>/",        EmailLogDetailView.as_view(),        name="email-log-detail"),
]
