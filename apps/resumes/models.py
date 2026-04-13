import uuid
from django.db import models


class Resume(models.Model):
    STATUS_CHOICES = [
        ("pending",    "Pending"),
        ("processing", "Processing"),
        ("completed",  "Completed"),
        ("failed",     "Failed"),
    ]

    id           = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job_id       = models.UUIDField(db_index=True)
    uploaded_by  = models.UUIDField(db_index=True)

    # File metadata
    file_name    = models.CharField(max_length=255)
    file_url     = models.CharField(max_length=1000, blank=True)   # served URL
    s3_key       = models.CharField(max_length=500,  blank=True)   # S3 key or absolute local path
    file_size    = models.BigIntegerField(default=0)
    mime_type    = models.CharField(max_length=100,  blank=True)

    # Parse pipeline state
    parse_status   = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending", db_index=True)
    parse_error    = models.TextField(blank=True)
    parse_progress = models.IntegerField(default=0)       # 0–100
    parse_step     = models.CharField(max_length=100, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.file_name} [{self.parse_status}]"

    def set_progress(self, progress: int, step: str) -> None:
        self.parse_progress = progress
        self.parse_step = step
        self.save(update_fields=["parse_progress", "parse_step", "updated_at"])

    def mark_failed(self, error: str) -> None:
        self.parse_status = "failed"
        self.parse_error = error
        self.parse_step = "Failed"
        self.save(update_fields=["parse_status", "parse_error", "parse_step", "updated_at"])

    def mark_completed(self) -> None:
        self.parse_status = "completed"
        self.parse_progress = 100
        self.parse_step = "Done"
        self.save(update_fields=["parse_status", "parse_progress", "parse_step", "updated_at"])


class ParsedResume(models.Model):
    """
    Core indexed fields for filtering + full dynamic JSON from the LLM.
    Every resume may produce a different JSON structure — publications, awards,
    projects, etc. — so we store them all in a JSONField without a fixed schema.
    """
    id     = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resume = models.OneToOneField(Resume, on_delete=models.CASCADE, related_name="parsed")

    # Indexed core fields — always extracted, used for search/filter
    full_name        = models.CharField(max_length=200, blank=True)
    email            = models.EmailField(blank=True)
    phone            = models.CharField(max_length=30, blank=True)
    experience_years = models.FloatField(null=True, blank=True)

    # All remaining sections from the LLM — dynamic, no fixed schema
    parsed_data  = models.JSONField(default=dict)

    # Raw LLM output kept for debugging (not exposed via API)
    raw_response = models.TextField(blank=True, default="")

    parsed_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Parsed: {self.full_name or self.resume.file_name}"
