import logging
import re
import time

import httpx

from app.llm.providers.base import LLMError, RetryableLLMError

log = logging.getLogger(__name__)
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
REINTENTABLES = {429, 500, 502, 503, 504}


def _espera_429(cuerpo: str) -> float:
    """Segundos a esperar tras un 429: usa el retryDelay de Gemini; si es cuota diaria, una espera larga."""
    if "PerDay" in cuerpo:
        return 3600.0
    m = re.search(r'retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', cuerpo)
    return float(m.group(1)) + 2 if m else 65.0


class GeminiProvider:
    """Proveedor para la API de Gemini (Google AI Studio). Misma interfaz que AnthropicProvider."""

    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: int = 120, max_tokens: int = 4096,
                 reintentos: int = 5, intervalo_min_s: float = 0.0, modelo_respaldo: str = ""):
        self.api_key, self.model = api_key, model
        self.modelo_respaldo = modelo_respaldo if modelo_respaldo and modelo_respaldo != model else ""
        self.timeout, self.max_tokens, self.reintentos = timeout, max_tokens, reintentos
        self.intervalo_min_s = intervalo_min_s  # pausa mínima entre llamadas (útil en el plan gratuito)
        self._ultima = 0.0

    def _esperar_turno(self) -> None:
        falta = self.intervalo_min_s - (time.monotonic() - self._ultima)
        if falta > 0:
            time.sleep(falta)

    @staticmethod
    def _contenidos(messages: list[dict]) -> list[dict]:
        # Gemini llama "model" al rol que otros proveedores llaman "assistant"
        return [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                for m in messages]

    @staticmethod
    def _texto(data: dict) -> str:
        candidatos = data.get("candidates") or []
        if not candidatos:
            motivo = (data.get("promptFeedback") or {}).get("blockReason")
            if motivo:
                raise LLMError(f"Gemini bloqueó la solicitud ({motivo}). Prueba con otro documento o instrucciones.")
            return ""
        partes = (candidatos[0].get("content") or {}).get("parts") or []
        # se ignoran los fragmentos de "pensamiento" interno del modelo
        return "".join(p.get("text", "") for p in partes if not p.get("thought"))

    def complete(self, system: str, messages: list[dict], max_tokens: int | None = None,
                 temperature: float = 0.2) -> str:
        payload = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": self._contenidos(messages),
            # los modelos con "razonamiento" gastan parte de este límite pensando: se usa como mínimo el máximo configurado
            "generationConfig": {"temperature": temperature, "maxOutputTokens": max(max_tokens or 0, self.max_tokens)},
        }
        try:
            return self._llamar(self.model, payload)
        except _Saturado as exc:
            if not self.modelo_respaldo:
                raise exc.error from None
            log.warning("Modelo %s no disponible (%s); se usa el de respaldo %s", self.model, exc.motivo, self.modelo_respaldo)
            try:
                return self._llamar(self.modelo_respaldo, payload, es_respaldo=True)
            except _Saturado:
                raise exc.error from None

    def _llamar(self, modelo: str, payload: dict, es_respaldo: bool = False) -> str:
        headers = {"x-goog-api-key": self.api_key, "content-type": "application/json"}
        url = URL.format(model=modelo)
        ultimo, cuerpo_429 = "sin respuesta", ""
        for intento in range(self.reintentos):
            self._esperar_turno()
            try:
                r = httpx.post(url, json=payload, headers=headers, timeout=self.timeout)
            except httpx.HTTPError as exc:
                ultimo = type(exc).__name__
            else:
                self._ultima = time.monotonic()
                if r.status_code == 200:
                    return self._texto(r.json())
                ultimo = f"HTTP {r.status_code}"
                cuerpo = r.text[:300]
                if r.status_code in (401, 403) or (r.status_code == 400 and "API key" in cuerpo):
                    raise RetryableLLMError("La clave de Gemini no es válida o no tiene permisos; se probará el siguiente proveedor configurado.")
                if r.status_code == 404:
                    if es_respaldo:  # un respaldo mal configurado no debe tapar el error original
                        raise _Saturado(ultimo, RetryableLLMError("El modelo de respaldo de Gemini no existe."))
                    raise RetryableLLMError("El modelo de Gemini no existe o no tienes acceso a él; se probará el siguiente proveedor configurado.")
                if r.status_code not in REINTENTABLES:
                    log.error("API de IA rechazó la solicitud (%s): %s", r.status_code, cuerpo)
                    raise LLMError(f"La API de IA rechazó la solicitud (código {r.status_code}).")
                # Un 429 indica cuota agotada: repetirlo inmediatamente solo añade
                # latencia. Se activa el fallback y el router pausa Gemini.
                if r.status_code == 429:
                    cuerpo_429 = r.text
                    log.warning("Gemini alcanzó el límite (HTTP 429); se activa el fallback sin reintentos.")
                    break
            log.warning("Llamada a Gemini (%s) fallida (%s), intento %s/%s", modelo, ultimo, intento + 1, self.reintentos)
            if intento < self.reintentos - 1:
                # 429 y 503 (límite o saturación) necesitan esperas largas; los demás fallos, cortas
                time.sleep((5 if ultimo in ("HTTP 429", "HTTP 503") else 1) * 2 ** intento)
        if ultimo == "HTTP 429":
            msg = ("Se alcanzó el límite de uso gratuito de Gemini. Espera un minuto e inténtalo de nuevo "
                   "(o sube LLM_MIN_INTERVAL_S en el .env).")
        elif ultimo == "HTTP 503":
            msg = ("El modelo de Gemini está saturado en este momento. Inténtalo de nuevo en unos minutos "
                   "o cambia LLM_MODEL por otro modelo.")
        else:
            msg = f"No se pudo contactar con la API de IA ({ultimo}). Inténtalo de nuevo en unos minutos."
        espera = _espera_429(cuerpo_429) if ultimo == "HTTP 429" else (60 if ultimo == "HTTP 503" else 30)
        raise _Saturado(ultimo, RetryableLLMError(msg, retry_after_seconds=espera))


class _Saturado(Exception):
    """El modelo no respondió tras todos los reintentos (interno: activa el modelo de respaldo)."""

    def __init__(self, motivo: str, error: LLMError):
        super().__init__(motivo)
        self.motivo, self.error = motivo, error
