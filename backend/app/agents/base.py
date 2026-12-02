import json
import re
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class AgenteError(Exception):
    """El modelo no devolvió un resultado utilizable (mensaje seguro para el usuario)."""


def extraer_json(texto: str) -> dict:
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", texto.strip(), flags=re.IGNORECASE)
    ini, fin = t.find("{"), t.rfind("}")
    if ini == -1 or fin <= ini:
        raise ValueError("la respuesta no contiene un objeto JSON")
    return json.loads(t[ini:fin + 1])


def ejecutar(provider, system: str, user: str, modelo: type[T], max_tokens: int | None = None) -> T:
    """Llama al modelo, valida el JSON y reintenta una vez pidiendo la corrección."""
    mensajes = [{"role": "user", "content": user}]
    for _ in range(2):
        texto = provider.complete(system, mensajes, max_tokens=max_tokens)
        try:
            return modelo.model_validate(extraer_json(texto))
        except ValueError as exc:  # incluye JSONDecodeError y ValidationError de pydantic
            mensajes += [
                {"role": "assistant", "content": texto or "(vacío)"},
                {"role": "user", "content": f"Tu respuesta no es válida ({str(exc)[:300]}). Devuelve solo el JSON corregido."},
            ]
    raise AgenteError("El modelo no devolvió un resultado válido. Inténtalo de nuevo.")
