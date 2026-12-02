from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class EvaluacionCrear(BaseModel):
    documento_id: int
    rubrica_id: int | None = None
    instrucciones: str | None = Field(default=None, max_length=2000)


class RecomendacionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    categoria: str
    problema: str
    evidencia: str | None
    explicacion: str | None
    solucion: str | None
    ejemplo_mejora: str | None
    prioridad: str
    estado_hallazgo: str


class ResultadoCriterioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    criterio_id: int | None
    nombre_criterio: str | None
    ponderacion: float | None
    puntuacion_maxima: float | None
    puntuacion: float
    porcentaje: float | None
    justificacion: str | None
    fortalezas: list
    debilidades: list
    evidencia: list
    recomendaciones: str | None
    nivel_confianza: str | None


class HallazgoApaOut(BaseModel):
    categoria: str
    estado: str
    descripcion: str


class ApaOut(BaseModel):
    puntuacion: float | None
    hallazgos: list[HallazgoApaOut]
    observaciones: str | None


class SubnotasOut(BaseModel):
    apa: float | None = None
    metodologia: float | None = None
    redaccion: float | None = None
    tecnologico: float | None = None


class EvaluacionResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    documento_id: int
    documento_nombre: str
    estado: str
    calificacion_general: float | None
    porcentaje_cumplimiento: float | None
    escala_min: float
    escala_max: float
    es_estimacion: bool
    fecha_evaluacion: datetime
    error: str | None = None


class EvaluacionDetalle(EvaluacionResumen):
    observaciones_generales: str | None
    fortalezas: list[str] = []
    debilidades: list[str] = []
    faltantes: list[str] = []
    subnotas: SubnotasOut = SubnotasOut()
    apa: ApaOut | None = None
    resultados: list[ResultadoCriterioOut]
    recomendaciones: list[RecomendacionOut]
