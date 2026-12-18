"""Pydantic schemas for destinations, galleries, pagination, and search."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DestinationImageOut(BaseModel):
    """Attributed destination gallery image."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    image_url: str
    caption_en: Optional[str] = None
    caption_mr: Optional[str] = None
    attribution: Optional[str] = None
    license: Optional[str] = None
    source_url: Optional[str] = None
    display_order: int = 0


class DestinationRef(BaseModel):
    """Lightweight linked district/taluka/category metadata."""

    id: int
    name_en: str
    name_mr: Optional[str] = None
    slug: str


class DestinationCardOut(BaseModel):
    """Destination card payload for dashboard lists and map markers."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name_en: str
    name_mr: Optional[str] = None
    slug: str
    alternate_names: Optional[str] = None
    description_en: str
    description_mr: Optional[str] = None
    latitude: float
    longitude: float
    coordinates_verified: bool
    image_url: Optional[str] = None
    image_attribution: Optional[str] = None
    image_license: Optional[str] = None
    is_featured: bool
    is_hidden_gem: bool
    district: DestinationRef
    taluka: Optional[DestinationRef] = None
    category: DestinationRef
    average_rating: Optional[float] = None
    review_count: int = 0


class NearbyDestinationOut(BaseModel):
    """Nearby destination computed by Haversine distance."""

    id: int
    name_en: str
    name_mr: Optional[str] = None
    slug: str
    category_name_en: str
    category_name_mr: str
    district_name_en: str
    latitude: float
    longitude: float
    distance_km: float
    image_url: Optional[str] = None


class DestinationDetailOut(DestinationCardOut):
    """Full destination details including historical/travel info, gallery, and nearby stops."""

    entry_fee: Optional[str] = None
    opening_time: Optional[str] = None
    closing_time: Optional[str] = None
    best_time_to_visit: Optional[str] = None
    travel_information: Optional[str] = None
    historical_information: Optional[str] = None
    historical_information_mr: Optional[str] = None
    accessibility_information: Optional[str] = None
    source_url: Optional[str] = None
    source_name: Optional[str] = None
    last_verified_at: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    images: List[DestinationImageOut] = Field(default_factory=list)
    nearby_destinations: List[NearbyDestinationOut] = Field(default_factory=list)


class DestinationListOut(BaseModel):
    """Paginated destinations collection."""

    items: List[DestinationCardOut]
    total: int
    page: int
    page_size: int
    total_pages: int
    has_ratings: bool = False


class SearchDistrictHit(BaseModel):
    """Autocomplete hit for a district."""

    id: int
    name_en: str
    name_mr: str
    slug: str
    destination_count: int = 0


class SearchTalukaHit(BaseModel):
    """Autocomplete hit for a taluka."""

    id: int
    name_en: str
    name_mr: Optional[str] = None
    slug: str
    district_id: int
    district_name_en: str
    district_slug: str


class SearchCategoryHit(BaseModel):
    """Autocomplete hit for a category."""

    id: int
    name_en: str
    name_mr: str
    slug: str
    icon: str


class SearchDestinationHit(BaseModel):
    """Autocomplete hit for a destination."""

    id: int
    name_en: str
    name_mr: Optional[str] = None
    slug: str
    district_id: int
    district_name_en: str
    district_slug: str
    taluka_id: Optional[int] = None
    taluka_name_en: Optional[str] = None
    taluka_slug: Optional[str] = None
    category_name_en: str
    category_slug: str


class GlobalSearchOut(BaseModel):
    """Grouped global autocomplete search response."""

    query: str
    districts: List[SearchDistrictHit] = Field(default_factory=list)
    talukas: List[SearchTalukaHit] = Field(default_factory=list)
    categories: List[SearchCategoryHit] = Field(default_factory=list)
    destinations: List[SearchDestinationHit] = Field(default_factory=list)


class DestinationBaseIn(BaseModel):
    """Shared validated destination input fields."""

    district_id: int
    taluka_id: Optional[int] = None
    category_id: int
    name_en: str = Field(min_length=2, max_length=180)
    name_mr: Optional[str] = Field(default=None, max_length=220)
    slug: str = Field(min_length=2, max_length=180, pattern=r"^[a-z0-9-]+$")
    alternate_names: Optional[str] = None
    description_en: str = Field(min_length=10)
    description_mr: Optional[str] = None
    latitude: float = Field(ge=15.4, le=22.3)
    longitude: float = Field(ge=72.4, le=81.2)
    coordinates_verified: bool = True
    image_url: Optional[str] = Field(default=None, max_length=500)
    image_attribution: Optional[str] = Field(default=None, max_length=300)
    image_license: Optional[str] = Field(default=None, max_length=120)
    entry_fee: Optional[str] = Field(default=None, max_length=200)
    opening_time: Optional[str] = Field(default=None, max_length=120)
    closing_time: Optional[str] = Field(default=None, max_length=120)
    best_time_to_visit: Optional[str] = Field(default=None, max_length=160)
    travel_information: Optional[str] = None
    historical_information: Optional[str] = None
    historical_information_mr: Optional[str] = None
    accessibility_information: Optional[str] = None
    is_featured: bool = False
    is_hidden_gem: bool = False
    source_url: Optional[str] = Field(default=None, max_length=500)
    source_name: Optional[str] = Field(default=None, max_length=200)
    last_verified_at: Optional[str] = Field(default=None, max_length=40)

    @field_validator("name_en", "description_en", mode="before")
    @classmethod
    def strip_required(cls, v: str) -> str:
        return v.strip() if isinstance(v, str) else v


class DestinationCreate(DestinationBaseIn):
    """Admin create payload."""


class DestinationUpdate(BaseModel):
    """Admin partial update payload."""

    district_id: Optional[int] = None
    taluka_id: Optional[int] = None
    category_id: Optional[int] = None
    name_en: Optional[str] = Field(default=None, min_length=2, max_length=180)
    name_mr: Optional[str] = Field(default=None, max_length=220)
    slug: Optional[str] = Field(default=None, min_length=2, max_length=180, pattern=r"^[a-z0-9-]+$")
    alternate_names: Optional[str] = None
    description_en: Optional[str] = Field(default=None, min_length=10)
    description_mr: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=15.4, le=22.3)
    longitude: Optional[float] = Field(default=None, ge=72.4, le=81.2)
    coordinates_verified: Optional[bool] = None
    image_url: Optional[str] = Field(default=None, max_length=500)
    image_attribution: Optional[str] = Field(default=None, max_length=300)
    image_license: Optional[str] = Field(default=None, max_length=120)
    entry_fee: Optional[str] = Field(default=None, max_length=200)
    opening_time: Optional[str] = Field(default=None, max_length=120)
    closing_time: Optional[str] = Field(default=None, max_length=120)
    best_time_to_visit: Optional[str] = Field(default=None, max_length=160)
    travel_information: Optional[str] = None
    historical_information: Optional[str] = None
    historical_information_mr: Optional[str] = None
    accessibility_information: Optional[str] = None
    is_featured: Optional[bool] = None
    is_hidden_gem: Optional[bool] = None
    source_url: Optional[str] = Field(default=None, max_length=500)
    source_name: Optional[str] = Field(default=None, max_length=200)
    last_verified_at: Optional[str] = Field(default=None, max_length=40)
