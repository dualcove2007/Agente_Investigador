import unicodedata

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_owned
from app.database.session import get_db
from app.llm import ia_configurada
from app.models import Documento, Evaluacion, Rubrica, Usuario
from app.reports.evaluacion_pdf import generar_informe_pdf
from app.schemas.evaluation import EvaluacionCrear, EvaluacionDetalle, EvaluacionResumen
from app.services.evaluation_service import procesar_evaluacion

router = APIRouter(prefix="/evaluations", tags=["evaluaciones"])


def _resumen(ev: Evaluacion) -> dict:
    return {**{c: getattr(ev, c) for c in (
        "id", "documento_id", "estado", "calificacion_general", "porcentaje_cumplimiento",
        "escala_min", "escala_max", "es_estimacion", "fecha_evaluacion", "error")},
        "documento_nombre": ev.documento.nombre_archivo}


@router.post("", response_model=EvaluacionResumen, status_code=202)
def crear(data: EvaluacionCrear, tareas: BackgroundTasks, db: Session = Depends(get_db),
          user: Usuario = Depends(get_current_user)):
    """Inicia la evaluación en segundo plano; consulta GET /evaluations/{id} hasta que termine."""
    doc = get_owned(db, Documento, data.documento_id, user)
    if data.rubrica_id is not None:
        get_owned(db, Rubrica, data.rubrica_id, user)
    if not ia_configurada():
        raise HTTPException(503, "La IA no está configurada. Define LLM_API_KEY en el archivo .env y reinicia el backend.")
    en_curso = db.scalar(select(Evaluacion.id).where(Evaluacion.documento_id == doc.id, Evaluacion.estado == "procesando"))
    if en_curso is not None:
        raise HTTPException(409, "Este documento ya se está evaluando. Espera a que termine.")
    ev = Evaluacion(documento_id=doc.id, rubrica_id=data.rubrica_id, estado="procesando",
                    instrucciones=data.instrucciones, es_estimacion=True)
    db.add(ev)
    db.commit()
    db.refresh(ev)
    tareas.add_task(procesar_evaluacion, ev.id, data.instrucciones)
    return _resumen(ev)


@router.get("", response_model=list[EvaluacionResumen])
def listar(db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    q = (select(Evaluacion).join(Documento).where(Documento.usuario_id == user.id)
         .order_by(Evaluacion.fecha_evaluacion.desc()))
    return [_resumen(e) for e in db.scalars(q).all()]


def _detalle(ev: Evaluacion) -> dict:
    por_agente = {a.agente: a for a in ev.agentes}
    sint = por_agente["sintesis"].salida if "sintesis" in por_agente else {}
    subnotas = {a: por_agente[a].puntuacion for a in ("metodologia", "redaccion", "tecnologico") if a in por_agente}
    if ev.apa:
        subnotas["apa"] = ev.apa.puntuacion
    apa = ({"puntuacion": ev.apa.puntuacion, "hallazgos": ev.apa.resultados, "observaciones": ev.apa.observaciones}
           if ev.apa else None)
    return {**_resumen(ev), "observaciones_generales": ev.observaciones_generales,
            "fortalezas": sint.get("fortalezas", []), "debilidades": sint.get("debilidades", []),
            "faltantes": sint.get("faltantes", []), "subnotas": subnotas, "apa": apa,
            "resultados": ev.resultados, "recomendaciones": ev.recomendaciones}


def _propia(db: Session, eval_id: int, user: Usuario) -> Evaluacion:
    ev = db.get(Evaluacion, eval_id)
    if ev is None or ev.documento.usuario_id != user.id:
        raise HTTPException(404, "No encontrado.")
    return ev


@router.get("/{eval_id}", response_model=EvaluacionDetalle)
def detalle(eval_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    return _detalle(_propia(db, eval_id, user))


@router.get("/{eval_id}/report.pdf")
def informe_pdf(eval_id: int, db: Session = Depends(get_db), user: Usuario = Depends(get_current_user)):
    """Informe PDF completo: resumen, rúbrica, APA, recomendaciones y plan de mejora."""
    ev = _propia(db, eval_id, user)
    if ev.estado != "completada":
        raise HTTPException(409, "La evaluación aún no está completada.")
    pdf = generar_informe_pdf(_detalle(ev))
    base = ev.documento.nombre_archivo.rsplit(".", 1)[0]
    ascii_base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()  # cabecera HTTP: solo ASCII
    nombre = "".join(c if c.isalnum() or c in "-_" else "_" for c in ascii_base)[:60] or "evaluacion"
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="informe_{nombre}.pdf"'})
