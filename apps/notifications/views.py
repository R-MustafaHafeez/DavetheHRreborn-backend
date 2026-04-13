from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from core.responses import success_response, error_response
from .models import Notification, NotificationPreferences
from .serializers import NotificationSerializer, NotificationPreferencesSerializer


class NotificationListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Notification.objects.filter(user_id=self.request.user.id)
        is_read = self.request.query_params.get("is_read")
        ntype = self.request.query_params.get("type")
        if is_read is not None:
            qs = qs.filter(is_read=is_read.lower() == "true")
        if ntype:
            qs = qs.filter(type=ntype)
        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(NotificationSerializer(page, many=True).data)
        return success_response(NotificationSerializer(qs, many=True).data)


class MarkReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            n = Notification.objects.get(id=pk, user_id=request.user.id)
            n.is_read = True
            n.save(update_fields=["is_read"])
            return success_response(message="Marked as read.")
        except Notification.DoesNotExist:
            return error_response("Not found.", status_code=404)


class MarkAllReadView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        count = Notification.objects.filter(user_id=request.user.id, is_read=False).update(is_read=True)
        return success_response({"marked": count})


class UnreadCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        count = Notification.objects.filter(user_id=request.user.id, is_read=False).count()
        return success_response({"count": count})


class NotificationPreferencesView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = NotificationPreferencesSerializer

    def get_object(self):
        prefs, _ = NotificationPreferences.objects.get_or_create(user_id=self.request.user.id)
        return prefs

    def retrieve(self, request, *args, **kwargs):
        return success_response(NotificationPreferencesSerializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        prefs = self.get_object()
        s = NotificationPreferencesSerializer(prefs, data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        return success_response(NotificationPreferencesSerializer(s.save()).data)
