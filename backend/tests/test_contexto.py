import pytest

from app.rag.contexto import contexto_documento
from app.services.evaluation_service import _limite_contexto
from tests.conftest import hacer_pdf
from tests.fakes import FakeProvider

E = "/api/v1/evaluations"


class C:
    def __init__(self, i, texto, pag=1, pag_fin=None, sec=None):
        self.indice, self.texto, self.pagina_inicio, self.pagina_fin, self.seccion = i, texto, pag, pag_fin or pag, sec


def test_une_fragmentos_en_orden_sin_repetir_el_solape():
    chunks = [C(1, "linea C\nlinea D\nlinea E", pag=2, sec="Método"),
              C(0, "linea A\nlinea B\nlinea C\nlinea D", pag=1, sec="Intro")]  # desordenados a propósito
    txt = contexto_documento(chunks, 10_000)
    assert txt.count("linea C") == 1 and txt.count("linea D") == 1  # el solape no se duplica
    assert txt.index("linea A") < txt.index("linea E")
    assert "[Página 1 | Sección: Intro]" in txt and "[Página 2 | Sección: Método]" in txt


def test_devuelve_none_si_no_cabe_o_esta_desactivado():
    chunks = [C(0, "x" * 500)]
    assert contexto_documento(chunks, 100) is None
    assert contexto_documento(chunks, 0) is None
    assert contexto_documento([], 10_000) is None


def test_el_limite_ya_no_depende_del_proveedor():
    class P:
        name = "gemini"
    assert _limite_contexto(P()) > 0
    P.name = "groq"
    assert _limite_contexto(P()) > 0  # Groq se omite por capacidad en el router, no recortando el documento


def _evaluar(client, auth) -> int:
    pdf = hacer_pdf([[("Introducción", 18), ("Texto de prueba suficientemente largo para el documento.", 11)]])
    doc = client.post("/api/v1/documents", headers=auth, files={"file": ("a.pdf", pdf, "application/pdf")}).json()["id"]
    return client.post(E, headers=auth, json={"documento_id": doc}).json()["id"]


@pytest.fixture
def ia(monkeypatch):
    fake = FakeProvider()
    monkeypatch.setattr("app.api.v1.evaluations.ia_configurada", lambda: True)
    monkeypatch.setattr("app.services.evaluation_service.get_provider", lambda: fake)
    return fake


def _prompts_de_usuario(ia) -> list[str]:
    return [m["content"] for _, ms in ia.llamadas for m in ms if m["role"] == "user"]


def test_documento_pequeno_se_envia_completo_a_cada_agente(client, auth, ia):
    eid = _evaluar(client, auth)
    d = client.get(f"{E}/{eid}", headers=auth).json()
    assert d["estado"] == "completada"
    assert len(ia.llamadas) == 2  # lectura única: criterios + (áreas y APA)
    prompts = _prompts_de_usuario(ia)
    assert prompts and all("documento COMPLETO" in p and "Texto de prueba suficientemente largo" in p for p in prompts)
    assert "documento completo" in d["observaciones_generales"]
    assert d["resultados"][0]["nivel_confianza"] == "alta"  # la cita se verifica contra todo el documento


def test_modo_fragmentos_avisa_que_es_un_extracto(client, auth, ia, monkeypatch):
    monkeypatch.setattr("app.services.evaluation_service._limite_contexto", lambda p: 0)
    eid = _evaluar(client, auth)
    d = client.get(f"{E}/{eid}", headers=auth).json()
    prompts = _prompts_de_usuario(ia)
    assert prompts and all("EXTRACTO" in p and "COMPLETO" not in p for p in prompts)
    assert "fragmentos seleccionados" in d["observaciones_generales"]


def test_documento_demasiado_largo_falla_claro_sin_degradar(client, auth, ia, monkeypatch):
    monkeypatch.setattr("app.services.evaluation_service._limite_contexto", lambda p: 5)
    eid = _evaluar(client, auth)
    d = client.get(f"{E}/{eid}", headers=auth).json()
    assert d["estado"] == "error" and "supera el tamaño" in d["error"]
    assert ia.llamadas == []  # no se evaluó con fragmentos en silencio


def test_criterio_omitido_por_el_modelo_se_evalua_aparte(client, auth, ia):
    import json
    parcial = json.loads(__import__("tests.fakes", fromlist=["DEFAULTS"]).DEFAULTS["criterios"])
    parcial["criterios"] = parcial["criterios"][:5]  # el modelo olvida el sexto
    ia.respuestas["criterios"] = json.dumps(parcial)
    eid = _evaluar(client, auth)
    d = client.get(f"{E}/{eid}", headers=auth).json()
    assert d["estado"] == "completada" and len(d["resultados"]) == 6
    assert len(ia.llamadas) == 3  # criterios, criterio omitido, revisión
