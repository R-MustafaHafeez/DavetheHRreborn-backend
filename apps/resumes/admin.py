from django.contrib import admin

from .models import ParsedResume, Resume


class ParsedResumeInline(admin.StackedInline):
    model = ParsedResume
    extra = 0
    readonly_fields = ("id", "parsed_at", "raw_response")
    fields = (
        "full_name", "email", "phone", "experience_years",
        "parsed_data", "raw_response", "parsed_at",
    )


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display  = ("file_name", "parse_status", "parse_progress", "job_id", "uploaded_by", "created_at")
    list_filter   = ("parse_status", "mime_type")
    search_fields = ("file_name", "job_id", "uploaded_by")
    readonly_fields = (
        "id", "uploaded_by", "file_url", "s3_key",
        "file_size", "mime_type", "created_at", "updated_at",
    )
    ordering      = ("-created_at",)
    inlines       = [ParsedResumeInline]


@admin.register(ParsedResume)
class ParsedResumeAdmin(admin.ModelAdmin):
    list_display  = ("full_name", "email", "phone", "experience_years", "parsed_at")
    search_fields = ("full_name", "email", "phone")
    readonly_fields = ("id", "parsed_at", "raw_response")
    ordering      = ("-parsed_at",)
