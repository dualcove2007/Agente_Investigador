import json

from sqlalchemy.orm import Session

from app.llm import LLMError, get_provider, prompts
from app.models import Conversacion, Documento, Evaluacion, Mensaje
from app.rag.retriever import IndiceLexico

HISTORIAL = 10


def _contexto_evaluacion(ev: Evaluacion | None) -> str:
    if ev is None or ev.estado != "completada":
        return "(sin evaluación completada)"
    return json.dumps({
        "nota": ev.calificacion_general, "escala": [ev.escala_min, ev.escala_max],
        "criterios": [{"nombre": r.nombre_criterio, "puntuacion": r.puntuacion, "maximo": r.puntuacion_maxima,
                       "debilidades": r.debilidades[:3]} for r in ev.resultados],
        "recomendaciones": [{"prioridad": r.prioridad, "problema": r.problema} for r in ev.recomendaciones[:8]],
    }, ensure_ascii=False)


def responder(db: Session, conv: Conversacion, doc: Documento, ev: Evaluacion | None, pregunta: str, provider=None) -> Mensaje:
    """Guarda la pregunta, consulta al modelo con fragmentos del documento y guarda la respuesta."""
    previos = [{"role": m.rol, "content": m.contenido} for m in conv.mensajes[-HISTORIAL:]]
    chunks = IndiceLexico(doc.chunks).buscar(pregunta, 6)
    contexto = (f"{prompts.formatear_fragmentos(chunks)}\n<evaluacion>{_contexto_evaluacion(ev)}</evaluacion>\n\n"
                f"Pregunta del estudiante: {pregunta}")
    # el contexto solo viaja en el último mensaje; en el historial se guarda la pregunta limpia
    mensajes = previos + [{"role": "user", "content": contexto}]
    texto = (provider or get_provider()).complete(prompts.SIS_CHAT, mensajes, max_tokens=1500, temperature=0.4)
    if not texto.strip():
        raise LLMError("El asesor no devolvió respuesta. Inténtalo de nuevo.")
    conv.mensajes.append(Mensaje(rol="user", contenido=pregunta))
    resp = Mensaje(rol="assistant", contenido=texto.strip())
    conv.mensajes.append(resp)
    db.commit()
    db.refresh(resp)
    return resp
