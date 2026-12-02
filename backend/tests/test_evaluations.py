from app.database.session import SessionLocal
from app.models import Documento, Evaluacion, Recomendacion, ResultadoCriterio
from tests.conftest import hacer_pdf

E = "/api/v1/evaluations"


def _crear_evaluacion(client, auth) -> int:
    pdf = hacer_pdf([[("Introducción", 18), ("Texto de prueba suficientemente largo para el documento.", 11)]])
    doc = client.post("/api/v1/documents", headers=auth, files={"file": ("a.pdf", pdf, "application/pdf")}).json()
    with SessionLocal() as db:
        ev = Evaluacion(documento_id=doc["id"], estado="completada", calificacion_general=3.5,
                        porcentaje_cumplimiento=70, observaciones_generales="Prueba")
        ev.resultados = [ResultadoCriterio(puntuacion=3.5, fortalezas=["a"], debilidades=["b"], evidencia=[{"pagina": 1, "cita": "x"}])]
        ev.recomendaciones = [Recomendacion(categoria="Metodología", problema="p", prioridad="Alta")]
        db.add(ev)
        db.commit()
        return ev.id


def test_lista_vacia_y_no_encontrada(client, auth):
    assert client.get(E, headers=auth).json() == []
    assert client.get(f"{E}/999", headers=auth).status_code == 404
    assert client.get(E).status_code == 401


def test_detalle_y_aislamiento(client, auth, auth2):
    eid = _crear_evaluacion(client, auth)
    lista = client.get(E, headers=auth).json()
    assert lista[0]["documento_nombre"] == "a.pdf" and lista[0]["es_estimacion"] is True
    det = client.get(f"{E}/{eid}", headers=auth).json()
    assert det["resultados"][0]["evidencia"][0]["pagina"] == 1 and det["recomendaciones"][0]["prioridad"] == "Alta"
    assert client.get(f"{E}/{eid}", headers=auth2).status_code == 404
    assert client.get(E, headers=auth2).json() == []


def test_borrar_documento_borra_sus_evaluaciones(client, auth):
    eid = _crear_evaluacion(client, auth)
    doc_id = client.get(E, headers=auth).json()[0]["documento_id"]
    assert client.delete(f"/api/v1/documents/{doc_id}", headers=auth).status_code == 204
    assert client.get(f"{E}/{eid}", headers=auth).status_code == 404
    with SessionLocal() as db:
        assert db.get(Documento, doc_id) is None
