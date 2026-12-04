from app.llm import FallbackProvider
from app.llm.providers.base import LLMError, RetryableLLMError


class FakeProvider:
    def __init__(self, name, result=None, error=None):
        self.name, self.model = name, f"{name}-test"
        self.result, self.error = result, error
        self.calls = 0

    def complete(self, system, messages, max_tokens=None, temperature=0.2):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def test_fallback_avanza_al_siguiente_proveedor_si_hay_limite():
    gemini = FakeProvider("gemini", error=RetryableLLMError("429"))
    groq = FakeProvider("groq", error=RetryableLLMError("429"))
    openrouter = FakeProvider("openrouter", result='{"ok": true}')
    router = FallbackProvider([gemini, groq, openrouter])

    respuesta = router.complete("sistema", [{"role": "user", "content": "analiza"}])

    assert respuesta == '{"ok": true}'
    assert [gemini.calls, groq.calls, openrouter.calls] == [1, 1, 1]
    assert router.last_provider == "openrouter"
    assert router.model == "openrouter-test"


def test_fallback_no_oculta_error_no_reintentable():
    primero = FakeProvider("gemini", error=LLMError("solicitud inválida"))
    segundo = FakeProvider("openai", result="no debe ejecutarse")
    router = FallbackProvider([primero, segundo])

    try:
        router.complete("sistema", [{"role": "user", "content": "x"}])
        assert False, "Se esperaba LLMError"
    except LLMError as exc:
        assert "solicitud inválida" in str(exc)
    assert segundo.calls == 0


def test_fallback_pone_en_pausa_proveedor_con_limite():
    gemini = FakeProvider("gemini", error=RetryableLLMError("429", retry_after_seconds=300))
    groq = FakeProvider("groq", result="respuesta")
    router = FallbackProvider([gemini, groq])

    assert router.complete("s", [{"role": "user", "content": "primera"}]) == "respuesta"
    assert router.complete("s", [{"role": "user", "content": "segunda"}]) == "respuesta"

    # Gemini solo se consulta en la primera llamada; Groq atiende ambas.
    assert gemini.calls == 1
    assert groq.calls == 2


def test_fallback_omite_proveedor_sin_capacidad_para_el_documento_completo():
    gemini = FakeProvider("gemini", error=RetryableLLMError("429", retry_after_seconds=0))
    groq = FakeProvider("groq", result="no debe llamarse")
    router = FallbackProvider([gemini, groq])
    try:
        router.complete("s", [{"role": "user", "content": "x" * 50_000}])  # documento grande
        assert False, "Se esperaba LLMError"
    except LLMError as exc:
        assert "excede su capacidad" in str(exc)
    assert groq.calls == 0  # Groq nunca recibe un prompt que no puede procesar
    # con un prompt pequeño, Groq sí sigue siendo un respaldo válido
    assert router.complete("s", [{"role": "user", "content": "corto"}]) == "no debe llamarse"


def test_fallback_espera_y_reintenta_si_el_unico_proveedor_capaz_esta_en_pausa(monkeypatch):
    import app.llm as llm
    esperas, reloj = [], [1000.0]
    monkeypatch.setattr(llm.time, "monotonic", lambda: reloj[0])

    def dormir(segundos):  # simula el paso del tiempo
        esperas.append(segundos)
        reloj[0] += segundos
    monkeypatch.setattr(llm.time, "sleep", dormir)
    monkeypatch.setattr(FallbackProvider, "_global_pause_until", {})

    class Inestable(FakeProvider):
        def complete(self, *a, **k):
            self.calls += 1
            if self.calls == 1:
                raise RetryableLLMError("429", retry_after_seconds=30)
            return "ok"

    gemini = Inestable("gemini")
    router = FallbackProvider([gemini, FakeProvider("groq", result="no")])
    assert router.complete("s", [{"role": "user", "content": "x" * 50_000}]) == "ok"
    assert gemini.calls == 2 and esperas and 30 <= esperas[0] <= 32
