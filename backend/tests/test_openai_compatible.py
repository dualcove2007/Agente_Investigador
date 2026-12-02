import httpx

from app.llm.providers.openai_compatible import OpenAICompatibleProvider, _segundos_espera_429
from app.llm.providers.base import RetryableLLMError


class Resp:
    def __init__(self, status, headers=None, data=None, text=""):
        self.status_code = status
        self.headers = httpx.Headers(headers or {})
        self._data = data or {}
        self.text = text

    def json(self):
        return self._data


def test_parsea_reset_tokens_groq():
    assert _segundos_espera_429(Resp(429, {"x-ratelimit-reset-tokens": "41.332s"})) == 41.332


def test_reintenta_429_tras_reset_de_cuota(monkeypatch):
    respuestas = [
        Resp(429, {"x-ratelimit-reset-tokens": "2s"}),
        Resp(200, data={"choices": [{"message": {"content": "respuesta"}}]}),
    ]
    esperas = []
    monkeypatch.setattr("app.llm.providers.openai_compatible.httpx.post", lambda *a, **k: respuestas.pop(0))
    monkeypatch.setattr("app.llm.providers.openai_compatible.time.sleep", esperas.append)
    p = OpenAICompatibleProvider("groq", "https://api.groq.com/openai/v1", "key", "model")
    assert p.complete("system", [{"role": "user", "content": "hola"}]) == "respuesta"
    assert esperas == [3.0]


def test_no_espera_si_reset_supera_limite(monkeypatch):
    monkeypatch.setattr(
        "app.llm.providers.openai_compatible.httpx.post",
        lambda *a, **k: Resp(429, {"x-ratelimit-reset-tokens": "90s"}),
    )
    monkeypatch.setattr(
        "app.llm.providers.openai_compatible.time.sleep",
        lambda *_: (_ for _ in ()).throw(AssertionError("no debe esperar 90 segundos")),
    )
    p = OpenAICompatibleProvider("groq", "https://api.groq.com/openai/v1", "key", "model")
    try:
        p.complete("system", [{"role": "user", "content": "hola"}])
        assert False, "se esperaba error reintentable"
    except RetryableLLMError as exc:
        assert "90 segundos" in str(exc)
