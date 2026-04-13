"""
Resume file storage — S3 or local disk.

Local storage saves to:   MEDIA_ROOT/uploads/resumes/<job_id>/<uuid><ext>
Served via Django's static: MEDIA_URL/uploads/resumes/<job_id>/<uuid><ext>
"""
import os
import uuid
from pathlib import Path
from django.conf import settings


# ── Local storage ─────────────────────────────────────────────────────────────

def save_locally(file_obj, original_filename: str, job_id: str) -> dict:
    """
    Save an uploaded file to UPLOAD_ROOT/<job_id>/.
    Returns {
        "s3_key": absolute_path_str,   ← Celery reads the file from here
        "file_url": /uploads/<job_id>/<filename>  ← URL served by Django
    }
    """
    upload_root = Path(settings.UPLOAD_ROOT)
    dest_dir = upload_root / str(job_id)
    dest_dir.mkdir(parents=True, exist_ok=True)

    ext = os.path.splitext(original_filename)[1].lower()
    filename = f"{uuid.uuid4().hex}{ext}"
    dest_path = dest_dir / filename

    # Django InMemoryUploadedFile / TemporaryUploadedFile both support chunks()
    with open(dest_path, "wb") as out:
        for chunk in file_obj.chunks():
            out.write(chunk)

    rel_url = f"{settings.UPLOAD_URL}{job_id}/{filename}"
    return {
        "s3_key": str(dest_path),   # absolute path — used by Celery task to read the file
        "file_url": rel_url,         # URL served by Django for downloads
    }


def delete_locally(file_path: str):
    """Remove a locally stored resume file. Silently ignores missing files."""
    try:
        path = Path(file_path)
        if path.exists():
            path.unlink()
    except Exception:
        pass


# ── AWS S3 ────────────────────────────────────────────────────────────────────

def _get_s3_client():
    import boto3
    return boto3.client(
        "s3",
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        region_name=settings.AWS_S3_REGION_NAME,
    )


def upload_to_s3(file_obj, original_filename: str, content_type: str, job_id: str) -> dict:
    ext = os.path.splitext(original_filename)[1].lower()
    key = f"resumes/{job_id}/{uuid.uuid4().hex}{ext}"
    client = _get_s3_client()
    client.upload_fileobj(
        file_obj,
        settings.AWS_STORAGE_BUCKET_NAME,
        key,
        ExtraArgs={"ContentType": content_type},
    )
    url = f"https://{settings.AWS_STORAGE_BUCKET_NAME}.s3.amazonaws.com/{key}"
    return {"s3_key": key, "file_url": url}


def generate_presigned_url(s3_key: str, expiry: int = 300) -> str:
    client = _get_s3_client()
    return client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.AWS_STORAGE_BUCKET_NAME, "Key": s3_key},
        ExpiresIn=expiry,
    )


def delete_from_s3(s3_key: str):
    client = _get_s3_client()
    client.delete_object(Bucket=settings.AWS_STORAGE_BUCKET_NAME, Key=s3_key)
