from django.urls import path
from .views import (
    NotificationListView, MarkReadView, MarkAllReadView,
    UnreadCountView, NotificationPreferencesView
)

urlpatterns = [
    path("",                    NotificationListView.as_view(),       name="notification-list"),
    path("<uuid:pk>/read/",     MarkReadView.as_view(),               name="notification-read"),
    path("read-all/",           MarkAllReadView.as_view(),            name="notification-read-all"),
    path("unread-count/",       UnreadCountView.as_view(),            name="notification-unread"),
    path("preferences/",        NotificationPreferencesView.as_view(),name="notification-prefs"),
]
