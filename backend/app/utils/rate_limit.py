import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from app.core.config import get_settings

_intentos: dict[str, deque] = defaultdict(deque)


def limitar_auth(request: Request) -> None:
    """Limita intentos de registro/login por IP (ventana de 60 s, en memoria)."""
    limite = get_settings().auth_rate_limit_per_minute
    clave = f"{request.client.host if request.client else 'desconocido'}:{request.url.path}"
    ahora = time.monotonic()
    cola = _intentos[clave]
    while cola and ahora - cola[0] > 60:
        cola.popleft()
    if len(cola) >= limite:
        raise HTTPException(429, "Demasiados intentos. Espera un minuto e inténtalo de nuevo.")
    cola.append(ahora)


def reiniciar() -> None:
    _intentos.clear()
