from celery import shared_task
import json
import re
from django.conf import settings


@shared_task(bind=True, max_retries=2)
def analyze_transcript_task(self, call_id: str):
    from .models import ScreeningCall
    try:
        call = ScreeningCall.objects.get(id=call_id)
        if not call.transcript:
            return

        call.analysis_status = "processing"
        call.save(update_fields=["analysis_status"])

        result = _analyze_with_gemini(call.transcript)

        call.analysis_result = result
        call.analysis_status = "completed"
        call.save(update_fields=["analysis_result", "analysis_status"])

    except Exception as exc:
        try:
            call = ScreeningCall.objects.get(id=call_id)
            call.analysis_status = "failed"
            call.save(update_fields=["analysis_status"])
        except Exception:
            pass
        raise self.retry(exc=exc, countdown=60)


def _analyze_with_gemini(transcript: str) -> dict:
    if not settings.GEMINI_API_KEY:
        return {"summary": "Gemini API not configured.", "recommendation": "maybe"}
    try:
        import google.generativeai as genai
        genai.configure(api_key=settings.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = f"""
Analyze this HR screening call transcript and return ONLY valid JSON:
{{
  "summary": "2-3 sentence summary of candidate",
  "recommendation": "strong_yes|yes|maybe|no",
  "strengths": ["list", "of", "strengths"],
  "concerns": ["list", "of", "concerns"],
  "communication_score": 0-100,
  "enthusiasm_score": 0-100,
  "key_answers": {{"question_summary": "brief answer"}}
}}

Transcript:
{transcript[:6000]}
"""
        resp = model.generate_content(prompt)
        text = resp.text.strip()
        text = re.sub(r"^```json\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        return json.loads(text)
    except Exception as e:
        return {"summary": f"Analysis failed: {e}", "recommendation": "maybe"}
