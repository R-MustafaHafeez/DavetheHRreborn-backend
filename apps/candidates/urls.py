from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CandidateViewSet, AnalyzeCandidateView, BulkAnalyzeView

router = DefaultRouter()
router.register(r"", CandidateViewSet, basename="candidate")

urlpatterns = [
    path("", include(router.urls)),
    path("analyze/<uuid:candidate_id>/", AnalyzeCandidateView.as_view(), name="candidate-analyze"),
    path("analyze-all/<uuid:job_id>/",   BulkAnalyzeView.as_view(),       name="candidate-analyze-all"),
]
