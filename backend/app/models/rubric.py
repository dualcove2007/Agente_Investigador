from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Rubrica(Base):
    __tablename__ = "rubricas"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), index=True)
    nombre: Mapped[str] = mapped_column(String(200))
    descripcion: Mapped[str | None] = mapped_column(Text)
    escala_min: Mapped[float] = mapped_column(Float, default=0)
    escala_max: Mapped[float] = mapped_column(Float, default=5)
    origen: Mapped[str] = mapped_column(String(10), default="manual")  # manual | pdf
    fecha_creacion: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    criterios: Mapped[list["CriterioRubrica"]] = relationship(
        back_populates="rubrica", cascade="all, delete-orphan", order_by="CriterioRubrica.id"
    )


class CriterioRubrica(Base):
    __tablename__ = "criterios_rubrica"
    __table_args__ = (
        CheckConstraint("ponderacion >= 0 AND ponderacion <= 100", name="ck_criterio_ponderacion"),
        CheckConstraint("puntuacion_maxima > 0", name="ck_criterio_maximo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    rubrica_id: Mapped[int] = mapped_column(ForeignKey("rubricas.id", ondelete="CASCADE"), index=True)
    nombre_criterio: Mapped[str] = mapped_column(String(200))
    descripcion: Mapped[str | None] = mapped_column(Text)
    ponderacion: Mapped[float] = mapped_column(Float)
    puntuacion_maxima: Mapped[float] = mapped_column(Float, default=5)

    rubrica: Mapped[Rubrica] = relationship(back_populates="criterios")
