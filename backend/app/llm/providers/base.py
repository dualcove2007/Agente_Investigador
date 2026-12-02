from typing import Protocol


class LLMError(Exception):
    """Fallo al llamar al modelo. El mensaje es seguro para mostrárselo al usuario."""


class RetryableLLMError(LLMError):
    """El proveedor no está disponible temporalmente; se puede probar otro proveedor.

    retry_after_seconds indica cuánto tiempo conviene evitar nuevas llamadas al
    mismo proveedor. El router usa este dato como un circuit breaker por tarea.
    """

    def __init__(self, message: str, retry_after_seconds: float = 0.0):
        super().__init__(message)
        self.retry_after_seconds = max(0.0, float(retry_after_seconds))


class LLMProvider(Protocol):
    name: str
    model: str

    def complete(self, system: str, messages: list[dict], max_tokens: int | None = None,
                 temperature: float = 0.2) -> str: ...
