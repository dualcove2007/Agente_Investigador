
from fastapi import APIRouter

from app.core.config import get_settings
from app.database.session import check_db

router = APIRouter(tags=["salud"])


@router.get("/health")
def health() -> dict:
    db_ok = check_db()

    return {
        "status": "ok" if db_ok else "degraded",
        "app": get_settings().app_name,
        "database": db_ok,
        "redis": None,
        "redis_status": "optional_not_configured",
    }
