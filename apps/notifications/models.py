import uuid
from django.db import models


class Notification(models.Model):
    TYPE_CHOICES = [
        ("candidate_scored", "Candidate Scored"),
        ("interview_scheduled", "Interview Scheduled"),
        ("call_completed", "Call Completed"),
        ("email_sent", "Email Sent"),
        ("resume_uploaded", "Resume Uploaded"),
        ("system_alert", "System Alert"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField()
    type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=300)
    message = models.TextField()
    related_entity_type = models.CharField(max_length=50, blank=True)
    related_entity_id = models.UUIDField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.type} — {self.title}"


class NotificationPreferences(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField(unique=True)
    email_on_candidate_scored = models.BooleanField(default=True)
    email_on_interview_scheduled = models.BooleanField(default=True)
    email_on_call_completed = models.BooleanField(default=True)
    email_on_resume_uploaded = models.BooleanField(default=False)
    browser_notifications = models.BooleanField(default=True)
    daily_digest = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preferences for {self.user_id}"
