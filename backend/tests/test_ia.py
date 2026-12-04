import pytest

from app.agents.base import AgenteError, ejecutar, extraer_json
from app.agents.evidencia import verificar_evidencia
from app.agents.schemas import Evidencia, SalidaCriterio
from app.database.session import SessionLocal
from app.models import Evaluacion
from app.rag.retriever import IndiceLexico
from tests.conftest import hacer_pdf
from tests.fakes import FakeProvider

E = "/api/v1/evaluations"


class C:  # fragmento mínimo
    def __init__(self, i, texto, pag=1, sec=None):
        self.indice, self.texto, self.pagina_inicio, self.pagina_fin, self.seccion = i, texto, pag, pag, sec


@pytest.fixture
def ia(monkeypatch):
    """Activa la IA con un proveedor falso."""
    fake = FakeProvider()
    monkeypatch.setattr("app.api.v1.evaluations.ia_configurada", lambda: True)
    monkeypatch.setattr("app.api.v1.chat.ia_configurada", lambda: True)
    monkeypatch.setattr("app.services.evaluation_service.get_provider", lambda: fake)
    monkeypatch.setattr("app.services.chat_service.get_provider", lambda: fake)
    return fake


def _doc(client, auth) -> int:
    pdf = hacer_pdf([[("Introducción", 18), ("Texto de prueba suficientemente largo para el documento.", 11)]])
    return client.post("/api/v1/documents", headers=auth, files={"file": ("a.pdf", pdf, "application/pdf")}).json()["id"]


# ---------- utilidades ----------
def test_extraer_json_tolera_bloques_de_codigo():
    assert extraer_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extraer_json('Claro: {"a": 1} listo') == {"a": 1}
    with pytest.raises(ValueError):
        extraer_json("sin json")


def test_ejecutar_reintenta_una_vez_y_luego_falla():
    respuestas = iter(["no es json", '{"puntuacion": "3,5"}'])
    p = FakeProvider({"criterio": lambda s, m: next(respuestas)})
    assert ejecutar(p, "[agente:criterio]", "x", SalidaCriterio).puntuacion == 3.5
    assert len(p.llamadas) == 2
    malo = FakeProvider({"criterio": "basura"})
    with pytest.raises(AgenteError):
        ejecutar(malo, "[agente:criterio]", "x", SalidaCriterio)


def test_evidencia_inventada_se_descarta_y_la_real_corrige_la_pagina():
    chunks = [C(0, "El objetivo general es diseñar un sistema web.", pag=7)]
    ok, desc = verificar_evidencia(
        [Evidencia(pagina=99, cita="objetivo general es diseñar un sistema"), Evidencia(pagina=1, cita="frase que no existe en el texto")], chunks)
    assert ok == [{"pagina": 7, "cita": "objetivo general es diseñar un sistema"}] and desc == 1


def test_retriever_prioriza_el_fragmento_relevante():
    chunks = [C(0, "La metodología usa encuestas y entrevistas a la muestra."), C(1, "Agradecimientos a mi familia."),
              C(2, "El cronograma tiene doce semanas.")]
    assert IndiceLexico(chunks).buscar("metodología encuestas muestra", 1)[0].indice == 0


# ---------- API ----------
def test_crear_evaluacion_flujo_completo(client, auth, ia):
    r = client.post(E, headers=auth, json={"documento_id": _doc(client, auth), "instrucciones": "Es un anteproyecto"})
    assert r.status_code == 202
    d = client.get(f"{E}/{r.json()['id']}", headers=auth).json()  # la tarea en segundo plano ya corrió
    assert d["estado"] == "completada" and d["es_estimacion"] is True
    assert d["calificacion_general"] == pytest.approx(4.0) and d["porcentaje_cumplimiento"] == pytest.approx(80)
    assert len(d["resultados"]) == 6 and d["resultados"][0]["nombre_criterio"] == "Planteamiento del problema"
    assert d["resultados"][0]["evidencia"][0]["pagina"] == 1 and d["resultados"][0]["nivel_confianza"] == "alta"
    assert d["subnotas"] == {"apa": 60, "metodologia": 70, "redaccion": 70, "tecnologico": 70}
    assert d["recomendaciones"][0]["prioridad"] == "Alta" and d["apa"]["hallazgos"][0]["estado"] == "posible"
    assert "La evaluación obtuvo" in d["observaciones_generales"] and d["fortalezas"] == ["f"]
    assert any("anteproyecto" in m["content"] for _, ms in ia.llamadas for m in ms)


def test_usa_la_rubrica_elegida(client, auth, ia):
    rub = client.post("/api/v1/rubrics", headers=auth, json={"nombre": "R", "escala_min": 1, "escala_max": 7,
        "criterios": [{"nombre_criterio": "Único", "ponderacion": 100, "puntuacion_maxima": 10}]}).json()
    ia.respuestas["criterios"] = '{"criterios": [{"indice": 1, "puntuacion": 5, "evidencia": []}]}'
    ev = client.post(E, headers=auth, json={"documento_id": _doc(client, auth), "rubrica_id": rub["id"]}).json()
    d = client.get(f"{E}/{ev['id']}", headers=auth).json()
    assert d["escala_min"] == 1 and d["escala_max"] == 7 and d["calificacion_general"] == pytest.approx(4.0)
    assert d["resultados"][0]["nivel_confianza"] == "baja"  # sin evidencia verificable


def test_validaciones_de_crear(client, auth, auth2, ia, monkeypatch):
    doc = _doc(client, auth)
    assert client.post(E, json={"documento_id": doc}).status_code == 401
    assert client.post(E, headers=auth2, json={"documento_id": doc}).status_code == 404  # no es suyo
    assert client.post(E, headers=auth, json={"documento_id": doc, "rubrica_id": 999}).status_code == 404
    assert client.post(E, headers=auth, json={"documento_id": doc, "instrucciones": "x" * 2001}).status_code == 422
    with SessionLocal() as db:
        db.add(Evaluacion(documento_id=doc, estado="procesando"))
        db.commit()
    assert client.post(E, headers=auth, json={"documento_id": doc}).status_code == 409
    monkeypatch.setattr("app.api.v1.evaluations.ia_configurada", lambda: False)
    assert client.post(E, headers=auth, json={"documento_id": _doc(client, auth)}).status_code == 503


def test_fallo_del_modelo_deja_estado_error(client, auth, ia):
    ia.respuestas["criterios"] = "esto no es json"
    ev = client.post(E, headers=auth, json={"documento_id": _doc(client, auth)}).json()
    d = client.get(f"{E}/{ev['id']}", headers=auth).json()
    assert d["estado"] == "error" and "válido" in d["error"] and d["resultados"] == []


# ---------- chat ----------
def test_chat_guarda_historial_y_aisla_usuarios(client, auth, auth2, ia):
    ev = client.post(E, headers=auth, json={"documento_id": _doc(client, auth)}).json()
    r = client.post("/api/v1/chat", headers=auth, json={"evaluacion_id": ev["id"], "mensaje": "¿Cómo mejoro?"})
    assert r.status_code == 200 and r.json()["respuesta"]["rol"] == "assistant"
    cid = r.json()["conversacion_id"]
    client.post("/api/v1/chat", headers=auth, json={"conversacion_id": cid, "mensaje": "¿Y los objetivos?"})
    h = client.get(f"/api/v1/chat/{cid}", headers=auth).json()
    assert [m["rol"] for m in h["mensajes"]] == ["user", "assistant", "user", "assistant"]
    assert client.get(f"/api/v1/chat/{cid}", headers=auth2).status_code == 404
    assert client.post("/api/v1/chat", headers=auth2, json={"evaluacion_id": ev["id"], "mensaje": "hola"}).status_code == 404
    assert client.post("/api/v1/chat", headers=auth, json={"mensaje": "hola"}).status_code == 422


def test_recomendaciones_se_limitan_a_las_diez_de_mayor_impacto(client, auth, ia):
    import json
    recs = [{"categoria": "Metodología", "problema": f"p{i}", "prioridad": prio}
            for i, prio in enumerate(["baja", "baja", "media", "critica", "alta"])]
    area = {"puntuacion": 70, "recomendaciones": recs}  # 3 áreas × 5 = 15 candidatas
    ia.respuestas["revision"] = json.dumps({"metodologia": area, "redaccion": area, "tecnologico": area,
                                            "apa": {"puntuacion": 60}})
    r = client.post(E, headers=auth, json={"documento_id": _doc(client, auth)})
    d = client.get(f"{E}/{r.json()['id']}", headers=auth).json()
    prios = [x["prioridad"] for x in d["recomendaciones"]]
    assert len(prios) == 10 and prios == sorted(prios, key=["Crítica", "Alta", "Media", "Baja"].index)
    assert prios.count("Baja") == 1  # las opcionales (Baja) son las que quedan fuera primero
    assert "Limitaciones:" in d["observaciones_generales"]
