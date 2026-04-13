from django.urls import path
from .views import (
    CallAgentListCreateView, CallAgentDetailView,
    InitiateCallView, CallListView, CallDetailView, VapiWebhookView
)

urlpatterns = [
    path("agents/",           CallAgentListCreateView.as_view(), name="agent-list"),
    path("agents/<uuid:pk>/", CallAgentDetailView.as_view(),     name="agent-detail"),
    path("initiate/",         InitiateCallView.as_view(),        name="call-initiate"),
    path("",                  CallListView.as_view(),             name="call-list"),
    path("<uuid:pk>/",        CallDetailView.as_view(),           name="call-detail"),
    path("webhook/vapi/",     VapiWebhookView.as_view(),          name="vapi-webhook"),
]
