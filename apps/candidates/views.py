from rest_framework import viewsets, generics
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Avg, Count
from core.responses import success_response, error_response
from .models import Candidate, ATSScoreDetail
from .serializers import CandidateSerializer, CandidateListSerializer
from .tasks import score_candidate_task


class CandidateViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ["status", "call_status", "job_id"]
    search_fields = ["full_name", "email", "location"]
    ordering_fields = ["created_at", "ats_score", "full_name"]
    ordering = ["-created_at"]
    http_method_names = ["get", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return Candidate.objects.select_related("score_detail")

    def get_serializer_class(self):
        if self.action == "list":
            return CandidateListSerializer
        return CandidateSerializer

    def list(self, request, *args, **kwargs):
        qs = self.filter_queryset(self.get_queryset())
        # Filter by score range
        score_min = request.query_params.get("score_min")
        score_max = request.query_params.get("score_max")
        if score_min:
            qs = qs.filter(ats_score__gte=int(score_min))
        if score_max:
            qs = qs.filter(ats_score__lte=int(score_max))
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(CandidateListSerializer(page, many=True).data)
        return success_response(CandidateListSerializer(qs, many=True).data)

    def retrieve(self, request, *args, **kwargs):
        return success_response(CandidateSerializer(self.get_object()).data)

    def partial_update(self, request, *args, **kwargs):
        candidate = self.get_object()
        allowed = {"status", "call_status"}
        data = {k: v for k, v in request.data.items() if k in allowed}
        serializer = CandidateSerializer(candidate, data=data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(CandidateSerializer(candidate).data)

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="Candidate deleted.")

    @action(detail=False, methods=["get"], url_path="stats/(?P<job_id>[^/.]+)")
    def stats(self, request, job_id=None):
        qs = Candidate.objects.filter(job_id=job_id)
        avg = qs.aggregate(avg=Avg("ats_score"))["avg"]
        dist = {}
        for label, lo, hi in [("0-30", 0, 30), ("31-50", 31, 50),
                                ("51-70", 51, 70), ("71-85", 71, 85), ("86-100", 86, 100)]:
            dist[label] = qs.filter(ats_score__gte=lo, ats_score__lte=hi).count()
        return success_response({
            "total": qs.count(),
            "shortlisted": qs.filter(status="shortlisted").count(),
            "rejected": qs.filter(status="rejected").count(),
            "avg_score": round(avg, 1) if avg else None,
            "score_distribution": dist,
        })


class AnalyzeCandidateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, candidate_id):
        try:
            candidate = Candidate.objects.get(id=candidate_id)
        except Candidate.DoesNotExist:
            return error_response("Candidate not found.", status_code=404)
        score_candidate_task.delay(str(candidate.id))
        return success_response(message="Scoring task queued.")


class BulkAnalyzeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, job_id):
        candidates = Candidate.objects.filter(job_id=job_id, ats_score__isnull=True)
        count = candidates.count()
        for c in candidates:
            score_candidate_task.delay(str(c.id))
        return success_response({"queued": count}, message=f"{count} candidates queued for scoring.")
