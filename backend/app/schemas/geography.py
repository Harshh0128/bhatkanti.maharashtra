"""Pydantic schemas for districts, talukas, categories, and coverage."""

from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CategoryOut(BaseModel):
    """Public category response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name_en: str
    name_mr: str
    slug: str
    icon: str
    display_order: int = 0
    destination_count: int = 0


class TalukaOut(BaseModel):
    """Public taluka response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    district_id: int
    name_en: str
    name_mr: Optional[str] = None
    slug: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    source_url: Optional[str] = None
    has_verified_boundary: bool = False
    destination_count: int = 0


class DistrictSummary(BaseModel):
    """District summary for lists, state map overlays, and selectors."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name_en: str
    name_mr: str
    slug: str
    aliases: List[str] = Field(default_factory=list)
    division: Optional[str] = None
    description: Optional[str] = None
    description_mr: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    image_url: Optional[str] = None
    has_verified_taluka_map: bool = False
    taluka_data_note: Optional[str] = None
    destination_count: int = 0
    taluka_count: int = 0


class DistrictDetail(DistrictSummary):
    """District details including its talukas."""

    source_url: Optional[str] = None
    talukas: List[TalukaOut] = Field(default_factory=list)


class DistrictCoverageItem(BaseModel):
    """Coverage breakdown for a single district."""

    district_id: int
    name_en: str
    name_mr: str
    slug: str
    has_verified_taluka_map: bool
    taluka_data_note: Optional[str] = None
    taluka_count: int
    talukas_with_boundaries: int
    destination_count: int
    talukas_with_destinations: int


class CoverageReportOut(BaseModel):
    """Overall Maharashtra dataset and map coverage diagnostics."""

    total_districts: int
    districts_with_taluka_maps: int
    total_talukas: int
    talukas_with_boundaries: int
    total_destinations: int
    verified_destinations: int
    featured_destinations: int
    hidden_gems: int
    districts: List[DistrictCoverageItem]
