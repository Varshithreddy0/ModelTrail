from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.app.db.session import get_db
from backend.app.schemas.health import HealthCheckResponse
import logging

router = APIRouter()

@router.get("/health", response_model=HealthCheckResponse)
def health_check(db: Session = Depends(get_db)):
    db_status = "unhealthy"
    try:
        # Lightweight query to check database connectivity
        result = db.execute(text("SELECT 1"))
        if result.scalar() == 1:
            db_status = "healthy"
    except Exception as e:
        logging.error(f"Database health check failed: {e}")
        
    return HealthCheckResponse(
        status="ok",
        db_status=db_status,
        message="ModelTrail API is running"
    )
