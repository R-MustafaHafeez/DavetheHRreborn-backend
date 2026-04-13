from celery import shared_task
from django.utils import timezone
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_email_task(self, log_id: str):
    from .models import EmailLog, SMTPConfiguration
    from core.encryption import decrypt
    try:
        log = EmailLog.objects.select_related("smtp_config").get(id=log_id)
        smtp_conf = log.smtp_config

        if not smtp_conf:
            log.status = "failed"
            log.error_message = "No SMTP config found."
            log.save()
            return

        password = decrypt(smtp_conf.encrypted_password, smtp_conf.password_nonce)

        msg = MIMEMultipart("alternative")
        msg["Subject"] = log.subject
        msg["From"] = f"{smtp_conf.from_name} <{smtp_conf.from_email}>" if smtp_conf.from_name else smtp_conf.from_email
        msg["To"] = log.to_email
        msg.attach(MIMEText(log.body_html, "html"))

        if smtp_conf.use_ssl:
            server = smtplib.SMTP_SSL(smtp_conf.host, smtp_conf.port)
        else:
            server = smtplib.SMTP(smtp_conf.host, smtp_conf.port)
            if smtp_conf.use_tls:
                server.starttls()

        server.login(smtp_conf.username, password)
        server.sendmail(smtp_conf.from_email, [log.to_email], msg.as_string())
        server.quit()

        log.status = "sent"
        log.sent_at = timezone.now()
        log.error_message = ""
        log.save()

    except Exception as exc:
        try:
            log = EmailLog.objects.get(id=log_id)
            log.status = "failed"
            log.error_message = str(exc)
            log.save()
        except Exception:
            pass
        raise self.retry(exc=exc)
