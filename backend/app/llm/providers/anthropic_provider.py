import logging
import time

import httpx

from app.llm.providers.base import LLMError, RetryableLLMError

log = logging.getLogger(__name__)
URL = "https://api.anthropic.com/v1/messages"
REINTENTABLES = {429, 500, 502, 503, 529}


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str, model: str, timeout: int = 120, max_tokens: int = 4096, reintentos: int = 3):
        self.api_key, self.model = api_key, model
        self.timeout, self.max_tokens, self.reintentos = timeout, max_tokens, reintentos

    def complete(self, system: str, messages: list[dict], max_tokens: int | None = None,
                 temperature: float = 0.2) -> str:
        payload = {"model": self.model, "max_tokens": max_tokens or self.max_tokens,
                   "temperature": temperature, "system": system, "messages": messages}
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
                   "content-type": "application/json"}
        ultimo = "sin respuesta"
        for intento in range(self.reintentos):
            try:
                r = httpx.post(URL, json=payload, headers=headers, timeout=self.timeout)
            except httpx.HTTPError as exc:
                ultimo = type(exc).__name__
            else:
                if r.status_code == 200:
                    bloques = r.json().get("content", [])
                    return "".join(b.get("text", "") for b in bloques if b.get("type") == "text")
                ultimo = f"HTTP {r.status_code}"
                if r.status_code in (401, 403):
                    raise RetryableLLMError("La clave de Anthropic no es válida o no tiene permisos.")
                if r.status_code == 404:
                    raise RetryableLLMError("El modelo de Anthropic no existe o no tienes acceso a él.")
                if r.status_code not in REINTENTABLES:
                    log.error("API de IA rechazó la solicitud (%s): %s", r.status_code, r.text[:300])
                    raise LLMError(f"La API de IA rechazó la solicitud (código {r.status_code}).")
            log.warning("Llamada a la IA fallida (%s), intento %s/%s", ultimo, intento + 1, self.reintentos)
            if intento < self.reintentos - 1:
                time.sleep(2 ** intento)
        raise RetryableLLMError(f"Anthropic no está disponible temporalmente ({ultimo}).")
