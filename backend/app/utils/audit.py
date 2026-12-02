from fastapi import Request
from sqlalchemy.orm import Session

from app.models import EventoAuditoria


def registrar(db: Session, accion: str, request: Request | None = None, usuario_id: int | None = None, **detalle) -> None:
    ip = request.client.host if request and request.client else None
    db.add(EventoAuditoria(usuario_id=usuario_id, accion=accion, ip=ip, detalle=detalle))
    db.commit()
