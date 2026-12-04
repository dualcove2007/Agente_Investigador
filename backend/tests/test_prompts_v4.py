"""Prompts v4 (exactitud): índice de secciones, reglas por agente y contexto enviado al modelo."""
import pytest

from app.agents.evaluadores import evaluar_apa, evaluar_area, evaluar_criterio
from app.evaluators.default_rubric import CriterioSnap
from app.llm import prompts
from app.rag.contexto import indice_secciones
from app.rag.retriever import IndiceLexico
from tests.fakes import FakeProvider


class C:  # fragmento mínimo
    def __init__(self, i, texto, pi=1, pf=None, sec=None):
        self.indice, self.texto, self.pagina_inicio, self.pagina_fin, self.seccion = i, texto, pi, pf or pi, sec


DOC = [C(0, "Portada del trabajo", 1, 1, None), C(1, "El problema es la demora.", 3, 4, "1. Planteamiento"),
       C(2, "Más del problema.", 4, 5, "1. Planteamiento"), C(3, "Objetivo general: diseñar.", 6, 6, "2. Objetivos"),
       C(4, "Se aplicarán encuestas.", 9, 10, "4. Metodología")]


# ---------- índice (MAPA) ----------
def test_indice_agrupa_secciones_consecutivas_y_ordena_paginas():
    t = indice_secciones(list(reversed(DOC)))  # el orden de entrada no importa
    assert "- 1. Planteamiento (págs. 3-5)" in t and "- 2. Objetivos (pág. 6)" in t and "- 4. Metodología (págs. 9-10)" in t
    assert t.index("Planteamiento") < t.index("Objetivos") < t.index("Metodología")
    assert "Portada" not in t  # sin sección detectada no genera línea


def test_indice_vacio_sin_secciones_y_acotado_con_muchas():
    assert indice_secciones([C(0, "x")]) == ""
    muchas = [C(i, "x", i + 1, sec=f"Sección {i}") for i in range(60)]
    t = indice_secciones(muchas)
    assert t.count("\n- ") == 41 and "y 20 secciones más" in t


# ---------- reglas por agente ----------
def test_version_y_reglas_clave_en_cada_agente():
    assert prompts.VERSION == "v5-lectura-unica"
    for sis in (prompts.SIS_CRITERIO, prompts.SIS_AREA, prompts.SIS_APA):
        assert "buscado en" in sis and "sinónimos" in sis and "NO penalices la ausencia de resultados" in sis
        assert "p.?21" in sis and "ÍNDICE" in sis
    assert "nunca asignes 0" in prompts.SIS_CRITERIO and "nivel_confianza" in prompts.SIS_CRITERIO
    assert "Esfuerzo: bajo" in prompts.SIS_AREA and "escalado horizontal" in prompts.SIS_AREA
    assert "et al." in prompts.SIS_APA and "s. f." in prompts.SIS_APA and "comparado exhaustivamente" in prompts.SIS_APA
    # los marcadores que usa el proveedor falso y el enrutamiento se conservan
    assert prompts.SIS_CRITERIO.startswith("[agente:criterio]") and prompts.SIS_APA.startswith("[agente:apa]")
    assert prompts.SIS_AREA.startswith("[agente:area]") and prompts.SIS_SINTESIS.startswith("[agente:sintesis]")


def test_prompt_incluye_indice_en_modo_completo_y_en_extracto():
    c = CriterioSnap(None, "Objetivos", "Objetivo general y específicos.", 15, 5)
    mapa = indice_secciones(DOC)
    completo = prompts.prompt_criterio(c, DOC, None, "TEXTO COMPLETO", mapa)
    assert "ÍNDICE DEL DOCUMENTO" in completo and "COMPLETO" in completo and "- 2. Objetivos (pág. 6)" in completo
    extracto = prompts.prompt_criterio(c, DOC[3:4], None, None, mapa)
    assert "EXTRACTO" in extracto and "consulta el ÍNDICE" in extracto and "ÍNDICE DEL DOCUMENTO" in extracto
    # sin índice (documento sin secciones detectadas) el prompt sigue siendo válido
    assert "ÍNDICE DEL DOCUMENTO" not in prompts.prompt_criterio(c, DOC, None, "T")
    assert "Citas sin referencia" in prompts.prompt_apa(DOC, True, None, "T", mapa)


@pytest.mark.parametrize("completo", [True, False])
def test_los_evaluadores_envian_el_indice_al_modelo(completo):
    p = FakeProvider()
    indice = IndiceLexico(DOC)
    doc = "[Página 3 | Sección: 1. Planteamiento]\nEl problema es la demora." if completo else None
    evaluar_criterio(p, indice, CriterioSnap(None, "Objetivos", "d", 15, 5), None, doc)
    evaluar_area(p, indice, "metodologia", None, doc)
    evaluar_apa(p, indice, None, doc)
    assert len(p.llamadas) == 3
    for _, mensajes in p.llamadas:
        assert "- 4. Metodología (págs. 9-10)" in mensajes[0]["content"]
