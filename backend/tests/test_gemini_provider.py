import httpx
import pytest

from app.llm import LLMError, get_provider, ia_configurada
from app.llm.providers.gemini_provider import GeminiProvider


class Resp:
    def __init__(self, status, data=None, text=""):
        self.status_code, self._data, self.text = status, data or {}, text

    def json(self):
        return self._data


def _ok(texto):
    return Resp(200, {"candidates": [{"content": {"parts": [{"text": texto}]}}]})


@pytest.fixture
def sin_pausas(monkeypatch):
    monkeypatch.setattr("app.llm.providers.gemini_provider.time.sleep", lambda s: None)


def _proveedor(monkeypatch, respuestas):
    cola, enviados = list(respuestas), []

    def falso(url, json=None, headers=None, timeout=None):
        enviados.append((url, json, headers))
        r = cola.pop(0)
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr("app.llm.providers.gemini_provider.httpx.post", falso)
    return GeminiProvider("clave-de-prueba", "gemini-x"), enviados


def test_envia_formato_gemini_y_devuelve_texto(monkeypatch):
    p, enviados = _proveedor(monkeypatch, [_ok("hola")])
    msgs = [{"role": "user", "content": "a"}, {"role": "assistant", "content": "b"}, {"role": "user", "content": "c"}]
    assert p.complete("sistema", msgs, max_tokens=100) == "hola"
    url, body, headers = enviados[0]
    assert url.endswith("/models/gemini-x:generateContent")
    assert headers["x-goog-api-key"] == "clave-de-prueba"
    assert body["system_instruction"]["parts"][0]["text"] == "sistema"
    assert [c["role"] for c in body["contents"]] == ["user", "model", "user"]
    assert body["generationConfig"]["maxOutputTokens"] == 4096  # mínimo configurado, aunque pidan menos


def test_ignora_partes_de_pensamiento(monkeypatch):
    data = {"candidates": [{"content": {"parts": [{"text": "razono...", "thought": True}, {"text": '{"a": 1}'}]}}]}
    p, _ = _proveedor(monkeypatch, [Resp(200, data)])
    assert p.complete("s", [{"role": "user", "content": "x"}]) == '{"a": 1}'


@pytest.mark.parametrize("resp", [Resp(401), Resp(403), Resp(400, text='{"error": {"message": "API key not valid."}}')])
def test_clave_invalida_da_error_claro(monkeypatch, resp):
    p, enviados = _proveedor(monkeypatch, [resp])
    with pytest.raises(LLMError, match="LLM_API_KEY"):
        p.complete("s", [{"role": "user", "content": "x"}])
    assert len(enviados) == 1  # no reintenta con una clave mala


def test_modelo_inexistente(monkeypatch):
    p, _ = _proveedor(monkeypatch, [Resp(404)])
    with pytest.raises(LLMError, match="LLM_MODEL"):
        p.complete("s", [{"role": "user", "content": "x"}])


def test_429_activa_fallback_sin_reintentar(monkeypatch, sin_pausas):
    p, enviados = _proveedor(monkeypatch, [Resp(429)])
    with pytest.raises(LLMError, match="límite de uso gratuito") as exc:
        p.complete("s", [{"role": "user", "content": "x"}])
    assert len(enviados) == 1
    assert exc.value.retry_after_seconds == 65  # sin retryDelay en la respuesta


def test_429_persistente_explica_limite_gratuito(monkeypatch, sin_pausas):
    p, enviados = _proveedor(monkeypatch, [Resp(429)])
    with pytest.raises(LLMError, match="límite de uso gratuito"):
        p.complete("s", [{"role": "user", "content": "x"}])
    assert len(enviados) == 1


def test_solicitud_bloqueada_por_seguridad(monkeypatch):
    p, _ = _proveedor(monkeypatch, [Resp(200, {"promptFeedback": {"blockReason": "SAFETY"}})])
    with pytest.raises(LLMError, match="SAFETY"):
        p.complete("s", [{"role": "user", "content": "x"}])


def test_seleccion_de_proveedor_por_configuracion(monkeypatch):
    from app.core.config import get_settings

    for k, v in {"LLM_PROVIDER": "gemini", "LLM_API_KEY": "AQ.fake", "LLM_MODEL": ""}.items():
        monkeypatch.setenv(k, v)
    get_settings.cache_clear()
    try:
        assert ia_configurada()
        prov = get_provider()
        assert isinstance(prov, GeminiProvider) and prov.model == "gemini-3.7-flash"
        monkeypatch.setenv("LLM_PROVIDER", "otro")
        get_settings.cache_clear()
        assert not ia_configurada()
        with pytest.raises(LLMError, match="no soportado"):
            get_provider()
    finally:
        get_settings.cache_clear()


def test_503_persistente_explica_saturacion(monkeypatch, sin_pausas):
    p, enviados = _proveedor(monkeypatch, [Resp(503)] * 5)
    with pytest.raises(LLMError, match="saturado"):
        p.complete("s", [{"role": "user", "content": "x"}])
    assert len(enviados) == 5


def test_usa_modelo_de_respaldo_si_el_principal_esta_saturado(monkeypatch, sin_pausas):
    p, enviados = _proveedor(monkeypatch, [Resp(503)] * 5 + [_ok("desde el respaldo")])
    p.modelo_respaldo = "gemini-respaldo"
    assert p.complete("s", [{"role": "user", "content": "x"}]) == "desde el respaldo"
    assert "gemini-x:" in enviados[0][0] and "gemini-respaldo:" in enviados[-1][0]


def test_respaldo_inexistente_no_tapa_el_error_original(monkeypatch, sin_pausas):
    p, _ = _proveedor(monkeypatch, [Resp(503)] * 5 + [Resp(404)])
    p.modelo_respaldo = "no-existe"
    with pytest.raises(LLMError, match="saturado"):
        p.complete("s", [{"role": "user", "content": "x"}])


def test_espera_429_usa_retry_delay_y_detecta_cuota_diaria():
    from app.llm.providers.gemini_provider import _espera_429
    assert _espera_429('{"details":[{"retryDelay": "34s"}]}') == 36
    assert _espera_429('{"quotaId": "GenerateRequestsPerDayPerProject"}') == 3600
    assert _espera_429("") == 65
