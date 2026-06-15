"""
Health / readiness endpoint.
"""

from fastapi import APIRouter, Depends
from app.core.database import database

router = APIRouter()


@router.get("/health", summary="Health check")
async def health_check():
    db_ok = False
    try:
        await database.execute("SELECT 1")
        db_ok = True
    except Exception:
        pass

    return {"status": "ok" if db_ok else "degraded", "database": db_ok}