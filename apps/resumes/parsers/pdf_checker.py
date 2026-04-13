"""
Detect whether a PDF contains extractable text, embedded images, or both.
Uses PyPDF2 for text detection and pikepdf for image resource detection.
"""
import logging

logger = logging.getLogger(__name__)


class PDFContentChecker:
    """Check PDF content type: text-based, image-based, or mixed."""

    @staticmethod
    def check_content_type(pdf_path: str) -> dict:
        """
        Returns:
            {
                "has_text": bool,
                "has_images": bool,
                "content_type": str   # "TEXT only" | "IMAGES only" | "Both TEXT and IMAGES" | "EMPTY or UNKNOWN"
            }
        """
        logger.debug(f"Checking PDF content type: {pdf_path}")
        has_text = False
        has_images = False

        # Check for extractable text via PyPDF2
        try:
            import PyPDF2
            with open(pdf_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    text = page.extract_text()
                    if text and text.strip():
                        has_text = True
                        break
        except Exception as e:
            logger.warning(f"PyPDF2 text check failed: {e}")

        # Check for image XObjects via pikepdf
        try:
            import pikepdf
            pdf = pikepdf.Pdf.open(pdf_path)
            for page in pdf.pages:
                resources = page.get("/Resources", {})
                xobjects = resources.get("/XObject", {})
                if xobjects:
                    for obj_name in xobjects:
                        obj = xobjects[obj_name]
                        if obj.get("/Subtype") == "/Image":
                            has_images = True
                            break
                if has_images:
                    break
            pdf.close()
        except Exception as e:
            logger.warning(f"pikepdf image check failed: {e}")

        if has_text and has_images:
            content_type = "Both TEXT and IMAGES"
        elif has_text:
            content_type = "TEXT only"
        elif has_images:
            content_type = "IMAGES only"
        else:
            content_type = "EMPTY or UNKNOWN"

        logger.info(f"PDF content type: {content_type}")
        return {"has_text": has_text, "has_images": has_images, "content_type": content_type}
