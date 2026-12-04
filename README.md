# INVESTIGADOR IA

Agente inteligente para evaluar y asesorar trabajos de investigación universitaria.

## Requisitos
- Docker Desktop (con Docker Compose)
- Node.js 20+
- (Opcional) Python 3.12 para ejecutar pruebas fuera de Docker

## Puesta en marcha

```bash
cp .env.example .env          # y edita POSTGRES_PASSWORD y SECRET_KEY
docker compose up --build     # levanta PostgreSQL+pgvector, Redis y backend
```

En otra terminal:

```bash
cd frontend
npm install
npm run dev
```

- Frontend: http://localhost:5173
- API: http://localhost:8000/docs
- Salud: http://localhost:8000/api/v1/health  → `"status": "ok"`

## Pruebas del backend

```bash
docker compose exec backend pytest -q        # 45 pruebas (la IA se simula, no gasta tu clave)
```

## Migraciones (Alembic)

Se aplican solas al arrancar el backend. Para crear una nueva tras cambiar un modelo:

```bash
docker compose exec backend alembic revision --autogenerate -m "descripcion"
docker compose exec backend alembic upgrade head
```

## Evaluación con IA (Fase 5)

1. En `.env` define `LLM_API_KEY` (y opcionalmente `LLM_MODEL`; si lo dejas vacío se usa `claude-sonnet-5-5`).
2. Reinicia el backend: `docker compose up -d --build backend` (aplica la migración `0002`).
3. En la app: **Nueva evaluación** → sube el PDF → se evalúa en segundo plano y verás el resultado al terminar.

Cómo funciona: el documento ya viene troceado por secciones y páginas; para cada criterio de la rúbrica se
recuperan los fragmentos más relevantes (búsqueda léxica BM25, sin embeddings), el modelo los puntúa y cita
evidencia, y **el código descarta las citas que no aparecen realmente en el texto** y calcula la nota final.
Además hay revisores de metodología, redacción, componente tecnológico y APA, y una síntesis final.
Las notas son siempre una *estimación orientativa*. El texto del documento se envía al proveedor de IA configurado.

Endpoints nuevos: `POST /api/v1/evaluations` (202, procesa en segundo plano), `GET /api/v1/evaluations/{id}`
(estado `procesando | completada | error`), `POST /api/v1/chat` y `GET /api/v1/chat/{conversacion_id}`.


## Proveedores de IA con niveles gratuitos (sin modelos locales)

El backend admite Gemini, Groq y OpenRouter como proveedores en la nube. Para priorizar
el uso sin costo, configura Gemini como principal y Groq/OpenRouter como respaldos:

```env
LLM_PROVIDER=gemini
LLM_API_KEY=tu_clave_gemini
LLM_MODEL=gemini-3.7-flash
LLM_MIN_INTERVAL_S=5

LLM_FALLBACK_PROVIDERS=groq,openrouter
GROQ_API_KEY=tu_clave_groq
GROQ_MODEL=openai/gpt-oss-20b
OPENROUTER_API_KEY=tu_clave_openrouter
OPENROUTER_MODEL=openrouter/free
```

Groq utiliza el endpoint compatible `https://api.groq.com/openai/v1` y OpenRouter
`https://openrouter.ai/api/v1`. `openrouter/free` enruta a un modelo gratuito disponible.
Los niveles gratuitos tienen límites de solicitudes/tokens y pueden cambiar; no son ilimitados.
No configures claves de OpenAI, xAI ni Anthropic si no deseas utilizarlos. El sistema omite
proveedores sin clave. Si un proveedor responde con un error temporal, de cuota o de acceso,
se intenta el siguiente proveedor.

**Privacidad:** el texto del PDF se envía al proveedor que atienda la solicitud. Revisa sus
condiciones antes de subir documentos con datos personales o información confidencial.

## Evaluación del documento completo (lectura única)

Cada evaluación lee el documento **completo** y hace solo 2 llamadas al modelo: una con todos los criterios
de la rúbrica y otra con metodología, redacción, componente tecnológico y APA. Las citas se siguen verificando
contra el texto original y la nota la calcula el código.

- Si Gemini alcanza un límite temporal, el sistema espera (hasta `LLM_MAX_WAIT_S`) y reintenta.
- Un proveedor que no admite el tamaño del prompt (p. ej. Groq gratuito) se omite; nunca se envía una versión recortada.
- Si el documento supera `LLM_CONTEXT_MAX_CHARS`, la evaluación termina con un mensaje claro en vez de evaluar a medias.
- `LLM_CONTEXT_MAX_CHARS=0` activa el modo ahorro por fragmentos (menos exacto).
