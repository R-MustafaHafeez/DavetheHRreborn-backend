import logging
import uuid

from django.conf import settings
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from core.responses import created_response, error_response, success_response
from .models import Resume
from .serializers import ResumeListSerializer, ResumeProgressSerializer, ResumeSerializer
from .tasks import parse_resume_task

logger = logging.getLogger(__name__)

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _validate_uuid(value: str, field: str):
    """Return (uuid_obj, None) or (None, error_str)."""
    try:
        return uuid.UUID(str(value)), None
    except (ValueError, AttributeError):
        return None, f"'{field}' must be a valid UUID."


def _store_file(file, job_id: str) -> dict:
    """
    Save the uploaded file to S3 or local disk.
    Returns { "file_url": str, "s3_key": str }.
    Raises an exception on failure (caller handles it).
    """
    if settings.USE_S3:
        from .storage import upload_to_s3
        return upload_to_s3(file, file.name, file.content_type, job_id)
    from .storage import save_locally
    return save_locally(file, file.name, job_id)


def _validate_file(file):
    """Return an error string or None if the file is acceptable."""
    if file.content_type not in ALLOWED_MIME_TYPES:
        return "Only PDF and DOCX files are accepted."
    if file.size > MAX_FILE_SIZE:
        return f"File too large ({file.size // (1024 * 1024)} MB). Max 10 MB."
    return None


# ─── Views ────────────────────────────────────────────────────────────────────

class ResumeUploadView(APIView):
    """POST /api/resumes/upload/  — single file upload."""
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser]

    def post(self, request):
        file   = request.FILES.get("file")
        job_id = request.data.get("job_id", "").strip()

        if not file:
            return error_response("'file' is required.")
        if not job_id:
            return error_response("'job_id' is required.")

        job_uuid, err = _validate_uuid(job_id, "job_id")
        if err:
            return error_response(err)

        file_err = _validate_file(file)
        if file_err:
            return error_response(file_err)

        try:
            info = _store_file(file, job_id)
        except Exception as exc:
            logger.error("File storage failed: %s", exc, exc_info=True)
            return error_response(f"File storage failed: {exc}")

        resume = Resume.objects.create(
            job_id      = job_uuid,
            uploaded_by = request.user.id,
            file_name   = file.name,
            file_url    = info["file_url"],
            s3_key      = info["s3_key"],
            file_size   = file.size,
            mime_type   = file.content_type,
        )

        parse_resume_task.delay(str(resume.id))
        logger.info("Resume %s queued for parsing", resume.id)
        return created_response(
            ResumeSerializer(resume).data,
            message="Resume uploaded and queued for parsing.",
        )


class BulkResumeUploadView(APIView):
    """POST /api/resumes/bulk-upload/  — up to 50 files in one request."""
    permission_classes = [IsAuthenticated]
    parser_classes     = [MultiPartParser, FormParser]

    def post(self, request):
        files  = request.FILES.getlist("files")
        job_id = request.data.get("job_id", "").strip()

        if not files:
            return error_response("'files' is required.")
        if not job_id:
            return error_response("'job_id' is required.")
        if len(files) > 50:
            return error_response("Max 50 files per batch.")

        job_uuid, err = _validate_uuid(job_id, "job_id")
        if err:
            return error_response(err)

        results = []
        for file in files:
            file_err = _validate_file(file)
            if file_err:
                results.append({"file_name": file.name, "error": file_err, "status": "skipped"})
                continue

            try:
                info = _store_file(file, job_id)
            except Exception as exc:
                logger.error("Bulk storage failed for %s: %s", file.name, exc)
                results.append({"file_name": file.name, "error": str(exc), "status": "failed"})
                continue

            resume = Resume.objects.create(
                job_id      = job_uuid,
                uploaded_by = request.user.id,
                file_name   = file.name,
                file_url    = info["file_url"],
                s3_key      = info["s3_key"],
                file_size   = file.size,
                mime_type   = file.content_type,
            )
            parse_resume_task.delay(str(resume.id))
            results.append({"file_name": file.name, "resume_id": str(resume.id), "status": "queued"})

        logger.info("Bulk upload: %d files for job %s", len(files), job_id)
        return created_response(results)


class ResumeListView(APIView):
    """
    GET /api/resumes/
    Query params: ?job_id=<uuid>  ?status=pending|processing|completed|failed
    Returns a plain list (no pagination) ordered by newest first.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = (
            Resume.objects
            .filter(uploaded_by=request.user.id)
            .select_related("parsed")
            .order_by("-created_at")
        )

        job_id       = request.query_params.get("job_id")
        parse_status = request.query_params.get("status")

        if job_id:
            job_uuid, err = _validate_uuid(job_id, "job_id")
            if err:
                return error_response(err)
            qs = qs.filter(job_id=job_uuid)

        if parse_status:
            valid_statuses = {"pending", "processing", "completed", "failed"}
            if parse_status not in valid_statuses:
                return error_response(f"'status' must be one of: {', '.join(sorted(valid_statuses))}")
            qs = qs.filter(parse_status=parse_status)

        data = ResumeListSerializer(qs, many=True).data
        logger.debug("resume-list user=%s job=%s count=%d", request.user.id, job_id, len(data))
        return success_response(data, meta={"count": len(data)})


class ResumeDetailView(APIView):
    """GET / DELETE /api/resumes/<uuid>/"""
    permission_classes = [IsAuthenticated]

    def _get_resume(self, pk, user_id):
        try:
            return Resume.objects.select_related("parsed").get(id=pk, uploaded_by=user_id)
        except Resume.DoesNotExist:
            return None

    def get(self, request, pk):
        resume = self._get_resume(pk, request.user.id)
        if not resume:
            return error_response("Resume not found.", status_code=404)
        return success_response(ResumeSerializer(resume).data)

    def delete(self, request, pk):
        resume = self._get_resume(pk, request.user.id)
        if not resume:
            return error_response("Resume not found.", status_code=404)

        # Best-effort physical file removal — don't fail the delete if this errors
        if resume.s3_key:
            try:
                if settings.USE_S3:
                    from .storage import delete_from_s3
                    delete_from_s3(resume.s3_key)
                else:
                    from .storage import delete_locally
                    delete_locally(resume.s3_key)
            except Exception as exc:
                logger.warning("Could not remove file for resume %s: %s", pk, exc)

        resume.delete()
        return success_response(message="Resume deleted.")


class ResumeDownloadView(APIView):
    """GET /api/resumes/<uuid>/download/"""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            resume = Resume.objects.get(id=pk, uploaded_by=request.user.id)
        except Resume.DoesNotExist:
            return error_response("Resume not found.", status_code=404)

        if settings.USE_S3:
            from .storage import generate_presigned_url
            url = generate_presigned_url(resume.s3_key, expiry=300)
        else:
            url = request.build_absolute_uri(resume.file_url)

        return success_response({
            "download_url": url,
            "file_name":    resume.file_name,
            "expires_in":   300,
        })


class ResumeProgressView(APIView):
    """GET /api/resumes/<uuid>/progress/  — lightweight polling endpoint."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            resume = Resume.objects.only(
                "id", "parse_status", "parse_progress", "parse_step", "parse_error"
            ).get(id=pk, uploaded_by=request.user.id)
        except Resume.DoesNotExist:
            return error_response("Resume not found.", status_code=404)
        return success_response(ResumeProgressSerializer(resume).data)
