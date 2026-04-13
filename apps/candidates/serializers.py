from rest_framework import serializers
from .models import Candidate, ATSScoreDetail


class ATSScoreDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = ATSScoreDetail
        exclude = ("candidate",)


class CandidateSerializer(serializers.ModelSerializer):
    score_detail = ATSScoreDetailSerializer(read_only=True)

    class Meta:
        model = Candidate
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "ats_score")


class CandidateListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Candidate
        fields = ("id", "full_name", "email", "phone", "skills", "experience_years",
                  "status", "ats_score", "call_status", "created_at")
