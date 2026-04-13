import uuid
from django.db import models


class Interview(models.Model):
    TYPE_CHOICES = [
        ("technical", "Technical"), ("hr", "HR"), ("cultural_fit", "Cultural Fit"),
        ("final", "Final Round"), ("panel", "Panel"),
    ]
    STATUS_CHOICES = [
        ("scheduled", "Scheduled"), ("confirmed", "Confirmed"), ("completed", "Completed"),
        ("cancelled", "Cancelled"), ("rescheduled", "Rescheduled"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    candidate_id = models.UUIDField()
    job_id = models.UUIDField()
    scheduled_by = models.UUIDField()
    title = models.CharField(max_length=300)
    interview_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="hr")
    scheduled_at = models.DateTimeField()
    duration_minutes = models.IntegerField(default=60)
    timezone = models.CharField(max_length=100, default="UTC")
    meet_link = models.URLField(blank=True)
    meet_event_id = models.CharField(max_length=300, blank=True)
    location = models.CharField(max_length=300, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="scheduled")
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return f"{self.title} — {self.scheduled_at}"


class InterviewPanel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    interview = models.ForeignKey(Interview, on_delete=models.CASCADE, related_name="panel")
    interviewer_id = models.UUIDField(null=True, blank=True)
    interviewer_name = models.CharField(max_length=200)
    interviewer_email = models.EmailField()
    role = models.CharField(max_length=100, blank=True)

    def __str__(self):
        return f"{self.interviewer_name} — {self.interview.title}"
