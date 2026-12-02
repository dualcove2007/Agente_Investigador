"""Rúbrica estándar que se usa cuando el estudiante no elige una (escala 0-5)."""
from dataclasses import dataclass


@dataclass
class CriterioSnap:
    id: int | None
    nombre: str
    descripcion: str | None
    ponderacion: float
    maximo: float


RUBRICA_ESTANDAR = [
    CriterioSnap(None, "Planteamiento del problema", "Describe el problema, su contexto y la pregunta de investigación.", 20, 5),
    CriterioSnap(None, "Objetivos", "Objetivo general y específicos coherentes, medibles y alineados con el problema.", 15, 5),
    CriterioSnap(None, "Justificación", "Explica la relevancia, el beneficio y los beneficiarios del trabajo.", 10, 5),
    CriterioSnap(None, "Marco teórico", "Fundamentación conceptual pertinente, actualizada y bien conectada con el problema.", 15, 5),
    CriterioSnap(None, "Metodología", "Enfoque, diseño, población/muestra, técnicas e instrumentos coherentes con los objetivos.", 25, 5),
    CriterioSnap(None, "Referencias y formato APA", "Citas y referencias consistentes y según APA 7.", 15, 5),
]
ESCALA_ESTANDAR = (0.0, 5.0)
