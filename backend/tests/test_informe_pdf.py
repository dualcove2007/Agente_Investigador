import pymupdf

from app.database.session import SessionLocal
from app.models import Evaluacion, EvaluacionApa, EvaluacionAgente, Recomendacion, ResultadoCriterio
from app.reports.evaluacion_pdf import generar_informe_pdf
from tests.conftest import hacer_pdf

E = "/api/v1/evaluations"


def _evaluacion(client, auth, estado="completada") -> int:
    pdf = hacer_pdf([[("Introducción", 18), ("Texto de prueba suficientemente largo para el documento.", 11)]])
    doc = client.post("/api/v1/documents", headers=auth, files={"file": ("Mi trabajo ñandú.pdf", pdf, "application/pdf")}).json()
    with SessionLocal() as db:
        ev = Evaluacion(documento_id=doc["id"], estado=estado, calificacion_general=3.8, porcentaje_cumplimiento=76,
                        observaciones_generales="Buen trabajo, con áreas por mejorar & ajustar <b>formato</b>.")
        ev.resultados = [ResultadoCriterio(
            nombre_criterio="Planteamiento del problema", ponderacion=20, puntuacion_maxima=5, puntuacion=4,
            justificacion="Problema bien delimitado.", fortalezas=["Claridad"], debilidades=["Falta contexto"],
            evidencia=[{"pagina": 2, "cita": "El problema es «complejo»"}], recomendaciones="Agregar contexto.",
            nivel_confianza="baja")]
        ev.recomendaciones = [
            Recomendacion(categoria="APA", problema="Citas sin año", prioridad="Baja", solucion="Añadir año"),
            Recomendacion(categoria="Metodología", problema="Sin población", prioridad="Crítica",
                          evidencia="pág. 3", explicacion="Se requiere", solucion="Definir población",
                          ejemplo_mejora="La población es...")]
        ev.apa = EvaluacionApa(puntuacion=70, resultados=[{"categoria": "Citas", "estado": "posible", "descripcion": "Revisar"}],
                               observaciones="Referencias incompletas")
        ev.agentes = [EvaluacionAgente(agente="metodologia", puntuacion=65, salida={}),
                      EvaluacionAgente(agente="sintesis", puntuacion=None,
                                       salida={"fortalezas": ["Buena estructura"], "debilidades": ["Poca teoría"],
                                               "faltantes": ["Marco teórico"]})]
        db.add(ev)
        db.commit()
        return ev.id


def _texto(pdf: bytes) -> str:
    with pymupdf.open(stream=pdf, filetype="pdf") as d:
        return "\n".join(p.get_text() for p in d)


def test_descarga_informe_pdf_completo(client, auth):
    eid = _evaluacion(client, auth)
    r = client.get(f"{E}/{eid}/report.pdf", headers=auth)
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert "attachment" in r.headers["content-disposition"] and ".pdf" in r.headers["content-disposition"]
    assert r.content.startswith(b"%PDF")
    t = _texto(r.content)
    for esperado in ("Informe de evaluación", "3.8", "Buena estructura", "Marco teórico", "Planteamiento del problema",
                     "Falta contexto", "pág. 2", "Citas", "Referencias incompletas", "Sin población", "Plan de mejora",
                     "<b>formato</b>"):
        assert esperado in t, esperado
    # la prioridad Crítica va antes que la Baja
    assert t.index("Sin población") < t.index("Citas sin año")


def test_informe_requiere_sesion_propiedad_y_estado(client, auth, auth2):
    eid = _evaluacion(client, auth)
    assert client.get(f"{E}/{eid}/report.pdf").status_code == 401
    assert client.get(f"{E}/{eid}/report.pdf", headers=auth2).status_code == 404
    assert client.get(f"{E}/999/report.pdf", headers=auth).status_code == 404
    en_curso = _evaluacion(client, auth, estado="procesando")
    assert client.get(f"{E}/{en_curso}/report.pdf", headers=auth).status_code == 409


def test_informe_con_datos_minimos_y_caracteres_raros():
    pdf = generar_informe_pdf({"documento_nombre": "x → y ≥ z", "resultados": [], "recomendaciones": []})
    assert pdf.startswith(b"%PDF")
