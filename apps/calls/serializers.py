from rest_framework import serializers
from .models import CallAgent, ScreeningCall


class CallAgentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CallAgent
        fields = "__all__"
        read_only_fields = ("id", "created_at", "updated_at", "user_id")

    def create(self, validated_data):
        validated_data["user_id"] = self.context["request"].user.id
        return super().create(validated_data)


class ScreeningCallSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScreeningCall
        fields = "__all__"
        read_only_fields = ("id", "vapi_call_id", "status", "started_at", "ended_at",
                            "duration_seconds", "transcript", "analysis_status",
                            "analysis_result", "recording_url", "created_at")
