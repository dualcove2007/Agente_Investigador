from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración central. Todo se lee de variables de entorno / .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "INVESTIGADOR IA"
    app_env: str = "development"
    debug: bool = True

    # Base de datos y cola
    database_url: str = "postgresql+psycopg://investigador:investigador@localhost:5432/investigador_ia"
    redis_url: str = "redis://localhost:6379/0"

    # Seguridad
    secret_key: str = "cambia-esto-en-produccion"
    access_token_expire_minutes: int = 60

    # CORS (lista separada por comas)
    cors_origins: str = "http://localhost:5173"

    # Archivos
    upload_dir: str = "storage/uploads"
    max_upload_mb: int = 25
    max_pdf_pages: int = 400
    ocr_lang: str = "spa+eng"

    # Límite de intentos en registro/login (por IP, por minuto)
    auth_rate_limit_per_minute: int = 10

    # Capa de IA (se usa desde la Fase 5)
    llm_provider: str = "gemini"
    llm_api_key: str = ""  # compatibilidad: clave del proveedor principal
    llm_model: str = ""  # compatibilidad: modelo del proveedor principal
    llm_fallback_providers: str = "groq"  # orden de respaldo separado por comas
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.7-flash"
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    xai_api_key: str = ""
    xai_model: str = "grok-3-mini"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-3-5-haiku-latest"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    embedding_provider: str = ""
    embedding_api_key: str = ""
    embedding_dimensions: int = 1024
    llm_timeout_s: int = 120
    llm_max_tokens: int = 4096
    llm_fallback_model: str = ""  # compatibilidad con respaldo por modelo dentro de Gemini
    llm_min_interval_s: float = 0.0  # pausa entre llamadas a Gemini
    rag_top_k: int = 6
    # Espera máxima (s) a que un proveedor con límite temporal vuelva a estar disponible antes de rendirse.
    llm_max_wait_s: float = 90.0
    # Si el documento cabe en este tamaño (caracteres) se envía completo a cada agente; 0 = solo fragmentos.
    llm_context_max_chars: int = 700000

    @property
    def llm_model_efectivo(self) -> str:
        if self.llm_model:
            return self.llm_model
        return "gemini-3.7-flash" if self.llm_provider == "gemini" else "claude-sonnet-5-5"

    @property
    def llm_fallback_efectivo(self) -> str:
        return self.llm_fallback_model or ("gemini-2.5-flash" if self.llm_provider == "gemini" else "")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
