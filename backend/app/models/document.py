from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Documento(Base):
    __tablename__ = "documentos"
    __table_args__ = (Index("ix_documentos_usuario_fecha", "usuario_id", "fecha_carga"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))
    nombre_archivo: Mapped[str] = mapped_column(String(255))
    ruta_archivo: Mapped[str] = mapped_column(String(500))
    hash_sha256: Mapped[str] = mapped_column(String(64))
    tamano_bytes: Mapped[int] = mapped_column(Integer)
    num_paginas: Mapped[int] = mapped_column(Integer)
    requiere_ocr: Mapped[bool] = mapped_column(Boolean, default=False)
    advertencias: Mapped[list] = mapped_column(JSON, default=list)
    estado_procesamiento: Mapped[str] = mapped_column(String(20), default="procesando")
    fecha_carga: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    fecha_eliminacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    chunks: Mapped[list["DocumentoChunk"]] = relationship(
        back_populates="documento", cascade="all, delete-orphan", order_by="DocumentoChunk.indice"
    )
    estructura: Mapped["DocumentoEstructura | None"] = relationship(
        back_populates="documento", cascade="all, delete-orphan", uselist=False
    )
    evaluaciones: Mapped[list["Evaluacion"]] = relationship(  # noqa: F821
        back_populates="documento", cascade="all, delete-orphan"
    )


class DocumentoChunk(Base):
    """Fragmentos con página y sección. La columna de embedding se añade en la Fase 5."""

    __tablename__ = "documento_chunks"
    __table_args__ = (Index("ix_chunks_documento_indice", "documento_id", "indice"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    documento_id: Mapped[int] = mapped_column(ForeignKey("documentos.id", ondelete="CASCADE"))
    indice: Mapped[int] = mapped_column(Integer)
    pagina_inicio: Mapped[int] = mapped_column(Integer)
    pagina_fin: Mapped[int] = mapped_column(Integer)
    seccion: Mapped[str | None] = mapped_column(String(255))
    texto: Mapped[str] = mapped_column(Text)

    documento: Mapped[Documento] = relationship(back_populates="chunks")


class DocumentoEstructura(Base):
    __tablename__ = "documento_estructura"

    id: Mapped[int] = mapped_column(primary_key=True)
    documento_id: Mapped[int] = mapped_column(ForeignKey("documentos.id", ondelete="CASCADE"), unique=True)
    secciones: Mapped[list] = mapped_column(JSON, default=list)  # detección heurística (Fase 4)
    mapa_agente: Mapped[dict | None] = mapped_column(JSON)  # salida del Agente 1 (Fase 5)

    documento: Mapped[Documento] = relationship(back_populates="estructura")
