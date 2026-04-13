from rest_framework import serializers
from .models import Job, JobAISettings


class JobAISettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = JobAISettings
        exclude = ("job",)


class JobSerializer(serializers.ModelSerializer):
    ai_settings = JobAISettingsSerializer(read_only=True)
    candidates_count = serializers.SerializerMethodField()

    class Meta:
        model = Job
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "created_by")

    def get_candidates_count(self, obj):
        return 0  # Will be populated from candidates app

    def create(self, validated_data):
        user = self.context["request"].user
        validated_data["created_by"] = user.id
        job = super().create(validated_data)
        # Auto-create AI settings with skills pre-filled
        JobAISettings.objects.create(
            job=job,
            required_skills=job.skills,
        )
        return job


class JobListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Job
        fields = ("id", "title", "department", "location", "job_type", "experience_level",
                  "status", "openings", "skills", "deadline", "created_at")
