"""
OCR text extraction for image-based PDFs.
Uses EasyOCR to read text from page images rendered by PyMuPDF.
Runs on CPU by default; pass use_gpu=True if CUDA is available.
"""
import time
import logging
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# Singleton reader — initialised once per process to avoid reloading model weights
_reader = None


def _get_reader(languages=None, use_gpu=False):
    global _reader
    if _reader is not None:
        return _reader

    if languages is None:
        languages = ["en"]

    if use_gpu:
        try:
            import torch
            if not torch.cuda.is_available():
                logger.warning("GPU requested but CUDA unavailable. Falling back to CPU.")
                use_gpu = False
        except ImportError:
            logger.warning("torch not importable. Falling back to CPU.")
            use_gpu = False

    mode = "GPU" if use_gpu else "CPU"
    logger.info(f"Initialising EasyOCR ({mode} mode) — first run downloads model weights…")
    import easyocr
    _reader = easyocr.Reader(languages, gpu=use_gpu)
    logger.info(f"EasyOCR initialised ({mode} mode)")
    return _reader


class OCRProcessor:
    """Extract text from image-based PDFs using EasyOCR + PyMuPDF."""

    def __init__(self, languages=None, use_gpu=False):
        self.reader = _get_reader(languages or ["en"], use_gpu)

    def _extract_from_image_array(self, image_array) -> str:
        try:
            result = self.reader.readtext(image_array)
            lines = [det[1] for det in result if det[2] > 0.3]
            return "\n".join(lines)
        except Exception as e:
            logger.error(f"OCR on image array failed: {e}")
            return ""

    def extract_from_pdf(self, pdf_path: str, dpi: int = 300) -> Tuple[Optional[str], Optional[str]]:
        """
        Render each page with PyMuPDF then run EasyOCR.
        Returns (extracted_text, error_message).
        """
        try:
            import numpy as np
            import fitz  # PyMuPDF

            logger.info(f"Opening PDF for OCR: {pdf_path}")
            doc = fitz.open(pdf_path)
            total_pages = len(doc)
            logger.info(f"OCR processing {total_pages} pages at {dpi} DPI")

            pages_text = []
            start = time.time()

            for page_num in range(total_pages):
                page = doc[page_num]
                zoom = dpi / 72
                mat = fitz.Matrix(zoom, zoom)
                pix = page.get_pixmap(matrix=mat)

                img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                if pix.n == 4:          # RGBA → RGB
                    img = img[:, :, :3]

                page_text = self._extract_from_image_array(img)
                pages_text.append(f"--- Page {page_num + 1} ---\n{page_text or '[No text detected]'}")
                logger.debug(f"Page {page_num + 1}/{total_pages} done")

            doc.close()
            logger.info(f"OCR completed in {time.time() - start:.2f}s")
            return ("\n".join(pages_text).strip(), None)

        except Exception as e:
            logger.error(f"OCR extraction failed: {e}")
            return (None, str(e))
