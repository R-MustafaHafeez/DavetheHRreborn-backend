import uuid
from django.db import models


class Job(models.Model):
    JOB_TYPE_CHOICES = [
        ("full_time", "Full Time"), ("part_time", "Part Time"),
        ("contract", "Contract"), ("internship", "Internship"), ("remote", "Remote"),
    ]
    EXPERIENCE_CHOICES = [
        ("entry", "Entry Level"), ("mid", "Mid Level"), ("senior", "Senior"),
        ("lead", "Lead"), ("executive", "Executive"),
    ]
    STATUS_CHOICES = [
        ("draft", "Draft"), ("active", "Active"), ("paused", "Paused"), ("closed", "Closed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_by = models.UUIDField()
    title = models.CharField(max_length=200)
    department = models.CharField(max_length=100, blank=True)
    location = models.CharField(max_length=200, blank=True)
    job_type = models.CharField(max_length=20, choices=JOB_TYPE_CHOICES, default="full_time")
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_CHOICES, default="mid")
    salary_min = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    salary_currency = models.CharField(max_length=3, default="USD")
    description = models.TextField(blank=True)
    requirements = models.TextField(blank=True)
    skills = models.JSONField(default=list)
    benefits = models.JSONField(default=list)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    openings = models.PositiveIntegerField(default=1)
    deadline = models.DateField(null=True, blank=True)
    linkedin_post_id = models.CharField(max_length=200, blank=True)
    linkedin_posted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class JobAISettings(models.Model):
    TONE_CHOICES = [
        ("Professional", "Professional"), ("Friendly", "Friendly"),
        ("Formal", "Formal"), ("Conversational", "Conversational"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    job = models.OneToOneField(Job, on_delete=models.CASCADE, related_name="ai_settings")

    # ATS Settings
    ats_threshold = models.IntegerField(default=70)
    skills_weight = models.IntegerField(default=60)
    experience_weight = models.IntegerField(default=25)
    education_weight = models.IntegerField(default=15)
    required_skills = models.JSONField(default=list)
    bonus_skills = models.JSONField(default=list)
    auto_shortlist = models.BooleanField(default=True)

    # Call Agent Settings
    call_agent_name = models.CharField(max_length=100, default="Alex")
    call_greeting = models.TextField(blank=True)
    call_questions = models.JSONField(default=list)
    call_max_duration = models.IntegerField(default=10)
    call_language = models.CharField(max_length=50, default="English")
    call_tone = models.CharField(max_length=30, choices=TONE_CHOICES, default="Professional")
    call_auto_analyze = models.BooleanField(default=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AI Settings for {self.job.title}"
