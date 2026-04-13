from rest_framework import serializers
from .models import Interview, InterviewPanel


class InterviewPanelSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewPanel
        exclude = ("interview",)


class InterviewSerializer(serializers.ModelSerializer):
    panel = InterviewPanelSerializer(many=True, required=False)

    class Meta:
        model = Interview
        fields = "__all__"
        read_only_fields = ("id", "scheduled_by", "created_at", "updated_at",
                            "meet_link", "meet_event_id", "reminder_sent")

    def create(self, validated_data):
        panel_data = validated_data.pop("panel", [])
        validated_data["scheduled_by"] = self.context["request"].user.id
        interview = super().create(validated_data)
        for p in panel_data:
            InterviewPanel.objects.create(interview=interview, **p)
        return interview

    def update(self, instance, validated_data):
        panel_data = validated_data.pop("panel", None)
        interview = super().update(instance, validated_data)
        if panel_data is not None:
            interview.panel.all().delete()
            for p in panel_data:
                InterviewPanel.objects.create(interview=interview, **p)
        return interview
