"""Districts, talukas, categories, and GeoJSON map endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.destination import DestinationListOut
from app.schemas.geography import CategoryOut, DistrictDetail, DistrictSummary, TalukaOut
from app.services.destination_service import list_destinations
from app.services.geography_service import (
    get_district_detail,
    get_district_talukas_geojson,
    get_maharashtra_geojson,
    list_categories_with_counts,
    list_districts_with_counts,
    list_talukas_for_district,
    resolve_district,
    resolve_taluka,
)

router = APIRouter(tags=["Geography & Maps"])


@router.get("/districts", response_model=List[DistrictSummary])
def get_districts(db: Session = Depends(get_db)) -> List[DistrictSummary]:
    """List all 36 Maharashtra districts with live destination and taluka counts."""
    return list_districts_with_counts(db)


@router.get("/districts/{id}", response_model=DistrictDetail)
def get_district(id: str, db: Session = Depends(get_db)) -> DistrictDetail:
    """Return district details and its talukas by ID, slug, or historical alias."""
    return get_district_detail(db, id)


@router.get("/districts/{id}/talukas", response_model=List[TalukaOut])
def get_district_talukas(id: str, db: Session = Depends(get_db)) -> List[TalukaOut]:
    """List verified talukas belonging to the given district."""
    district = resolve_district(db, id)
    return list_talukas_for_district(db, district.id)


@router.get("/districts/{id}/destinations", response_model=DestinationListOut)
def get_district_destinations(
    id: str,
    taluka: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    featured: Optional[bool] = Query(default=None),
    hidden_gem: Optional[bool] = Query(default=None),
    sort: str = Query(default="featured", pattern=r"^(featured|name|rating)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> DestinationListOut:
    """Filter tourist destinations within a district."""
    return list_destinations(
        db=db,
        district_ref=id,
        taluka_ref=taluka,
        category_ref=category,
        q=q,
        featured=featured,
        hidden_gem=hidden_gem,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/talukas/{id}/destinations", response_model=DestinationListOut)
def get_taluka_destinations(
    id: str,
    district: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    featured: Optional[bool] = Query(default=None),
    hidden_gem: Optional[bool] = Query(default=None),
    sort: str = Query(default="featured", pattern=r"^(featured|name|rating)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> DestinationListOut:
    """Filter tourist destinations within a specific taluka."""
    district_id = resolve_district(db, district).id if district else None
    taluka = resolve_taluka(db, id, district_id=district_id)
    return list_destinations(
        db=db,
        district_ref=str(taluka.district_id),
        taluka_ref=str(taluka.id),
        category_ref=category,
        q=q,
        featured=featured,
        hidden_gem=hidden_gem,
        sort=sort,
        page=page,
        page_size=page_size,
    )


@router.get("/categories", response_model=List[CategoryOut])
def get_categories(db: Session = Depends(get_db)) -> List[CategoryOut]:
    """List tourism categories with live destination counts."""
    return list_categories_with_counts(db)


@router.get("/maps/maharashtra")
def get_state_map_geojson(db: Session = Depends(get_db)) -> dict:
    """Serve verified Maharashtra district boundaries GeoJSON enriched with DB stats."""
    return get_maharashtra_geojson(db)


@router.get("/maps/district/{id}")
def get_district_map_geojson(id: str, db: Session = Depends(get_db)) -> dict:
    """Serve verified district taluka boundaries GeoJSON or explicit limitation payload."""
    return get_district_talukas_geojson(db, id)
