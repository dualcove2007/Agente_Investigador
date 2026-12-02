from typing import TypeVar

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.session import get_db
from app.models import Usuario

_bearer = HTTPBearer(auto_error=False)
T = TypeVar("T")


def get_current_user(
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer), db: Session = Depends(get_db)
) -> Usuario:
    error = HTTPException(401, "No autenticado.", headers={"WWW-Authenticate": "Bearer"})
    if cred is None:
        raise error
    uid = decode_access_token(cred.credentials)
    user = db.get(Usuario, uid) if uid else None
    if user is None:
        raise error
    return user


def get_owned(db: Session, model: type[T], obj_id: int, user: Usuario) -> T:
    """Devuelve el objeto solo si pertenece al usuario; si no, 404 (no revela que existe)."""
    obj = db.get(model, obj_id)
    if obj is None or getattr(obj, "usuario_id", None) != user.id:
        raise HTTPException(404, "No encontrado.")
    return obj
