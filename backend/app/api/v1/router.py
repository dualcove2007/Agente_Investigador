from fastapi import APIRouter

from app.api.v1 import auth, chat, documents, evaluations, health, rubrics

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(documents.router)
api_router.include_router(rubrics.router)
api_router.include_router(evaluations.router)
api_router.include_router(chat.router)
