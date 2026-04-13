import uuid
from django.db import models


class Candidate(models.Model):
    STATUS_CHOICES = [
        ("new", "New"),
        ("pending", "Pending"),
        ("analyzing", "Analyzing"),
        ("shortlisted", "Shortlisted"),
        ("rejected", "Rejected"),
        ("ai_interviewed", "AI Interviewed"),
        ("hr_screened", "HR Screened"),
        ("interview_scheduled", "Interview Scheduled"),
        ("meeting_scheduled", "Meeting Scheduled"),
        ("interview_done", "Interview Done"),
        ("onsite_interviewed", "Onsite Interviewed"),
        ("offered", "Offered"),
        ("accepted", "Accepted"),
        ("hired", "Hired"),
        ("withdrawn", "Withdrawn"),
    ]
    CALL_STATUS_CHOICES = [
        ("not_initiated", "Not Initiated"), ("scheduled", "Scheduled"),
        ("in_progress", "In Progress"), ("completed", "Completed"), ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    resume_id = models.UUIDField()
    job_id = models.UUIDField()
    full_name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    linkedin_url = models.URLField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    skills = models.JSONField(default=list)
    experience_years = models.FloatField(null=True, blank=True)
    education = models.JSONField(default=list)
    work_history = models.JSONField(default=list)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="new")
    ats_score = models.IntegerField(null=True, blank=True)
    call_status = models.CharField(max_length=20, choices=CALL_STATUS_CHOICES, default="not_initiated")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} — {self.status}"


class ATSScoreDetail(models.Model):
    RECOMMENDATION_CHOICES = [
        ("strong_yes", "Strong Yes"), ("yes", "Yes"), ("maybe", "Maybe"), ("no", "No"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    candidate = models.OneToOneField(Candidate, on_delete=models.CASCADE, related_name="score_detail")
    skills_score = models.IntegerField(default=0)
    experience_score = models.IntegerField(default=0)
    education_score = models.IntegerField(default=0)
    final_score = models.IntegerField(default=0)
    skills_matched = models.JSONField(default=list)
    skills_missing = models.JSONField(default=list)
    skills_bonus = models.JSONField(default=list)
    gemini_summary = models.TextField(blank=True)
    gemini_recommendation = models.CharField(max_length=20, choices=RECOMMENDATION_CHOICES, blank=True)
    scored_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Score {self.final_score} — {self.candidate.full_name}"
