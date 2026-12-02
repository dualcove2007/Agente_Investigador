from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.database.session import init_extensions

settings = get_settings()
setup_logging(settings.debug)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_extensions()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Agente inteligente para evaluación y asesoría de trabajos de investigación.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/")
def root() -> dict:
    return {"app": settings.app_name, "docs": "/docs", "health": "/api/v1/health"}
