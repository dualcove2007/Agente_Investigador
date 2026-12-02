import hashlib
import logging
from dataclasses import asdict

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.document_processing.errors import DocumentProcessingError
from app.document_processing.pdf_extractor import extract_pages
from app.document_processing.structure_detector import detect_structure
from app.document_processing.validators import validar_pdf
from app.models import Documento, DocumentoChunk, DocumentoEstructura, Usuario
from app.rag.chunker import build_chunks
from app.utils.files import eliminar_seguro, guardar_pdf, nombre_seguro

log = logging.getLogger(__name__)


def crear_desde_subida(db: Session, usuario: Usuario, nombre: str, contenido: bytes) -> Documento:
    s = get_settings()
    nombre = nombre_seguro(nombre)
    num_paginas = validar_pdf(nombre, contenido, s.max_upload_mb, s.max_pdf_pages)

    ruta = guardar_pdf(usuario.id, contenido)
    try:
        paginas, advertencias = extract_pages(contenido, s.ocr_lang)
        if sum(len(p.text.strip()) for p in paginas) < 20:
            raise DocumentProcessingError(
                "No se encontró texto legible en el documento (ni siquiera con OCR).", 422
            )
        secciones = detect_structure(paginas)
        chunks = build_chunks(paginas, secciones)

        doc = Documento(
            usuario_id=usuario.id,
            nombre_archivo=nombre,
            ruta_archivo=ruta,
            hash_sha256=hashlib.sha256(contenido).hexdigest(),
            tamano_bytes=len(contenido),
            num_paginas=num_paginas,
            requiere_ocr=any(p.used_ocr for p in paginas),
            advertencias=advertencias,
            estado_procesamiento="listo",
        )
        doc.chunks = [
            DocumentoChunk(indice=c.indice, pagina_inicio=c.pagina_inicio, pagina_fin=c.pagina_fin,
                           seccion=c.seccion, texto=c.texto)
            for c in chunks
        ]
        doc.estructura = DocumentoEstructura(secciones=[asdict(x) for x in secciones])
        db.add(doc)
        db.commit()
        db.refresh(doc)
        return doc
    except DocumentProcessingError:
        db.rollback()
        eliminar_seguro(ruta)
        raise
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        eliminar_seguro(ruta)
        log.exception("Fallo procesando PDF")
        raise DocumentProcessingError("No se pudo procesar el PDF.", 422) from exc


def eliminar_documento(db: Session, doc: Documento) -> None:
    eliminar_seguro(doc.ruta_archivo)
    db.delete(doc)
    db.commit()
