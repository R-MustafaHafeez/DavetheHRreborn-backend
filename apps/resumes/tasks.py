import io
import logging

from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def parse_resume_task(self, resume_id: str):
    from .models import Resume, ParsedResume
    from .parsers.text_extractor import extract_text

    # ── Fetch record ──────────────────────────────────────────────────────────
    try:
        resume = Resume.objects.get(id=resume_id)
    except Resume.DoesNotExist:
        logger.error("[%s] Resume record not found — aborting", resume_id)
        return

    try:
        resume.parse_status = "processing"
        resume.set_progress(0, "Starting")

        # ── Step 1: Load file bytes (10%) ─────────────────────────────────────
        resume.set_progress(10, "Loading file")
        logger.info("[%s] Loading file from storage", resume_id)
        file_bytes = _load_file(resume)

        # ── Step 2: Extract raw text (50%) ────────────────────────────────────
        resume.set_progress(50, "Extracting text")
        logger.info("[%s] Extracting text (mime: %s)", resume_id, resume.mime_type)
        raw_text = extract_text(file_bytes, resume.mime_type) or ""

        if not raw_text.strip():
            logger.warning("[%s] No text extracted — proceeding with empty input", resume_id)

        # ── Step 3: AI parsing — Groq first, Gemini as fallback (75%) ─────────
        resume.set_progress(75, "AI parsing resume")
        logger.info("[%s] Running AI extraction (text length: %d)", resume_id, len(raw_text))
        structured = _extract_with_fallback(resume_id, raw_text)

        # ── Step 4: Persist results (90%) ─────────────────────────────────────
        resume.set_progress(90, "Saving results")
        logger.info("[%s] Persisting parsed data", resume_id)

        ParsedResume.objects.update_or_create(
            resume=resume,
            defaults={
                "full_name":        structured.get("full_name") or "",
                "email":            structured.get("email") or "",
                "phone":            structured.get("phone") or "",
                "experience_years": structured.get("experience_years"),
                "parsed_data":      structured.get("parsed_data") or {},
                "raw_response":     structured.get("raw_response") or "",
            },
        )

        resume.mark_completed()
        logger.info("[%s] Processing complete ✓", resume_id)

        # ── Optional: trigger downstream candidate creation ────────────────────
        try:
            from apps.candidates.tasks import create_candidate_from_resume
            create_candidate_from_resume.delay(resume_id)
        except Exception as exc:
            logger.warning("[%s] Could not trigger candidate task: %s", resume_id, exc)

    except FileNotFoundError as exc:
        logger.error("[%s] File not found: %s", resume_id, exc)
        resume.mark_failed(f"File not found on disk: {exc}")
        # Don't retry — missing file won't reappear
        return

    except Exception as exc:
        logger.error("[%s] parse_resume_task failed: %s", resume_id, exc, exc_info=True)
        resume.mark_failed(str(exc))
        raise self.retry(exc=exc)


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _load_file(resume) -> bytes:
    """Download from S3 or read from local disk."""
    if settings.USE_S3:
        import boto3
        client = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION_NAME,
        )
        buf = io.BytesIO()
        client.download_fileobj(settings.AWS_STORAGE_BUCKET_NAME, resume.s3_key, buf)
        return buf.getvalue()

    # s3_key stores the absolute local path when USE_S3=False
    with open(resume.s3_key, "rb") as f:
        return f.read()


def _extract_with_fallback(resume_id: str, raw_text: str) -> dict:
    """
    Try Groq first.  If Groq fails or returns an empty result, try Gemini.
    Returns the best result available, or an empty dict if both fail.
    """
    from .parsers.groq_extractor import extract_structured_data as groq_extract
    from .parsers.gemini_extractor import extract_structured_data as gemini_extract

    result = groq_extract(raw_text)

    if _is_empty(result):
        logger.warning("[%s] Groq returned empty result — trying Gemini fallback", resume_id)
        result = gemini_extract(raw_text)

    if _is_empty(result):
        logger.warning("[%s] Both extractors returned empty — saving minimal record", resume_id)

    return result


def _is_empty(result: dict) -> bool:
    """True when neither core fields nor parsed_data contain anything useful."""
    return (
        not result.get("full_name")
        and not result.get("email")
        and not result.get("parsed_data")
    )
