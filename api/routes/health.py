from fastapi import APIRouter
from sqlalchemy import text

from api.schemas import HealthResponse
from storage.db import get_session

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    db_status = "ok"
    try:
        async with get_session() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
    return HealthResponse(status="ok", db=db_status)
