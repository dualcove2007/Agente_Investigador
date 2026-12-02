import pymupdf

from app.document_processing.errors import DocumentProcessingError


def validar_pdf(nombre: str, contenido: bytes, max_mb: int, max_paginas: int) -> int:
    """Valida el PDF y devuelve su número de páginas. Lanza DocumentProcessingError si no es válido."""
    if not nombre.lower().endswith(".pdf"):
        raise DocumentProcessingError("El archivo debe tener formato PDF.")
    if len(contenido) == 0:
        raise DocumentProcessingError("El archivo está vacío.")
    if len(contenido) > max_mb * 1024 * 1024:
        raise DocumentProcessingError(f"El archivo supera el máximo de {max_mb} MB.", 413)
    if not contenido.startswith(b"%PDF-"):
        raise DocumentProcessingError("El archivo no es un PDF válido.")
    try:
        doc = pymupdf.open(stream=contenido, filetype="pdf")
    except Exception as exc:  # noqa: BLE001
        raise DocumentProcessingError("El PDF está corrupto y no se pudo abrir.") from exc
    try:
        if doc.needs_pass:
            raise DocumentProcessingError("El PDF está protegido con contraseña.")
        if doc.page_count == 0:
            raise DocumentProcessingError("El PDF no tiene páginas.")
        if doc.page_count > max_paginas:
            raise DocumentProcessingError(f"El PDF supera el máximo de {max_paginas} páginas.")
        return doc.page_count
    finally:
        doc.close()
