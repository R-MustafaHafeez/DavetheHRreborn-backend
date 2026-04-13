import uuid
from django.db import models


class CallAgent(models.Model):
    TONE_CHOICES = [
        ("Professional", "Professional"), ("Friendly", "Friendly"),
        ("Formal", "Formal"), ("Conversational", "Conversational"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField()
    name = models.CharField(max_length=100, default="Alex")
    voice = models.CharField(max_length=50, default="nova")
    language = models.CharField(max_length=50, default="English")
    greeting_template = models.TextField(blank=True)
    questions = models.JSONField(default=list)
    max_duration_minutes = models.IntegerField(default=10)
    tone = models.CharField(max_length=30, choices=TONE_CHOICES, default="Professional")
    auto_analyze = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class ScreeningCall(models.Model):
    STATUS_CHOICES = [
        ("initiated", "Initiated"), ("ringing", "Ringing"), ("in_progress", "In Progress"),
        ("completed", "Completed"), ("failed", "Failed"), ("no_answer", "No Answer"),
    ]
    ANALYSIS_STATUS_CHOICES = [
        ("pending", "Pending"), ("processing", "Processing"),
        ("completed", "Completed"), ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    candidate_id = models.UUIDField()
    job_id = models.UUIDField()
    agent = models.ForeignKey(CallAgent, on_delete=models.SET_NULL, null=True, blank=True)
    vapi_call_id = models.CharField(max_length=200, unique=True, null=True, blank=True)
    phone_number = models.CharField(max_length=30)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="initiated")
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_seconds = models.IntegerField(null=True, blank=True)
    transcript = models.TextField(blank=True)
    analysis_status = models.CharField(max_length=20, choices=ANALYSIS_STATUS_CHOICES, default="pending")
    analysis_result = models.JSONField(null=True, blank=True)
    recording_url = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Call {self.status} — {self.phone_number}"
