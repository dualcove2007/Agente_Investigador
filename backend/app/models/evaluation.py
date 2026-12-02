from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Evaluacion(Base):
    __tablename__ = "evaluaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    documento_id: Mapped[int] = mapped_column(ForeignKey("documentos.id", ondelete="CASCADE"), index=True)
    rubrica_id: Mapped[int | None] = mapped_column(ForeignKey("rubricas.id", ondelete="SET NULL"))
    estado: Mapped[str] = mapped_column(String(20), default="pendiente")
    calificacion_general: Mapped[float | None] = mapped_column(Float)
    porcentaje_cumplimiento: Mapped[float | None] = mapped_column(Float)
    escala_min: Mapped[float] = mapped_column(Float, default=0)
    escala_max: Mapped[float] = mapped_column(Float, default=5)
    observaciones_generales: Mapped[str | None] = mapped_column(Text)
    modelo_ia: Mapped[str | None] = mapped_column(String(80))
    version_prompts: Mapped[str | None] = mapped_column(String(40))
    es_estimacion: Mapped[bool] = mapped_column(Boolean, default=True)
    instrucciones: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(String(300))
    fecha_evaluacion: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    documento: Mapped["Documento"] = relationship(back_populates="evaluaciones")  # noqa: F821
    resultados: Mapped[list["ResultadoCriterio"]] = relationship(
        back_populates="evaluacion", cascade="all, delete-orphan"
    )
    apa: Mapped["EvaluacionApa | None"] = relationship(
        back_populates="evaluacion", cascade="all, delete-orphan", uselist=False
    )
    agentes: Mapped[list["EvaluacionAgente"]] = relationship(cascade="all, delete-orphan")
    recomendaciones: Mapped[list["Recomendacion"]] = relationship(
        back_populates="evaluacion", cascade="all, delete-orphan"
    )
    informes: Mapped[list["Informe"]] = relationship(cascade="all, delete-orphan")


class ResultadoCriterio(Base):
    __tablename__ = "resultados_criterios"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(ForeignKey("evaluaciones.id", ondelete="CASCADE"), index=True)
    criterio_id: Mapped[int | None] = mapped_column(ForeignKey("criterios_rubrica.id", ondelete="SET NULL"))
    # copia del criterio al evaluar (la rúbrica puede editarse o borrarse después)
    nombre_criterio: Mapped[str | None] = mapped_column(String(200))
    ponderacion: Mapped[float | None] = mapped_column(Float)
    puntuacion_maxima: Mapped[float | None] = mapped_column(Float)
    puntuacion: Mapped[float] = mapped_column(Float)
    porcentaje: Mapped[float | None] = mapped_column(Float)
    justificacion: Mapped[str | None] = mapped_column(Text)
    fortalezas: Mapped[list] = mapped_column(JSON, default=list)
    debilidades: Mapped[list] = mapped_column(JSON, default=list)
    evidencia: Mapped[list] = mapped_column(JSON, default=list)  # [{pagina, cita}]
    recomendaciones: Mapped[str | None] = mapped_column(Text)
    nivel_confianza: Mapped[str | None] = mapped_column(String(10))

    evaluacion: Mapped[Evaluacion] = relationship(back_populates="resultados")


class EvaluacionApa(Base):
    __tablename__ = "evaluaciones_apa"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(ForeignKey("evaluaciones.id", ondelete="CASCADE"), unique=True)
    puntuacion: Mapped[float | None] = mapped_column(Float)
    resultados: Mapped[list] = mapped_column(JSON, default=list)
    referencias_observadas: Mapped[list] = mapped_column(JSON, default=list)
    observaciones: Mapped[str | None] = mapped_column(Text)

    evaluacion: Mapped[Evaluacion] = relationship(back_populates="apa")


class EvaluacionAgente(Base):
    """Salida cruda de cada agente (metodología, redacción, tecnológico...)."""

    __tablename__ = "evaluaciones_agentes"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(ForeignKey("evaluaciones.id", ondelete="CASCADE"), index=True)
    agente: Mapped[str] = mapped_column(String(40))
    puntuacion: Mapped[float | None] = mapped_column(Float)
    salida: Mapped[dict] = mapped_column(JSON, default=dict)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Recomendacion(Base):
    __tablename__ = "recomendaciones"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(ForeignKey("evaluaciones.id", ondelete="CASCADE"), index=True)
    categoria: Mapped[str] = mapped_column(String(60))
    problema: Mapped[str] = mapped_column(Text)
    evidencia: Mapped[str | None] = mapped_column(Text)
    explicacion: Mapped[str | None] = mapped_column(Text)
    solucion: Mapped[str | None] = mapped_column(Text)
    ejemplo_mejora: Mapped[str | None] = mapped_column(Text)
    prioridad: Mapped[str] = mapped_column(String(10))  # Crítica | Alta | Media | Baja
    estado_hallazgo: Mapped[str] = mapped_column(String(20), default="confirmado")

    evaluacion: Mapped[Evaluacion] = relationship(back_populates="recomendaciones")


class Informe(Base):
    __tablename__ = "informes"

    id: Mapped[int] = mapped_column(primary_key=True)
    evaluacion_id: Mapped[int] = mapped_column(ForeignKey("evaluaciones.id", ondelete="CASCADE"), index=True)
    ruta_archivo: Mapped[str] = mapped_column(String(500))
    version: Mapped[int] = mapped_column(Integer, default=1)
    fecha_generacion: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
