from jinja2 import Template as JinjaTemplate
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from core.responses import success_response, error_response, created_response
from core.encryption import decrypt
from .models import SMTPConfiguration, EmailTemplate, EmailLog
from .serializers import SMTPConfigSerializer, EmailTemplateSerializer, EmailLogSerializer
from .tasks import send_email_task


class SMTPConfigListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SMTPConfigSerializer

    def get_queryset(self):
        return SMTPConfiguration.objects.filter(user_id=self.request.user.id)

    def list(self, request, *args, **kwargs):
        return success_response(SMTPConfigSerializer(self.get_queryset(), many=True).data)

    def create(self, request, *args, **kwargs):
        s = SMTPConfigSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        return created_response(SMTPConfigSerializer(s.save()).data)


class SMTPConfigDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = SMTPConfigSerializer

    def get_queryset(self):
        return SMTPConfiguration.objects.filter(user_id=self.request.user.id)

    def retrieve(self, request, *args, **kwargs):
        return success_response(SMTPConfigSerializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        s = SMTPConfigSerializer(self.get_object(), data=request.data, partial=True, context={"request": request})
        s.is_valid(raise_exception=True)
        return success_response(SMTPConfigSerializer(s.save()).data)

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="SMTP config deleted.")


class TestSMTPView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            conf = SMTPConfiguration.objects.get(id=pk, user_id=request.user.id)
        except SMTPConfiguration.DoesNotExist:
            return error_response("Config not found.", status_code=404)

        test_to = request.data.get("to_email", request.user.email)
        try:
            password = decrypt(conf.encrypted_password, conf.password_nonce)
            msg = MIMEMultipart("alternative")
            msg["Subject"] = "SMTP Test — Dave the HR"
            msg["From"] = conf.from_email
            msg["To"] = test_to
            msg.attach(MIMEText("<p>SMTP configuration is working!</p>", "html"))

            if conf.use_ssl:
                server = smtplib.SMTP_SSL(conf.host, conf.port)
            else:
                server = smtplib.SMTP(conf.host, conf.port)
                if conf.use_tls:
                    server.starttls()
            server.login(conf.username, password)
            server.sendmail(conf.from_email, [test_to], msg.as_string())
            server.quit()

            conf.is_verified = True
            conf.save(update_fields=["is_verified"])
            return success_response(message="Test email sent successfully.")
        except Exception as e:
            return error_response(f"SMTP test failed: {e}")


class EmailTemplateListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = EmailTemplateSerializer

    def get_queryset(self):
        qs = EmailTemplate.objects.filter(user_id=self.request.user.id)
        category = self.request.query_params.get("category")
        if category:
            qs = qs.filter(category=category)
        return qs

    def list(self, request, *args, **kwargs):
        return success_response(EmailTemplateSerializer(self.get_queryset(), many=True).data)

    def create(self, request, *args, **kwargs):
        s = EmailTemplateSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        return created_response(EmailTemplateSerializer(s.save()).data)


class EmailTemplateDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = EmailTemplateSerializer

    def get_queryset(self):
        return EmailTemplate.objects.filter(user_id=self.request.user.id)

    def retrieve(self, request, *args, **kwargs):
        return success_response(EmailTemplateSerializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        s = EmailTemplateSerializer(self.get_object(), data=request.data, partial=True, context={"request": request})
        s.is_valid(raise_exception=True)
        return success_response(EmailTemplateSerializer(s.save()).data)

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="Template deleted.")


class SendEmailView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        to_email = request.data.get("to_email")
        to_name = request.data.get("to_name", "")
        subject = request.data.get("subject")
        template_id = request.data.get("template_id")
        variables = request.data.get("variables", {})
        smtp_config_id = request.data.get("smtp_config_id")

        if not all([to_email, subject, smtp_config_id]):
            return error_response("to_email, subject, smtp_config_id are required.")

        body_html = request.data.get("body_html", "")
        if template_id:
            try:
                tmpl = EmailTemplate.objects.get(id=template_id, user_id=request.user.id)
                body_html = JinjaTemplate(tmpl.body_html).render(**variables)
                if not subject:
                    subject = JinjaTemplate(tmpl.subject).render(**variables)
            except EmailTemplate.DoesNotExist:
                return error_response("Template not found.", status_code=404)

        try:
            smtp_conf = SMTPConfiguration.objects.get(id=smtp_config_id, user_id=request.user.id)
        except SMTPConfiguration.DoesNotExist:
            return error_response("SMTP config not found.", status_code=404)

        log = EmailLog.objects.create(
            user_id=request.user.id,
            template_id=template_id,
            smtp_config=smtp_conf,
            to_email=to_email,
            to_name=to_name,
            subject=subject,
            body_html=body_html,
            status="queued",
        )
        send_email_task.delay(str(log.id))
        return created_response(EmailLogSerializer(log).data)


class BulkSendEmailView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        recipients = request.data.get("recipients", [])
        template_id = request.data.get("template_id")
        smtp_config_id = request.data.get("smtp_config_id")

        if not recipients or not smtp_config_id:
            return error_response("recipients and smtp_config_id are required.")
        if len(recipients) > 500:
            return error_response("Max 500 recipients per batch.")

        try:
            smtp_conf = SMTPConfiguration.objects.get(id=smtp_config_id, user_id=request.user.id)
        except SMTPConfiguration.DoesNotExist:
            return error_response("SMTP config not found.", status_code=404)

        tmpl = None
        if template_id:
            try:
                tmpl = EmailTemplate.objects.get(id=template_id, user_id=request.user.id)
            except EmailTemplate.DoesNotExist:
                return error_response("Template not found.", status_code=404)

        queued = []
        for r in recipients:
            variables = r.get("variables", {})
            body_html = JinjaTemplate(tmpl.body_html).render(**variables) if tmpl else r.get("body_html", "")
            subject = JinjaTemplate(tmpl.subject).render(**variables) if tmpl else r.get("subject", "")
            log = EmailLog.objects.create(
                user_id=request.user.id,
                template_id=template_id,
                smtp_config=smtp_conf,
                to_email=r["to_email"],
                to_name=r.get("to_name", ""),
                subject=subject,
                body_html=body_html,
                status="queued",
            )
            send_email_task.delay(str(log.id))
            queued.append(str(log.id))

        return created_response({"queued": len(queued), "log_ids": queued})


class EmailLogListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = EmailLog.objects.filter(user_id=self.request.user.id)
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status)
        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(EmailLogSerializer(page, many=True).data)
        return success_response(EmailLogSerializer(qs, many=True).data)


class EmailLogDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EmailLog.objects.filter(user_id=self.request.user.id)

    def retrieve(self, request, *args, **kwargs):
        return success_response(EmailLogSerializer(self.get_object()).data)
