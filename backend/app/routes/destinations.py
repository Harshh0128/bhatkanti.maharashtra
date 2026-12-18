"""Destination discovery, detail view, and global autocomplete search endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.destination import DestinationDetailOut, DestinationListOut, GlobalSearchOut
from app.services.destination_service import get_destination_detail, global_search, list_destinations

router = APIRouter(tags=["Destinations & Search"])


@router.get("/destinations", response_model=DestinationListOut)
def get_destinations(
    district: Optional[str] = Query(default=None, description="District ID, slug, or historical alias"),
    taluka: Optional[str] = Query(default=None, description="Taluka ID or slug"),
    category: Optional[str] = Query(default=None, description="Category ID or slug"),
    q: Optional[str] = Query(default=None, description="Search query (English, Marathi, or alternate names)"),
    featured: Optional[bool] = Query(default=None),
    hidden_gem: Optional[bool] = Query(default=None),
    sort: str = Query(default="featured", pattern=r"^(featured|name|rating)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=24, ge=1, le=100),
    db: Session = Depends(get_db),
) -> DestinationListOut:
    """List paginated tourist destinations with optional geographical, category, and search filters."""
    return list_destinations(
        db=db,
        district_ref=district,
        taluka_ref=taluka,
        category_ref=category,
        q=q,
        featured=featured,
        hidden_gem=hidden_gem,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/destinations/{id}", response_model=DestinationDetailOut)
def get_destination(id: str, db: Session = Depends(get_db)) -> DestinationDetailOut:
    """Get full details, gallery, attribution, and nearby attractions for a destination."""
    return get_destination_detail(db, id)


@router.get("/search", response_model=GlobalSearchOut)
def search_all(
    q: str = Query(default="", max_length=120),
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db),
) -> GlobalSearchOut:
    """Debounced global search across districts, talukas, categories, and destinations."""
    return global_search(db, query=q, limit=limit)
