from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from datetime import timedelta
from core.responses import success_response, error_response
from .models import Interview, InterviewPanel
from .serializers import InterviewSerializer


class InterviewViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    filterset_fields = ["status", "interview_type", "candidate_id", "job_id"]
    search_fields = ["title"]
    ordering_fields = ["scheduled_at", "created_at"]
    ordering = ["scheduled_at"]

    def get_queryset(self):
        return Interview.objects.filter(scheduled_by=self.request.user.id).prefetch_related("panel")

    def get_serializer_class(self):
        return InterviewSerializer

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(InterviewSerializer(page, many=True).data)
        return success_response(InterviewSerializer(qs, many=True).data)

    def retrieve(self, request, *args, **kwargs):
        return success_response(InterviewSerializer(self.get_object()).data)

    def create(self, request, *args, **kwargs):
        s = InterviewSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        interview = s.save()
        return success_response(InterviewSerializer(interview).data, status_code=201)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        interview = self.get_object()
        was_scheduled = interview.status == "scheduled"
        s = InterviewSerializer(interview, data=request.data, partial=partial, context={"request": request})
        s.is_valid(raise_exception=True)
        updated = s.save()
        if was_scheduled and "scheduled_at" in request.data:
            updated.status = "rescheduled"
            updated.save(update_fields=["status"])
        return success_response(InterviewSerializer(updated).data)

    def destroy(self, request, *args, **kwargs):
        interview = self.get_object()
        interview.status = "cancelled"
        interview.save(update_fields=["status"])
        return success_response(message="Interview cancelled.")

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        interview = self.get_object()
        interview.status = "confirmed"
        interview.save(update_fields=["status"])
        return success_response(InterviewSerializer(interview).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        interview = self.get_object()
        interview.status = "completed"
        interview.save(update_fields=["status"])
        # Update candidate status
        try:
            from apps.candidates.models import Candidate
            Candidate.objects.filter(id=interview.candidate_id).update(status="interview_done")
        except Exception:
            pass
        return success_response(InterviewSerializer(interview).data)

    @action(detail=False, methods=["get"])
    def upcoming(self, request):
        now = timezone.now()
        qs = self.get_queryset().filter(
            scheduled_at__gte=now,
            scheduled_at__lte=now + timedelta(days=7),
            status__in=["scheduled", "confirmed"]
        )
        return success_response(InterviewSerializer(qs, many=True).data)
