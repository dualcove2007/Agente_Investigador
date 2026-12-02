from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned
from app.database.session import get_db
from app.llm import LLMError, ia_configurada
from app.models import Conversacion, Documento, Evaluacion, Usuario
from app.schemas.chat import ChatIn, ChatOut, ConversacionOut
from app.services import chat_service

router = APIRouter(prefix="/chat", tags=["asesoría"])


@router.post("", response_model=ChatOut)
def enviar(data: ChatIn, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    if not ia_configurada():
        raise HTTPException(503, "La IA no está configurada. Define LLM_API_KEY en el archivo .env y reinicia el backend.")
    ev: Evaluacion | None = None
    if data.conversacion_id is not None:
        conv = get_owned(db, Conversacion, data.conversacion_id, user)
        doc = db.get(Documento, conv.documento_id) if conv.documento_id else None
    else:
        if data.evaluacion_id is not None:
            ev = db.get(Evaluacion, data.evaluacion_id)
            if ev is None or ev.documento.usuario_id != user.id:
                raise HTTPException(404, "No encontrado.")
            doc = ev.documento
        else:
            doc = get_owned(db, Documento, data.documento_id, user)
        conv = Conversacion(usuario_id=user.id, documento_id=doc.id)
        db.add(conv)
        db.flush()
    if doc is None:
        raise HTTPException(404, "El documento de esta conversación ya no existe.")
    if ev is None:
        ev = db.scalar(select(Evaluacion).where(Evaluacion.documento_id == doc.id, Evaluacion.estado == "completada")
                       .order_by(Evaluacion.fecha_evaluacion.desc()))
    try:
        resp = chat_service.responder(db, conv, doc, ev, data.mensaje)
    except LLMError as exc:
        db.rollback()
        raise HTTPException(502, str(exc)) from exc
    return {"conversacion_id": conv.id, "respuesta": resp}


@router.get("/{conversacion_id}", response_model=ConversacionOut)
def historial(conversacion_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    conv = get_owned(db, Conversacion, conversacion_id, user)
    return {"conversacion_id": conv.id, "documento_id": conv.documento_id, "mensajes": conv.mensajes}
