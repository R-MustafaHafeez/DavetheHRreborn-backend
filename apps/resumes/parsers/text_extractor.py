"""
Smart text extraction from PDF and DOCX files.

Routing logic:
  PDF with extractable text  →  PyPDF2 (fast, accurate)
  PDF with images only       →  OCRProcessor (EasyOCR + PyMuPDF)
  DOCX                       →  python-docx paragraphs + tables
"""
import io
import logging
import tempfile
import os

logger = logging.getLogger(__name__)


def extract_text(file_bytes: bytes, mime_type: str) -> str:
    """
    Main entry point called by the Celery task.
    Returns raw text string (may be empty on total failure).
    """
    if mime_type == "application/pdf":
        return _from_pdf(file_bytes)
    if mime_type in (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ):
        return _from_docx(file_bytes)
    # Plain-text fallback
    return file_bytes.decode("utf-8", errors="ignore")


def _from_pdf(data: bytes) -> str:
    # Write bytes to a temp file — pdf_checker and OCR need a file path
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name

    try:
        from .pdf_checker import PDFContentChecker
        info = PDFContentChecker.check_content_type(tmp_path)

        if info["content_type"] == "EMPTY or UNKNOWN":
            logger.warning("PDF is empty or unreadable")
            return ""

        if info["has_images"] and not info["has_text"]:
            # Scanned / image-only PDF — use OCR
            logger.info("Image-only PDF detected, routing to OCR")
            from .ocr_processor import OCRProcessor
            processor = OCRProcessor()
            text, error = processor.extract_from_pdf(tmp_path)
            if error:
                logger.error(f"OCR failed: {error}")
                return ""
            return text or ""

        # Text-based PDF — use PyPDF2
        logger.info("Text-based PDF detected, extracting with PyPDF2")
        return _pypdf2_extract(data)

    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass


def _pypdf2_extract(data: bytes) -> str:
    try:
        import PyPDF2
        reader = PyPDF2.PdfReader(io.BytesIO(data))
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        return "\n".join(pages)
    except Exception as e:
        logger.error(f"PyPDF2 extraction failed: {e}")
        # Fallback to PyMuPDF plain text
        try:
            import fitz
            doc = fitz.open(stream=data, filetype="pdf")
            return "\n".join(page.get_text() for page in doc)
        except Exception as e2:
            logger.error(f"PyMuPDF fallback also failed: {e2}")
            return ""


def _from_docx(data: bytes) -> str:
    try:
        import docx
        doc = docx.Document(io.BytesIO(data))
        parts = []

        # Paragraphs
        for para in doc.paragraphs:
            if para.text.strip():
                parts.append(para.text)

        # Tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        parts.append(cell.text)

        return "\n".join(parts)
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""
