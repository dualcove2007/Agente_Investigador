import logging
import threading

from sqlalchemy.orm import Session

from app.agents.base import AgenteError
from app.agents.evaluadores import evaluar_apa, evaluar_area, evaluar_criterio
from app.agents.schemas import SalidaSintesis
from app.database.session import SessionLocal
from app.evaluators.default_rubric import ESCALA_ESTANDAR, RUBRICA_ESTANDAR, CriterioSnap
from app.evaluators.scoring import ItemNota, calcular_nota
from app.core.config import get_settings
from app.llm import LLMError, get_provider, prompts
from app.models import (Evaluacion, EvaluacionAgente, EvaluacionApa, Recomendacion, ResultadoCriterio, Rubrica)
from app.rag.contexto import contexto_documento
from app.rag.retriever import IndiceLexico

log = logging.getLogger(__name__)
AREAS = ("metodologia", "redaccion", "tecnologico")
MAX_RECOMENDACIONES = 10  # las de mayor impacto; las de prioridad Baja son opcionales
# Evita que varias evaluaciones simultáneas consuman juntas la cuota gratuita de IA.
_EVALUACION_LOCK = threading.Lock()
_ORDEN = {"Crítica": 0, "Alta": 1, "Media": 2, "Baja": 3}


def procesar_evaluacion(eval_id: int, instrucciones: str | None = None) -> None:
    """Tarea en segundo plano: abre su propia sesión y deja la evaluación en 'completada' o 'error'."""
    with SessionLocal() as db:
        ev = db.get(Evaluacion, eval_id)
        if ev is None:
            return
        try:
            # Una sola evaluación a la vez por proceso/backend. Las tareas adicionales
            # esperan aquí y no compiten por los tokens por minuto del mismo proveedor.
            with _EVALUACION_LOCK:
                db.refresh(ev)
                if ev.estado != "procesando":
                    return
                _ejecutar(db, ev, get_provider(), instrucciones)
        except (LLMError, AgenteError) as exc:
            _fallar(db, eval_id, str(exc))
        except Exception:  # noqa: BLE001
            log.exception("Fallo inesperado evaluando %s", eval_id)
            _fallar(db, eval_id, "Ocurrió un error inesperado al evaluar el documento.")


def _fallar(db: Session, eval_id: int, mensaje: str) -> None:
    db.rollback()
    ev = db.get(Evaluacion, eval_id)
    if ev is not None:
        ev.estado, ev.error = "error", mensaje[:300]
        db.commit()


def _criterios(db: Session, ev: Evaluacion) -> tuple[list[CriterioSnap], float, float]:
    r = db.get(Rubrica, ev.rubrica_id) if ev.rubrica_id else None
    if r is None:
        return RUBRICA_ESTANDAR, *ESCALA_ESTANDAR
    return ([CriterioSnap(c.id, c.nombre_criterio, c.descripcion, c.ponderacion, c.puntuacion_maxima) for c in r.criterios],
            r.escala_min, r.escala_max)


def _limite_contexto(provider) -> int:
    """Caracteres máximos del documento completo que se envían a cada agente (0 = solo fragmentos)."""
    # Groq (plan gratuito) limita los tokens por minuto: con él como principal se trabaja con fragmentos.
    if getattr(provider, "name", "") == "groq":
        return 0
    return get_settings().llm_context_max_chars


def _ejecutar(db: Session, ev: Evaluacion, provider, instrucciones: str | None) -> None:
    indice = IndiceLexico(ev.documento.chunks)
    doc_completo = contexto_documento(ev.documento.chunks, _limite_contexto(provider))
    log.info("Evaluación %s con %s", ev.id,
             f"documento completo ({len(doc_completo)} caracteres)" if doc_completo else "fragmentos seleccionados")
    criterios, esc_min, esc_max = _criterios(db, ev)

    filas, items = [], []
    for c in criterios:
        r = evaluar_criterio(provider, indice, c, instrucciones, doc_completo)
        filas.append(ResultadoCriterio(criterio_id=c.id, nombre_criterio=c.nombre, ponderacion=c.ponderacion,
                                       puntuacion_maxima=c.maximo, **r))
        items.append(ItemNota(r["puntuacion"], c.maximo, c.ponderacion))
    nota, pct = calcular_nota(items, esc_min, esc_max)  # la nota la calcula el código, no el modelo

    areas = {a: evaluar_area(provider, indice, a, instrucciones, doc_completo) for a in AREAS}
    apa = evaluar_apa(provider, indice, instrucciones, doc_completo)
    resumen = {
        "nota": round(nota, 2), "escala": [esc_min, esc_max], "cumplimiento_pct": round(pct, 1),
        "criterios": [{"nombre": f.nombre_criterio, "puntuacion": f.puntuacion, "maximo": f.puntuacion_maxima,
                       "debilidades": f.debilidades[:2]} for f in filas],
        "areas": {a: {"puntuacion": o.puntuacion, "debilidades": o.debilidades[:3], "faltantes": o.faltantes[:3]} for a, o in areas.items()},
        "apa": {"puntuacion": apa.puntuacion, "hallazgos": [h.descripcion for h in apa.hallazgos[:4]]},
    }
    # La síntesis se construye localmente a partir de los resultados ya validados.
    # Así se ahorra una llamada adicional al modelo sin perder el resumen final.
    fortalezas = list(dict.fromkeys(
        [x for f in filas for x in f.fortalezas] +
        [x for o in areas.values() for x in o.fortalezas]
    ))[:5]
    debilidades = list(dict.fromkeys(
        [x for f in filas for x in f.debilidades] +
        [x for o in areas.values() for x in o.debilidades]
    ))[:5]
    faltantes = list(dict.fromkeys(x for o in areas.values() for x in o.faltantes))[:5]
    sint = SalidaSintesis(
        observaciones_generales=(
            f"La evaluación obtuvo {nota:.2f} en una escala de {esc_min:g} a {esc_max:g} "
            f"({pct:.1f}% de cumplimiento). La calificación es una estimación basada en "
            + ("la lectura del documento completo" if doc_completo else "fragmentos seleccionados del documento")
            + " y debe revisarse junto con las evidencias y recomendaciones. Limitaciones: "
            + ("no se comprobó que las fuentes citadas existan y la revisión de citas y referencias depende de la calidad del texto extraído del PDF."
               if doc_completo else
               "se evaluó con fragmentos seleccionados, por lo que algunos elementos podrían estar en partes no revisadas (la confianza de cada criterio lo refleja); "
               "tampoco se comprobó que las fuentes citadas existan, ni se cruzaron por completo citas y referencias.")
        ),
        fortalezas=fortalezas, debilidades=debilidades, faltantes=faltantes,
    )

    # todo se guarda de una vez: si algo falló antes, no queda una evaluación a medias
    ev.resultados = filas
    ev.apa = EvaluacionApa(puntuacion=apa.puntuacion, resultados=[h.model_dump() for h in apa.hallazgos],
                           referencias_observadas=apa.referencias_observadas, observaciones=apa.observaciones)
    ev.agentes = [EvaluacionAgente(agente=a, puntuacion=o.puntuacion, salida=o.model_dump()) for a, o in areas.items()]
    ev.agentes.append(EvaluacionAgente(agente="sintesis", salida=sint.model_dump()))
    recs = sorted((r for o in areas.values() for r in o.recomendaciones), key=lambda r: _ORDEN.get(r.prioridad, 2))
    ev.recomendaciones = [Recomendacion(**r.model_dump()) for r in recs[:MAX_RECOMENDACIONES]]
    ev.calificacion_general, ev.porcentaje_cumplimiento = nota, pct
    ev.escala_min, ev.escala_max = esc_min, esc_max
    ev.observaciones_generales = sint.observaciones_generales
    ev.modelo_ia, ev.version_prompts = getattr(provider, "model", None), prompts.VERSION
    ev.es_estimacion, ev.estado, ev.error = True, "completada", None
    db.commit()
