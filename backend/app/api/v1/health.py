import redis
from fastapi import APIRouter

from app.core.config import get_settings
from app.database.session import check_db

router = APIRouter(tags=["salud"])


def _check_redis() -> bool:
    try:
        client = redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=2)
        return bool(client.ping())
    except Exception:
        return False


@router.get("/health")
def health() -> dict:
    db_ok = check_db()
    redis_ok = _check_redis()
    return {
        "status": "ok" if (db_ok and redis_ok) else "degraded",
        "app": get_settings().app_name,
        "database": db_ok,
        "redis": redis_ok,
    }
