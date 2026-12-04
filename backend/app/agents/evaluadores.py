import re

from app.agents.base import ejecutar
from app.agents.evidencia import verificar_evidencia
from app.agents.schemas import SalidaApa, SalidaArea, SalidaCriterio, SalidaCriterios, SalidaRevision, SalidaSintesis
from app.core.config import get_settings
from app.llm import prompts
from app.rag.contexto import indice_secciones
from app.rag.retriever import IndiceLexico

_CITA_EN_TEXTO = r"\([A-ZÁÉÍÓÚÑ][^()]{1,60},?\s(?:19|20)\d{2}[a-z]?\)"


def _resultado_criterio(out, c, chunks) -> dict:
    evidencia, descartadas = verificar_evidencia(out.evidencia, chunks)
    confianza = out.nivel_confianza
    if descartadas or not evidencia:
        confianza = "baja" if not evidencia else ("media" if confianza == "alta" else confianza)
    puntuacion = min(max(out.puntuacion, 0), c.maximo)
    return {"puntuacion": puntuacion, "porcentaje": puntuacion / c.maximo * 100, "justificacion": out.justificacion,
            "fortalezas": out.fortalezas[:6], "debilidades": out.debilidades[:6], "evidencia": evidencia,
            "recomendaciones": out.recomendacion, "nivel_confianza": confianza}


def evaluar_criterio(provider, indice: IndiceLexico, c, instrucciones: str | None, doc_completo: str | None = None) -> dict:
    # Con documento completo, las citas se verifican contra todos los fragmentos.
    chunks = indice.chunks if doc_completo else indice.buscar(f"{c.nombre} {c.descripcion or ''}", min(get_settings().rag_top_k, 4))
    out = ejecutar(provider, prompts.SIS_CRITERIO, prompts.prompt_criterio(c, chunks, instrucciones, doc_completo, indice_secciones(indice.chunks)), SalidaCriterio)
    return _resultado_criterio(out, c, chunks)


def evaluar_criterios(provider, indice: IndiceLexico, criterios, instrucciones: str | None, doc_completo: str) -> list[dict]:
    """Todos los criterios en UNA llamada con el documento completo (las citas se verifican contra todo el texto)."""
    out = ejecutar(provider, prompts.SIS_CRITERIOS,
                   prompts.prompt_criterios(criterios, instrucciones, doc_completo, indice_secciones(indice.chunks)),
                   SalidaCriterios, max_tokens=8000)
    por_indice = {}
    for item in out.criterios:
        por_indice.setdefault(item.indice, item)
    resultados = []
    for n, c in enumerate(criterios, 1):
        item = por_indice.get(n)
        if item is None:  # el modelo omitió un criterio: se evalúa solo ese, nunca se inventa una nota
            resultados.append(evaluar_criterio(provider, indice, c, instrucciones, doc_completo))
        else:
            resultados.append(_resultado_criterio(item, c, indice.chunks))
    return resultados


def revisar_areas_y_apa(provider, indice: IndiceLexico, instrucciones: str | None, doc_completo: str) -> SalidaRevision:
    """Metodología, redacción, componente tecnológico y APA en UNA llamada con el documento completo."""
    refs = indice.por_seccion(r"referenc|bibliograf", 6)
    out = ejecutar(provider, prompts.SIS_REVISION,
                   prompts.prompt_revision(instrucciones, doc_completo, indice_secciones(indice.chunks), bool(refs)),
                   SalidaRevision, max_tokens=12000)
    for area in (out.metodologia, out.redaccion, out.tecnologico):
        area.puntuacion = min(max(area.puntuacion, 0), 100)
        area.recomendaciones = area.recomendaciones[:5]
    out.apa.puntuacion = min(max(out.apa.puntuacion, 0), 100)
    return out


def evaluar_area(provider, indice: IndiceLexico, area: str, instrucciones: str | None, doc_completo: str | None = None) -> SalidaArea:
    chunks = indice.chunks if doc_completo else indice.buscar(prompts.AREAS[area]["consulta"], min(get_settings().rag_top_k, 4))
    out = ejecutar(provider, prompts.SIS_AREA, prompts.prompt_area(area, chunks, instrucciones, doc_completo, indice_secciones(indice.chunks)), SalidaArea)
    out.puntuacion = min(max(out.puntuacion, 0), 100)
    out.recomendaciones = out.recomendaciones[:5]
    return out


def evaluar_apa(provider, indice: IndiceLexico, instrucciones: str | None, doc_completo: str | None = None) -> SalidaApa:
    refs = indice.por_seccion(r"referenc|bibliograf", 6)
    if doc_completo:
        chunks = indice.chunks
    else:
        en_texto = [c for c in indice.chunks if c not in refs and re.search(_CITA_EN_TEXTO, c.texto)][:3]
        chunks = en_texto + refs if (refs or en_texto) else indice.buscar("referencias citas autor año", 4)
    out = ejecutar(provider, prompts.SIS_APA, prompts.prompt_apa(chunks, bool(refs), instrucciones, doc_completo, indice_secciones(indice.chunks)), SalidaApa)
    out.puntuacion = min(max(out.puntuacion, 0), 100)
    return out


def sintetizar(provider, resumen: dict) -> SalidaSintesis:
    return ejecutar(provider, prompts.SIS_SINTESIS, prompts.prompt_sintesis(resumen), SalidaSintesis, max_tokens=1200)
