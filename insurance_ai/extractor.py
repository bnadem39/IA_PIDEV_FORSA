"""
Medical Document Extractor
Handles PDF text extraction and OCR for images / scanned PDFs.
Dependencies: pypdf, pytesseract, Pillow (all listed in requirements.txt)
"""

import io
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class ExtractionResult:
    """Holds raw extracted text plus quality metadata."""
    text: str
    method: str                             # "pdf_text" | "ocr" | "pdf_ocr_fallback"
    page_count: int = 0
    ocr_confidence: Optional[float] = None  # 0.0 – 1.0, None when not applicable
    low_confidence: bool = False
    warnings: list[str] = field(default_factory=list)


def _extract_pdf_text(data: bytes) -> ExtractionResult:
    """Extract selectable text from a digital PDF using pypdf."""
    try:
        import pypdf  # type: ignore
    except ImportError:
        raise RuntimeError(
            "pypdf is required for PDF text extraction. "
            "Run: pip install pypdf"
        )

    reader = pypdf.PdfReader(io.BytesIO(data))
    pages = []
    for page in reader.pages:
        pages.append(page.extract_text() or "")

    text = "\n".join(pages).strip()
    return ExtractionResult(
        text=text,
        method="pdf_text",
        page_count=len(pages),
    )


def _extract_image_ocr(data: bytes, mime_type: str) -> ExtractionResult:
    """Run OCR on an image (or image-based PDF page)."""
    try:
        import pytesseract  # type: ignore
        from PIL import Image  # type: ignore
    except ImportError:
        raise RuntimeError(
            "pytesseract and Pillow are required for OCR. "
            "Run: pip install pytesseract Pillow"
        )

    # ---------- point pytesseract to the installed Tesseract binary ----------
    from config import TESSERACT_CMD
    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    image = Image.open(io.BytesIO(data))
    # Normalize mode for pytesseract (helps with paletted/CMYK scans)
    try:
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
    except Exception:
        pass
    # Use detailed output to capture per-word confidence
    try:
        ocr_data = pytesseract.image_to_data(
            image, output_type=pytesseract.Output.DICT, lang="fra+eng"
        )
        # Compute average confidence on non-empty words
        confs = [
            int(c)
            for c, txt in zip(ocr_data["conf"], ocr_data["text"])
            if txt.strip() and int(c) >= 0
        ]
        avg_conf = (sum(confs) / len(confs) / 100.0) if confs else 0.0
        text = pytesseract.image_to_string(image, lang="fra+eng").strip()
    except Exception as exc:
        raise RuntimeError(f"OCR failed: {exc}") from exc

    from config import OCR_CONFIDENCE_THRESHOLD

    low_conf = avg_conf < OCR_CONFIDENCE_THRESHOLD
    warnings = []
    if low_conf:
        warnings.append(
            f"OCR confidence {avg_conf:.0%} is below threshold "
            f"{OCR_CONFIDENCE_THRESHOLD:.0%}. Manual review recommended."
        )

    return ExtractionResult(
        text=text,
        method="ocr",
        page_count=1,
        ocr_confidence=round(avg_conf, 3),
        low_confidence=low_conf,
        warnings=warnings,
    )


def _is_pdf_digital(data: bytes) -> bool:
    """Heuristic: PDF is 'digital' if pypdf extracts at least 50 chars."""
    try:
        import pypdf  # type: ignore

        reader = pypdf.PdfReader(io.BytesIO(data))
        for page in reader.pages:
            txt = page.extract_text() or ""
            if len(txt.strip()) > 50:
                return True
        return False
    except Exception:
        return False


def extract_document(data: bytes, mime_type: str, filename: str) -> ExtractionResult:
    """
    Main entry point.
    Dispatches to the right extraction strategy based on MIME type.
    Raises RuntimeError on unrecoverable failure.
    """
    mime = mime_type.lower()

    if mime == "application/pdf":
        if _is_pdf_digital(data):
            logger.info(f"[extract] Digital PDF detected — using text extraction: {filename}")
            result = _extract_pdf_text(data)
            if len(result.text) < 50:
                # Fallback to OCR if extracted text is too sparse
                logger.warning(
                    "[extract] PDF text extraction returned sparse content — "
                    "falling back to OCR (first page only)."
                )
                try:
                    result = _scanned_pdf_to_ocr(data)
                    result.warnings.append(
                        "PDF text extraction returned sparse content; OCR fallback applied."
                    )
                except Exception as exc:
                    result.warnings.append(f"OCR fallback failed: {exc}")
        else:
            logger.info(f"[extract] Scanned/image PDF detected — using OCR: {filename}")
            result = _scanned_pdf_to_ocr(data)
    elif mime.startswith("image/"):
        logger.info(f"[extract] Image file — using OCR: {filename}")
        result = _extract_image_ocr(data, mime)
    else:
        raise ValueError(f"Unsupported MIME type for extraction: {mime_type}")

    if not result.text.strip():
        raise RuntimeError("Extraction produced empty text. Check the uploaded file.")

    return result


def _scanned_pdf_to_ocr(data: bytes) -> ExtractionResult:
    """
    Convert a scanned PDF to images and OCR each page.
    Uses pdf2image when available; falls back to PyMuPDF (pymupdf) rasterization.
    """
    def _aggregate_page_results(page_results: list[ExtractionResult], page_count: int, extra_warnings: list[str]) -> ExtractionResult:
        all_text = [r.text for r in page_results]
        all_confs = [r.ocr_confidence for r in page_results if r.ocr_confidence is not None]
        avg_conf = (sum(all_confs) / len(all_confs)) if all_confs else None

        from config import OCR_CONFIDENCE_THRESHOLD
        low_conf = avg_conf is not None and avg_conf < OCR_CONFIDENCE_THRESHOLD
        warnings: list[str] = list(extra_warnings)
        if low_conf:
            warnings.append(
                f"Average OCR confidence {avg_conf:.0%} is below threshold. "
                "Manual review recommended."
            )

        return ExtractionResult(
            text="\n".join(all_text).strip(),
            method="pdf_ocr_fallback",
            page_count=page_count,
            ocr_confidence=round(avg_conf, 3) if avg_conf is not None else None,
            low_confidence=low_conf,
            warnings=warnings,
        )

    # 1) Preferred path: pdf2image (requires Poppler)
    try:
        from pdf2image import convert_from_bytes  # type: ignore

        images = convert_from_bytes(data, dpi=200)
        page_results: list[ExtractionResult] = []
        for img in images:
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            page_results.append(_extract_image_ocr(buf.getvalue(), "image/png"))

        return _aggregate_page_results(
            page_results=page_results,
            page_count=len(images),
            extra_warnings=[],
        )
    except ImportError as exc:
        logger.warning("[extract] pdf2image not installed; trying PyMuPDF fallback (%s)", exc)
    except Exception as exc:
        # Common case on Windows: Poppler missing or pdf2image backend error
        logger.warning("[extract] pdf2image conversion failed; trying PyMuPDF fallback (%s)", exc)

    # 2) Fallback: PyMuPDF (pure pip; no Poppler needed)
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=data, filetype="pdf")
        page_results = []
        # Render at ~200dpi (72 * 2.8)
        matrix = fitz.Matrix(2.8, 2.8)
        for page in doc:
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            page_results.append(_extract_image_ocr(pix.tobytes("png"), "image/png"))
        doc.close()

        return _aggregate_page_results(
            page_results=page_results,
            page_count=len(page_results),
            extra_warnings=["Scanned PDF rasterized via PyMuPDF fallback (no Poppler)."],
        )
    except ImportError as exc:
        raise RuntimeError(
            "Scanned PDF OCR requires either (a) pdf2image + Poppler, or (b) pymupdf. "
            "Install missing deps with: pip install pdf2image pymupdf pypdf"
        ) from exc
