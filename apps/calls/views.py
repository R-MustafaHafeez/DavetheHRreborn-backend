import hashlib
import hmac
import json
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils import timezone
from rest_framework import generics
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated, AllowAny
from core.responses import success_response, error_response, created_response
from .models import CallAgent, ScreeningCall
from .serializers import CallAgentSerializer, ScreeningCallSerializer
from .vapi_client import vapi
from .tasks import analyze_transcript_task


class CallAgentListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CallAgentSerializer

    def get_queryset(self):
        return CallAgent.objects.filter(user_id=self.request.user.id)

    def list(self, request, *args, **kwargs):
        return success_response(CallAgentSerializer(self.get_queryset(), many=True).data)

    def create(self, request, *args, **kwargs):
        s = CallAgentSerializer(data=request.data, context={"request": request})
        s.is_valid(raise_exception=True)
        agent = s.save()
        return created_response(CallAgentSerializer(agent).data)


class CallAgentDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CallAgentSerializer

    def get_queryset(self):
        return CallAgent.objects.filter(user_id=self.request.user.id)

    def retrieve(self, request, *args, **kwargs):
        return success_response(CallAgentSerializer(self.get_object()).data)

    def update(self, request, *args, **kwargs):
        s = CallAgentSerializer(self.get_object(), data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        return success_response(CallAgentSerializer(s.save()).data)

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="Agent deleted.")


class InitiateCallView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        candidate_id = request.data.get("candidate_id")
        job_id = request.data.get("job_id")
        phone_number = request.data.get("phone_number")
        agent_id = request.data.get("agent_id")

        if not all([candidate_id, job_id, phone_number]):
            return error_response("candidate_id, job_id, phone_number are required.")

        agent = None
        agent_config = {}
        if agent_id:
            try:
                agent = CallAgent.objects.get(id=agent_id)
                agent_config = {
                    "agent_name": agent.name,
                    "greeting": agent.greeting_template,
                    "questions": agent.questions,
                    "max_duration": agent.max_duration_minutes,
                    "tone": agent.tone,
                    "voice": agent.voice,
                }
            except CallAgent.DoesNotExist:
                pass

        if not settings.VAPI_API_KEY:
            # Dev mode: simulate call
            call = ScreeningCall.objects.create(
                candidate_id=candidate_id,
                job_id=job_id,
                agent=agent,
                phone_number=phone_number,
                status="initiated",
                vapi_call_id=f"dev-{candidate_id[:8]}",
            )
            return created_response(ScreeningCallSerializer(call).data)

        try:
            vapi_response = vapi.initiate_call(phone_number, agent_config)
            call = ScreeningCall.objects.create(
                candidate_id=candidate_id,
                job_id=job_id,
                agent=agent,
                phone_number=phone_number,
                vapi_call_id=vapi_response.get("id"),
                status="initiated",
            )
            return created_response(ScreeningCallSerializer(call).data)
        except Exception as e:
            return error_response(f"Failed to initiate call: {e}")


class CallListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = ScreeningCall.objects.all()
        candidate_id = self.request.query_params.get("candidate_id")
        job_id = self.request.query_params.get("job_id")
        if candidate_id:
            qs = qs.filter(candidate_id=candidate_id)
        if job_id:
            qs = qs.filter(job_id=job_id)
        return qs

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(ScreeningCallSerializer(page, many=True).data)
        return success_response(ScreeningCallSerializer(qs, many=True).data)


class CallDetailView(generics.RetrieveDestroyAPIView):
    permission_classes = [IsAuthenticated]
    queryset = ScreeningCall.objects.all()

    def retrieve(self, request, *args, **kwargs):
        return success_response(ScreeningCallSerializer(self.get_object()).data)

    def destroy(self, request, *args, **kwargs):
        call = self.get_object()
        if call.vapi_call_id and call.status in ("initiated", "ringing", "in_progress"):
            try:
                vapi.cancel_call(call.vapi_call_id)
            except Exception:
                pass
        call.delete()
        return success_response(message="Call deleted.")


@method_decorator(csrf_exempt, name="dispatch")
class VapiWebhookView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        # Verify HMAC signature
        secret = settings.VAPI_WEBHOOK_SECRET
        if secret:
            sig = request.headers.get("X-Vapi-Signature", "")
            body = request.body
            expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(sig, expected):
                return error_response("Invalid signature.", status_code=403)

        try:
            payload = json.loads(request.body)
        except Exception:
            return error_response("Invalid JSON.")

        event_type = payload.get("type") or payload.get("message", {}).get("type")
        call_data = payload.get("call") or payload.get("message", {}).get("call", {})
        vapi_call_id = call_data.get("id")

        if not vapi_call_id:
            return success_response(message="No call id.")

        try:
            call = ScreeningCall.objects.get(vapi_call_id=vapi_call_id)
        except ScreeningCall.DoesNotExist:
            return success_response(message="Call not found.")

        if event_type in ("call-started", "call.started"):
            call.status = "in_progress"
            call.started_at = timezone.now()
            call.save(update_fields=["status", "started_at"])

        elif event_type in ("call-ended", "call.ended", "end-of-call-report"):
            call.status = "completed"
            call.ended_at = timezone.now()
            artifact = payload.get("artifact") or payload.get("message", {}).get("artifact", {})
            transcript = artifact.get("transcript") or call_data.get("transcript", "")
            if isinstance(transcript, list):
                transcript = "\n".join(
                    f"{t.get('role','').upper()}: {t.get('message','')}" for t in transcript
                )
            call.transcript = transcript
            recording = artifact.get("recordingUrl") or call_data.get("recordingUrl", "")
            if recording:
                call.recording_url = recording
            if call.started_at:
                delta = (call.ended_at - call.started_at).total_seconds()
                call.duration_seconds = int(delta)
            call.save()
            if transcript and getattr(call.agent, "auto_analyze", True):
                analyze_transcript_task.delay(str(call.id))

        elif event_type in ("call-failed", "call.failed"):
            call.status = "failed"
            call.save(update_fields=["status"])

        return success_response(message="Webhook received.")
