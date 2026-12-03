import logging
import time
import threading

import httpx

from app.llm.providers.base import LLMError, RetryableLLMError

log = logging.getLogger(__name__)

# Limitador compartido por todas las instancias Groq del proceso. El plan gratuito
# aplica TPM a la organización, no a cada objeto/provider de Python.
_GROQ_LOCK = threading.Lock()
_GROQ_ULTIMA_SOLICITUD = 0.0
_GROQ_INTERVALO_MINIMO_S = 15.0


def _segundos_espera(headers) -> float:
    """Interpreta Retry-After y el reset de tokens de Groq cuando están presentes."""
    import re

    for key in ("x-ratelimit-reset-tokens", "retry-after"):
        value = headers.get(key)
        if not value:
            continue
        try:
            return max(0.0, float(value))
        except (TypeError, ValueError):
            match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smh])\s*", str(value), re.I)
            if match:
                amount = float(match.group(1))
                factor = {"s": 1, "m": 60, "h": 3600}[match.group(2).lower()]
                return amount * factor
    return 60.0


class OpenAICompatibleProvider:
    """Cliente Chat Completions compatible con las APIs de OpenAI y xAI."""

    def __init__(self, name: str, base_url: str, api_key: str, model: str,
                 timeout: int = 120, max_tokens: int = 4096):
        self.name, self.base_url, self.api_key, self.model = name, base_url.rstrip("/"), api_key, model
        self.timeout, self.max_tokens = timeout, max_tokens

    def complete(self, system: str, messages: list[dict], max_tokens: int | None = None,
                 temperature: float = 0.2) -> str:
        limite_salida = max_tokens or self.max_tokens
        if self.name == "groq":
            # Respuestas JSON breves reducen el consumo de tokens de salida.
            limite_salida = min(limite_salida, 900)
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "temperature": temperature,
        }
        if self.name == "groq":
            # Groq recomienda max_completion_tokens para modelos de razonamiento.
            # GPT-OSS puede gastar todo el presupuesto pensando y devolver content vacío.
            payload["max_completion_tokens"] = limite_salida
            if self.model.startswith("openai/gpt-oss"):
                payload["reasoning_effort"] = "low"
                payload["include_reasoning"] = False
                # Los agentes validan objetos JSON; el modo JSON evita texto adicional.
                # Solo los agentes de evaluación piden JSON; el chat responde en texto libre.
                if "json" in system.lower():
                    payload["response_format"] = {"type": "json_object"}
        else:
            payload["max_tokens"] = limite_salida
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        ultimo = "sin respuesta"
        for intento in range(2):
            try:
                if self.name == "groq":
                    global _GROQ_ULTIMA_SOLICITUD
                    # Serializa llamadas y deja espacio entre ellas para mantenerse
                    # dentro de la ventana de tokens por minuto compartida.
                    with _GROQ_LOCK:
                        espera = _GROQ_INTERVALO_MINIMO_S - (time.monotonic() - _GROQ_ULTIMA_SOLICITUD)
                        if espera > 0:
                            time.sleep(espera)
                        _GROQ_ULTIMA_SOLICITUD = time.monotonic()
                        response = httpx.post(f"{self.base_url}/chat/completions", json=payload,
                                              headers=headers, timeout=self.timeout)
                else:
                    response = httpx.post(f"{self.base_url}/chat/completions", json=payload,
                                          headers=headers, timeout=self.timeout)
            except httpx.HTTPError as exc:
                ultimo = type(exc).__name__
                if intento == 0:
                    time.sleep(1)
                    continue
                raise RetryableLLMError(f"{self.name}: no se pudo contactar con el proveedor ({ultimo}).") from exc

            if response.status_code == 200:
                try:
                    data = response.json()
                    choice = data["choices"][0]
                    message = choice["message"]
                    content = message.get("content")
                    finish_reason = choice.get("finish_reason")
                    usage = data.get("usage", {})
                except (ValueError, KeyError, IndexError, TypeError) as exc:
                    raise LLMError(f"{self.name}: el proveedor devolvió una respuesta inesperada.") from exc
                if isinstance(content, list):
                    content = "".join(x.get("text", "") for x in content if isinstance(x, dict))
                if not isinstance(content, str) or not content.strip():
                    razon = "Se agotó el presupuesto de tokens antes de generar el contenido" if finish_reason == "length" else "El proveedor no generó contenido"
                    detalles = usage.get("completion_tokens_details", {}) if isinstance(usage, dict) else {}
                    tokens_razonamiento = detalles.get("reasoning_tokens") if isinstance(detalles, dict) else None
                    log.warning(
                        "%s devolvió contenido vacío (finish_reason=%s, completion_tokens=%s, reasoning_tokens=%s)",
                        self.name, finish_reason, usage.get("completion_tokens") if isinstance(usage, dict) else None,
                        tokens_razonamiento,
                    )
                    raise LLMError(f"{self.name}: {razon} (finish_reason={finish_reason}).")
                return content

            ultimo = f"HTTP {response.status_code}"
            body = response.text[:300]
            if response.status_code in (401, 403, 404, 413, 429, 500, 502, 503, 504):
                # Un fallo de credenciales/modelo/cuota es propio de este proveedor: permite fallback.
                log.warning("Proveedor %s no disponible (%s): %s", self.name, ultimo, body)
                espera = 0.0
                if response.status_code == 429:
                    espera = _segundos_espera(response.headers)
                    espera = max(espera, 30.0)
                elif response.status_code in (500, 502, 503, 504):
                    espera = 30.0
                raise RetryableLLMError(
                    f"{self.name}: proveedor no disponible ({ultimo}).",
                    retry_after_seconds=espera,
                )
            log.error("API %s rechazó la solicitud (%s): %s", self.name, ultimo, body)
            raise LLMError(f"{self.name}: la API rechazó la solicitud ({ultimo}). Revisa el modelo y los parámetros.")

        raise RetryableLLMError(f"{self.name}: proveedor no disponible ({ultimo}).")
