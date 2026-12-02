from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ChatIn(BaseModel):
    mensaje: str = Field(min_length=1, max_length=2000)
    evaluacion_id: int | None = None
    documento_id: int | None = None
    conversacion_id: int | None = None

    @model_validator(mode="after")
    def _origen(self):
        if self.conversacion_id is None and self.evaluacion_id is None and self.documento_id is None:
            raise ValueError("Indica la evaluación, el documento o la conversación.")
        return self


class MensajeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    rol: str
    contenido: str
    fecha: datetime


class ChatOut(BaseModel):
    conversacion_id: int
    respuesta: MensajeOut


class ConversacionOut(BaseModel):
    conversacion_id: int
    documento_id: int | None
    mensajes: list[MensajeOut]
