"""Health check and public dataset coverage endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.database.session import get_db
from app.schemas.geography import CoverageReportOut
from app.services.geography_service import get_coverage_report

router = APIRouter(tags=["System"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict:
    """Verify API and SQLite database connectivity."""
    settings = get_settings()
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "database": "connected",
    }


@router.get("/coverage", response_model=CoverageReportOut)
def public_coverage_report(db: Session = Depends(get_db)) -> CoverageReportOut:
    """Return transparent geographical and destination dataset coverage across all 36 districts."""
    return get_coverage_report(db)
