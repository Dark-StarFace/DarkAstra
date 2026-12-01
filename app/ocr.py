"""Local OCR for notification screenshots (Tesseract if available)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Union

from PIL import Image, ImageOps

ImageInput = Union[str, Path, Image.Image]


def ocr_available() -> bool:
    try:
        import pytesseract  # noqa: F401

        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def extract_text(image: ImageInput, lang: str = "eng") -> str:
    """
    OCR screenshot. Prefers eng; Indonesian digits/Rp still work with eng.
    Falls back to empty string if Tesseract missing.
    """
    try:
        import pytesseract
    except ImportError:
        return ""

    if isinstance(image, (str, Path)):
        img = Image.open(image)
    else:
        img = image

    # Preprocess: grayscale + autocontrast helps notif screenshots
    gray = ImageOps.grayscale(img)
    gray = ImageOps.autocontrast(gray)

    try:
        # Try ind+eng if traineddata exists; else eng
        for langs in (lang, "ind+eng", "eng"):
            try:
                text = pytesseract.image_to_string(gray, lang=langs)
                if text and text.strip():
                    return text.strip()
            except Exception:
                continue
        return ""
    except Exception:
        return ""


def ocr_status_message() -> str:
    if ocr_available():
        return "OCR Tesseract siap."
    return (
        "OCR belum tersedia (install Tesseract + pip install pytesseract). "
        "Paste teks notif tetap bisa dipakai."
    )
