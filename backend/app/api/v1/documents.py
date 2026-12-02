from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned
from app.core.config import get_settings
from app.database.session import get_db
from app.document_processing.errors import DocumentProcessingError
from app.models import Documento, Usuario
from app.schemas.document import ChunkOut, DocumentDetail, DocumentOut, SectionOut
from app.services import document_service
from app.utils.audit import registrar

router = APIRouter(prefix="/documents", tags=["documentos"])


@router.post("", response_model=DocumentOut, status_code=201)
async def subir(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db),
                user: Usuario = Depends(get_current_user)):
    limite = get_settings().max_upload_mb * 1024 * 1024
    contenido = await file.read(limite + 1)  # no se lee más de lo permitido
    try:
        doc = document_service.crear_desde_subida(db, user, file.filename or "documento.pdf", contenido)
    except DocumentProcessingError as exc:
        registrar(db, "subida_rechazada", request, user.id, motivo=str(exc))
        raise HTTPException(exc.status_code, str(exc)) from exc
    registrar(db, "subida_documento", request, user.id, documento_id=doc.id)
    return doc


@router.get("", response_model=list[DocumentOut])
def listar(db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    q = select(Documento).where(Documento.usuario_id == user.id).order_by(Documento.fecha_carga.desc())
    return db.scalars(q).all()


@router.get("/{doc_id}", response_model=DocumentDetail)
def detalle(doc_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    doc = get_owned(db, Documento, doc_id, user)
    secciones = [SectionOut(**s) for s in (doc.estructura.secciones if doc.estructura else [])]
    return DocumentDetail(**DocumentOut.model_validate(doc).model_dump(), secciones=secciones, num_chunks=len(doc.chunks))


@router.get("/{doc_id}/chunks", response_model=list[ChunkOut])
def fragmentos(doc_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    return get_owned(db, Documento, doc_id, user).chunks


@router.delete("/{doc_id}", status_code=204)
def eliminar(doc_id: int, request: Request, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    doc = get_owned(db, Documento, doc_id, user)
    document_service.eliminar_documento(db, doc)
    registrar(db, "eliminar_documento", request, user.id, documento_id=doc_id)
