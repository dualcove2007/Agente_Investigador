from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CriterioIn(BaseModel):
    nombre_criterio: str = Field(min_length=1, max_length=200)
    descripcion: str | None = None
    ponderacion: float = Field(ge=0, le=100)
    puntuacion_maxima: float = Field(default=5, gt=0)


class CriterioOut(CriterioIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class RubricaIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=200)
    descripcion: str | None = None
    escala_min: float = 0
    escala_max: float = 5
    criterios: list[CriterioIn] = Field(min_length=1)

    @model_validator(mode="after")
    def validar(self):
        if self.escala_max <= self.escala_min:
            raise ValueError("La escala máxima debe ser mayor que la mínima.")
        suma = sum(c.ponderacion for c in self.criterios)
        if abs(suma - 100) > 0.01:
            raise ValueError(f"Las ponderaciones deben sumar 100 (suman {suma:g}).")
        return self


class RubricaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    descripcion: str | None
    escala_min: float
    escala_max: float
    origen: str
    fecha_creacion: datetime
    criterios: list[CriterioOut]


class RubricaImportada(RubricaIn):
    """Borrador extraído de PDF; debe ser revisado antes de guardarse."""
    advertencias: list[str] = Field(default_factory=list)
