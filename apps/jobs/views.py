from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Count
from core.responses import success_response, error_response, created_response
from .models import Job, JobAISettings
from .serializers import JobSerializer, JobListSerializer, JobAISettingsSerializer
from .filters import JobFilter


class JobViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = JobFilter
    search_fields = ["title", "department", "location"]
    ordering_fields = ["created_at", "title", "status"]
    ordering = ["-created_at"]

    def get_queryset(self):
        return Job.objects.filter(created_by=self.request.user.id).select_related("ai_settings")

    def get_serializer_class(self):
        if self.action == "list":
            return JobListSerializer
        return JobSerializer

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(JobListSerializer(page, many=True).data)
        return success_response(JobListSerializer(qs, many=True).data)

    def retrieve(self, request, *args, **kwargs):
        job = self.get_object()
        return success_response(JobSerializer(job).data)

    def create(self, request, *args, **kwargs):
        serializer = JobSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        job = serializer.save()
        return created_response(JobSerializer(job).data)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        job = self.get_object()
        serializer = JobSerializer(job, data=request.data, partial=partial, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(JobSerializer(job).data)

    def destroy(self, request, *args, **kwargs):
        job = self.get_object()
        job.status = "closed"
        job.save()
        return success_response(message="Job closed successfully.")

    @action(detail=False, methods=["get"])
    def stats(self, request):
        qs = Job.objects.filter(created_by=request.user.id)
        return success_response({
            "total": qs.count(),
            "active": qs.filter(status="active").count(),
            "draft": qs.filter(status="draft").count(),
            "paused": qs.filter(status="paused").count(),
            "closed": qs.filter(status="closed").count(),
            "total_openings": sum(j.openings for j in qs.filter(status="active")),
        })

    @action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        job = self.get_object()
        job.pk = None
        job.id = None
        job.title = f"{job.title} (Copy)"
        job.status = "draft"
        job.save()
        return created_response(JobSerializer(job).data)

    @action(detail=True, methods=["get", "patch"], url_path="ai-settings")
    def ai_settings(self, request, pk=None):
        job = self.get_object()
        settings_obj, _ = JobAISettings.objects.get_or_create(job=job)
        if request.method == "GET":
            return success_response(JobAISettingsSerializer(settings_obj).data)
        serializer = JobAISettingsSerializer(settings_obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data)
