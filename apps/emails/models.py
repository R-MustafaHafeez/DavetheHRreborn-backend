import uuid
from django.db import models


class SMTPConfiguration(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField()
    host = models.CharField(max_length=255)
    port = models.IntegerField(default=587)
    username = models.CharField(max_length=255)
    encrypted_password = models.TextField()
    password_nonce = models.CharField(max_length=64)
    use_tls = models.BooleanField(default=True)
    use_ssl = models.BooleanField(default=False)
    from_name = models.CharField(max_length=200, blank=True)
    from_email = models.EmailField()
    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.from_email} ({self.host})"


class EmailTemplate(models.Model):
    CATEGORY_CHOICES = [
        ("screening_invite", "Screening Invite"), ("interview_invite", "Interview Invite"),
        ("offer", "Offer Letter"), ("rejection", "Rejection"), ("custom", "Custom"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField()
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default="custom")
    subject = models.CharField(max_length=500)
    body_html = models.TextField()
    variables = models.JSONField(default=list)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class EmailLog(models.Model):
    STATUS_CHOICES = [
        ("queued", "Queued"), ("sent", "Sent"), ("failed", "Failed"), ("bounced", "Bounced"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user_id = models.UUIDField()
    template_id = models.UUIDField(null=True, blank=True)
    smtp_config = models.ForeignKey(SMTPConfiguration, on_delete=models.SET_NULL, null=True, blank=True)
    to_email = models.EmailField()
    to_name = models.CharField(max_length=200, blank=True)
    subject = models.CharField(max_length=500)
    body_html = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="queued")
    error_message = models.TextField(blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Email to {self.to_email} — {self.status}"
