import io
import logging
import shutil

import pytesseract
from PIL import Image

log = logging.getLogger(__name__)


def tesseract_disponible() -> bool:
    return shutil.which("tesseract") is not None


def ocr_pagina(page, lang: str = "spa+eng", dpi: int = 200) -> str | None:
    """OCR de una página de PyMuPDF. Devuelve None si Tesseract no está disponible."""
    if not tesseract_disponible():
        return None
    pix = page.get_pixmap(dpi=dpi)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    try:
        return pytesseract.image_to_string(img, lang=lang)
    except pytesseract.TesseractError:
        log.warning("Idioma %s no disponible en Tesseract; se usa 'eng'", lang)
        return pytesseract.image_to_string(img, lang="eng")
