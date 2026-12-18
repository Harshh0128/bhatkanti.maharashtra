"""Pydantic schemas for protected administrative CRUD, moderation, and imports."""

from typing import List, Optional

from pydantic import BaseModel, Field


class DistrictAdminIn(BaseModel):
    """Admin create/update payload for a district."""

    name_en: str = Field(min_length=2, max_length=120)
    name_mr: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    aliases: List[str] = Field(default_factory=list)
    division: Optional[str] = Field(default=None, max_length=80)
    description: Optional[str] = None
    description_mr: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=15.0, le=22.5)
    longitude: Optional[float] = Field(default=None, ge=72.0, le=81.5)
    image_url: Optional[str] = Field(default=None, max_length=500)
    source_url: Optional[str] = Field(default=None, max_length=500)
    has_verified_taluka_map: bool = False
    taluka_data_note: Optional[str] = None


class TalukaAdminIn(BaseModel):
    """Admin create/update payload for a taluka."""

    district_id: int
    name_en: str = Field(min_length=2, max_length=120)
    name_mr: Optional[str] = Field(default=None, max_length=160)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    latitude: Optional[float] = Field(default=None, ge=15.0, le=22.5)
    longitude: Optional[float] = Field(default=None, ge=72.0, le=81.5)
    source_url: Optional[str] = Field(default=None, max_length=500)
    has_verified_boundary: bool = False


class CategoryAdminIn(BaseModel):
    """Admin create/update payload for a category."""

    name_en: str = Field(min_length=2, max_length=80)
    name_mr: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9-]+$")
    icon: str = Field(default="MapPin", max_length=60)
    display_order: int = 0


class ReviewModerationIn(BaseModel):
    """Admin review moderation status update."""

    status: str = Field(pattern=r"^(published|hidden|flagged)$")


class ImportSummaryOut(BaseModel):
    """Summary returned by CSV/JSON bulk destination import."""

    created: int
    updated: int
    skipped_duplicates: int
    errors: List[str] = Field(default_factory=list)
