"""Esquemas de salida de los agentes. Son tolerantes: normalizan en vez de fallar por detalles."""
import unicodedata

from pydantic import BaseModel, Field, field_validator


def _plano(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", str(s).strip().lower()) if unicodedata.category(c) != "Mn")


def _num(v) -> float:
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError) as exc:
        raise ValueError("puntuación no numérica") from exc


class Evidencia(BaseModel):
    pagina: int = 0
    cita: str = ""

    @field_validator("pagina", mode="before")
    @classmethod
    def _pag(cls, v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return 0


class SalidaCriterio(BaseModel):
    puntuacion: float
    justificacion: str = ""
    fortalezas: list[str] = Field(default_factory=list)
    debilidades: list[str] = Field(default_factory=list)
    evidencia: list[Evidencia] = Field(default_factory=list)
    recomendacion: str = ""
    nivel_confianza: str = "media"

    @field_validator("puntuacion", mode="before")
    @classmethod
    def _p(cls, v):
        return _num(v)

    @field_validator("nivel_confianza", mode="before")
    @classmethod
    def _conf(cls, v):
        v = _plano(v)
        return v if v in ("alta", "media", "baja") else "media"


class Recom(BaseModel):
    categoria: str = "General"
    problema: str
    evidencia: str = ""
    explicacion: str = ""
    solucion: str = ""
    ejemplo_mejora: str = ""
    prioridad: str = "Media"
    estado_hallazgo: str = "posible"

    @field_validator("prioridad", mode="before")
    @classmethod
    def _prio(cls, v):
        return {"critica": "Crítica", "alta": "Alta", "media": "Media", "baja": "Baja"}.get(_plano(v), "Media")

    @field_validator("estado_hallazgo", mode="before")
    @classmethod
    def _estado(cls, v):
        v = _plano(v).replace(" ", "_")
        return v if v in ("confirmado", "posible", "no_verificable") else "posible"


class SalidaArea(BaseModel):
    puntuacion: float
    fortalezas: list[str] = Field(default_factory=list)
    debilidades: list[str] = Field(default_factory=list)
    faltantes: list[str] = Field(default_factory=list)
    recomendaciones: list[Recom] = Field(default_factory=list)

    @field_validator("puntuacion", mode="before")
    @classmethod
    def _p(cls, v):
        return _num(v)


class Hallazgo(BaseModel):
    categoria: str = "General"
    estado: str = "posible"
    descripcion: str

    @field_validator("estado", mode="before")
    @classmethod
    def _estado(cls, v):
        v = _plano(v).replace(" ", "_")
        return v if v in ("confirmado", "posible", "no_verificable") else "posible"


class SalidaApa(BaseModel):
    puntuacion: float
    hallazgos: list[Hallazgo] = Field(default_factory=list)
    referencias_observadas: list[str] = Field(default_factory=list)
    observaciones: str = ""

    @field_validator("puntuacion", mode="before")
    @classmethod
    def _p(cls, v):
        return _num(v)


class SalidaSintesis(BaseModel):
    observaciones_generales: str
    fortalezas: list[str] = Field(default_factory=list)
    debilidades: list[str] = Field(default_factory=list)
    faltantes: list[str] = Field(default_factory=list)


class SalidaCriterioItem(SalidaCriterio):
    """Un criterio dentro de la respuesta conjunta (indice = posición 1-based en la rúbrica)."""
    indice: int = 0

    @field_validator("indice", mode="before")
    @classmethod
    def _i(cls, v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return 0


class SalidaCriterios(BaseModel):
    criterios: list[SalidaCriterioItem] = Field(default_factory=list)


class SalidaRevision(BaseModel):
    """Áreas y APA evaluadas en una sola lectura del documento."""
    metodologia: SalidaArea
    redaccion: SalidaArea
    tecnologico: SalidaArea
    apa: SalidaApa
