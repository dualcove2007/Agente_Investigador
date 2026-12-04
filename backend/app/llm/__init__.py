import logging
import time
import threading

from app.core.config import get_settings
from app.llm.providers.base import LLMError, LLMProvider, RetryableLLMError

log = logging.getLogger(__name__)
__all__ = ["CAPACIDAD_CHARS", "LLMError", "LLMProvider", "get_provider", "ia_configurada"]

PROVEEDORES = ("gemini", "groq", "openrouter", "openai", "xai", "anthropic")

# Tamaño máximo aproximado (caracteres de system + mensajes) que cada proveedor admite en UNA solicitud.
# Un prompt más grande se omite para ese proveedor en lugar de enviarlo y recibir 413/429.
# Groq (plan gratuito, ~8k tokens por minuto) no puede leer un documento completo.
CAPACIDAD_CHARS = {"gemini": 3_000_000, "anthropic": 600_000, "openai": 450_000, "xai": 450_000,
                   "openrouter": 150_000, "groq": 18_000}


def _tam_prompt(system: str, messages: list[dict]) -> int:
    return len(system) + sum(len(str(m.get("content", ""))) for m in messages)


class FallbackProvider:
    """Intenta proveedores en orden y comparte pausas entre evaluaciones del proceso."""

    _global_pause_until: dict[str, float] = {}
    _global_lock = threading.Lock()

    def __init__(self, providers: list[LLMProvider]):
        if not providers:
            raise LLMError("No hay proveedores de IA configurados. Revisa las claves API en el .env.")
        self.providers = providers
        self.name = providers[0].name
        self.model = providers[0].model
        self.last_provider = providers[0].name
        # Circuit breaker local a esta evaluación/chat: un proveedor que devuelve
        # 429 no se vuelve a consultar en cada criterio de la misma tarea.
        self._pausa_hasta: dict[str, float] = {}

    def complete(self, system: str, messages: list[dict], max_tokens: int | None = None,
                 temperature: float = 0.2) -> str:
        tam = _tam_prompt(system, messages)
        espera_max = get_settings().llm_max_wait_s
        errores: list[str] = []
        for pasada in range(2):
            errores, esperas, elegibles = [], [], 0
            ahora = time.monotonic()
            for index, provider in enumerate(self.providers):
                capacidad = CAPACIDAD_CHARS.get(provider.name)
                if capacidad is not None and tam > capacidad:
                    errores.append(f"{provider.name}: la solicitud ({tam:,} caracteres) excede su capacidad ({capacidad:,})")
                    log.info("Se omite %s: la solicitud es demasiado grande para él.", provider.name)
                    continue
                elegibles += 1
                with self._global_lock:
                    pausa = max(self._pausa_hasta.get(provider.name, 0.0),
                                self._global_pause_until.get(provider.name, 0.0))
                if pausa > ahora:
                    restante = int(pausa - ahora + 0.999)
                    esperas.append(restante)
                    errores.append(f"{provider.name}: temporalmente en pausa ({restante}s) por límite anterior")
                    log.warning("Se omite %s durante %ss por límite temporal previo.", provider.name, restante)
                    continue
                try:
                    result = provider.complete(system, messages, max_tokens=max_tokens, temperature=temperature)
                    self.last_provider = provider.name
                    self.name = provider.name
                    self.model = provider.model
                    with self._global_lock:
                        self._global_pause_until.pop(provider.name, None)
                    if index:
                        log.warning("Fallback IA: solicitud atendida por %s/%s", provider.name, provider.model)
                    return result
                except RetryableLLMError as exc:
                    errores.append(f"{provider.name}: {exc}")
                    if exc.retry_after_seconds:
                        hasta = time.monotonic() + exc.retry_after_seconds
                        esperas.append(exc.retry_after_seconds)
                        self._pausa_hasta[provider.name] = hasta
                        with self._global_lock:
                            self._global_pause_until[provider.name] = max(
                                self._global_pause_until.get(provider.name, 0.0), hasta)
                        log.warning("Proveedor %s en pausa durante %ss.", provider.name, int(exc.retry_after_seconds))
                    log.warning("Proveedor %s no disponible; se probará el siguiente.", provider.name)
            # Si todos los proveedores capaces están solo en pausa temporal y la espera es corta,
            # se espera y se reintenta una vez en lugar de entregar un resultado degradado.
            if pasada == 0 and elegibles and len(esperas) == elegibles and min(esperas) <= espera_max:
                pausa_s = min(esperas) + 1
                log.warning("Todos los proveedores capaces están en pausa; se esperan %ss y se reintenta.", int(pausa_s))
                time.sleep(pausa_s)
                continue
            break
        detalle = " | ".join(errores)
        raise LLMError("Ningún proveedor de IA configurado pudo atender la solicitud. " + detalle)


def _clave(provider: str, settings) -> str:
    # LLM_API_KEY se conserva por compatibilidad con instalaciones anteriores.
    if provider == settings.llm_provider and settings.llm_api_key:
        return settings.llm_api_key
    return {
        "gemini": settings.gemini_api_key,
        "openai": settings.openai_api_key,
        "xai": settings.xai_api_key,
        "anthropic": settings.anthropic_api_key,
        "groq": settings.groq_api_key,
        "openrouter": settings.openrouter_api_key,
    }.get(provider, "")


def _modelo(provider: str, settings) -> str:
    if provider == settings.llm_provider and settings.llm_model:
        return settings.llm_model
    return {
        "gemini": settings.gemini_model or "gemini-2.5-flash",
        "openai": settings.openai_model or "gpt-4.1-mini",
        "xai": settings.xai_model or "grok-3-mini",
        "anthropic": settings.anthropic_model or "claude-3-5-haiku-latest",
        "groq": settings.groq_model or "openai/gpt-oss-20b",
        "openrouter": settings.openrouter_model or "openrouter/free",
    }[provider]


def _crear(provider: str, settings) -> LLMProvider:
    key, model = _clave(provider, settings), _modelo(provider, settings)
    if provider == "gemini":
        from app.llm.providers.gemini_provider import GeminiProvider
        return GeminiProvider(key, model, settings.llm_timeout_s, settings.llm_max_tokens,
                              reintentos=2, intervalo_min_s=settings.llm_min_interval_s,
                              modelo_respaldo=settings.llm_fallback_model)
    if provider == "anthropic":
        from app.llm.providers.anthropic_provider import AnthropicProvider
        return AnthropicProvider(key, model, settings.llm_timeout_s, settings.llm_max_tokens)
    from app.llm.providers.openai_compatible import OpenAICompatibleProvider
    urls = {
        "groq": "https://api.groq.com/openai/v1",
        "openrouter": "https://openrouter.ai/api/v1",
        "openai": "https://api.openai.com/v1",
        "xai": "https://api.x.ai/v1",
    }
    return OpenAICompatibleProvider(provider, urls[provider], key, model,
                                    settings.llm_timeout_s, settings.llm_max_tokens)


def _orden(settings) -> list[str]:
    orden = [settings.llm_provider.strip().lower()]
    orden.extend(p.strip().lower() for p in settings.llm_fallback_providers.split(",") if p.strip())
    # Mantener el orden y quitar duplicados/valores desconocidos.
    return list(dict.fromkeys(p for p in orden if p in PROVEEDORES))


def ia_configurada() -> bool:
    settings = get_settings()
    return any(_clave(p, settings) for p in _orden(settings))


def get_provider() -> LLMProvider:
    settings = get_settings()
    if settings.llm_provider.strip().lower() not in PROVEEDORES:
        raise LLMError(f"Proveedor de IA no soportado: {settings.llm_provider!r}. Usa uno de: {', '.join(PROVEEDORES)}.")
    providers = []
    for name in _orden(settings):
        key = _clave(name, settings)
        if not key:
            continue
        providers.append(_crear(name, settings))
    if not providers:
        raise LLMError("No hay claves API configuradas. Define las claves de los proveedores en el archivo .env.")
    # Mantiene compatibilidad con el comportamiento anterior cuando solo hay un proveedor.
    return providers[0] if len(providers) == 1 else FallbackProvider(providers)
