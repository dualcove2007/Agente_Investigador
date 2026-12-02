from dataclasses import dataclass, field

import pymupdf

from app.document_processing.ocr import ocr_pagina, tesseract_disponible


@dataclass
class Line:
    text: str
    size: float | None = None  # None cuando viene de OCR
    bold: bool = False


@dataclass
class PageData:
    number: int
    text: str
    lines: list[Line] = field(default_factory=list)
    used_ocr: bool = False


def extract_pages(contenido: bytes, ocr_lang: str = "spa+eng", min_chars: int = 40) -> tuple[list[PageData], list[str]]:
    """Extrae texto página a página con tamaño de fuente por línea.

    Si una página casi no tiene texto seleccionable, se aplica OCR.
    Devuelve (páginas, advertencias).
    """
    doc = pymupdf.open(stream=contenido, filetype="pdf")
    pages: list[PageData] = []
    advertencias: list[str] = []
    try:
        for i, page in enumerate(doc, start=1):
            lines: list[Line] = []
            for block in page.get_text("dict")["blocks"]:
                if block.get("type") != 0:
                    continue
                for ln in block["lines"]:
                    spans = [s for s in ln["spans"] if s["text"].strip()]
                    if not spans:
                        continue
                    text = "".join(s["text"] for s in spans).strip()
                    size = max(s["size"] for s in spans)
                    bold = all((s["flags"] & 16) or "bold" in s["font"].lower() for s in spans)
                    lines.append(Line(text, round(size, 1), bool(bold)))
            text = "\n".join(l.text for l in lines)
            used_ocr = False

            if len(text.strip()) < min_chars:
                ocr_text = ocr_pagina(page, ocr_lang)
                if ocr_text is None:
                    if not tesseract_disponible():
                        advertencias.append(f"Página {i}: sin texto y Tesseract no está disponible para OCR.")
                elif len(ocr_text.strip()) > len(text.strip()):
                    text = ocr_text.strip()
                    lines = [Line(t.strip()) for t in text.splitlines() if t.strip()]
                    used_ocr = True
            pages.append(PageData(i, text, lines, used_ocr))
    finally:
        doc.close()
    return pages, advertencias
