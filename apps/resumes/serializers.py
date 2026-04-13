from rest_framework import serializers
from .models import Resume, ParsedResume


class ParsedResumeSerializer(serializers.ModelSerializer):
    """Nested serializer — raw_response is intentionally excluded from the API."""
    class Meta:
        model  = ParsedResume
        fields = (
            "id", "full_name", "email", "phone",
            "experience_years", "parsed_data", "parsed_at",
        )


class ResumeSerializer(serializers.ModelSerializer):
    """Full resume record with nested parsed data — used for detail & upload response."""
    parsed = ParsedResumeSerializer(read_only=True)

    class Meta:
        model  = Resume
        fields = (
            "id", "job_id", "uploaded_by",
            "file_name", "file_url", "file_size", "mime_type",
            "parse_status", "parse_error", "parse_progress", "parse_step",
            "created_at", "updated_at",
            "parsed",
        )
        read_only_fields = (
            "id", "uploaded_by", "file_url", "s3_key",
            "parse_status", "parse_error", "parse_progress", "parse_step",
            "created_at", "updated_at",
        )


class ResumeListSerializer(serializers.ModelSerializer):
    """Lightweight list serializer — file_url included so the frontend can build download links."""
    parsed = ParsedResumeSerializer(read_only=True)

    class Meta:
        model  = Resume
        fields = (
            "id", "job_id",
            "file_name", "file_url", "file_size", "mime_type",
            "parse_status", "parse_error", "parse_progress", "parse_step",
            "created_at", "updated_at",
            "parsed",
        )


class ResumeProgressSerializer(serializers.ModelSerializer):
    """Minimal payload for the polling endpoint — keep it tiny."""
    class Meta:
        model  = Resume
        fields = ("id", "parse_status", "parse_progress", "parse_step", "parse_error")
