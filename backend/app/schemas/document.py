from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre_archivo: str
    fecha_carga: datetime
    estado_procesamiento: str
    num_paginas: int
    tamano_bytes: int
    requiere_ocr: bool
    advertencias: list[str] = []


class SectionOut(BaseModel):
    title: str
    level: int
    page: int


class DocumentDetail(DocumentOut):
    secciones: list[SectionOut] = []
    num_chunks: int = 0


class ChunkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    indice: int
    pagina_inicio: int
    pagina_fin: int
    seccion: str | None
    texto: str
