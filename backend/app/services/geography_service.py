"""Services for districts, talukas, canonical name normalization, GeoJSON loading, and coverage."""

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.destination import Destination
from app.models.geography import Category, District, Taluka
from app.schemas.geography import (
    CategoryOut,
    CoverageReportOut,
    DistrictCoverageItem,
    DistrictDetail,
    DistrictSummary,
    TalukaOut,
)

# Canonical normalization for renamed / alternate Maharashtra district names.
DISTRICT_ALIAS_TO_SLUG: Dict[str, str] = {
    "ahmednagar": "ahilyanagar",
    "ahmadnagar": "ahilyanagar",
    "ahilya nagar": "ahilyanagar",
    "ahilyanagar": "ahilyanagar",
    "aurangabad": "chhatrapati-sambhajinagar",
    "chhatrapati sambhajinagar": "chhatrapati-sambhajinagar",
    "chhatrapatisambhajinagar": "chhatrapati-sambhajinagar",
    "sambhajinagar": "chhatrapati-sambhajinagar",
    "osmanabad": "dharashiv",
    "dharashiv": "dharashiv",
    "mumbai": "mumbai-city",
    "greater bombay": "mumbai-city",
    "mumbai city": "mumbai-city",
    "mumbai suburban": "mumbai-suburban",
    "raigarh": "raigad",
    "raigad": "raigad",
    "buldana": "buldhana",
    "buldhana": "buldhana",
    "gondiya": "gondia",
    "gondia": "gondia",
    "garchiroli": "gadchiroli",
    "bid": "beed",
    "beed": "beed",
    "yeotmal": "yavatmal",
}


def slugify(text: str) -> str:
    """Create a lowercase hyphenated ASCII slug."""
    cleaned = re.sub(r"[^a-z0-9]+", "-", text.strip().lower())
    return cleaned.strip("-")


def normalize_district_slug(name_or_slug: str) -> str:
    """Normalize historical/alternate district names to canonical district slug."""
    raw = name_or_slug.strip().lower()
    if raw in DISTRICT_ALIAS_TO_SLUG:
        return DISTRICT_ALIAS_TO_SLUG[raw]
    s = slugify(raw)
    return DISTRICT_ALIAS_TO_SLUG.get(s.replace("-", " "), DISTRICT_ALIAS_TO_SLUG.get(s, s))


def parse_aliases(aliases_json: Optional[str]) -> List[str]:
    """Safely deserialize district aliases JSON list."""
    if not aliases_json:
        return []
    try:
        loaded = json.loads(aliases_json)
        if isinstance(loaded, list):
            return [str(item) for item in loaded if item]
    except json.JSONDecodeError:
        pass
    return []


def resolve_district(db: Session, district_ref: str) -> District:
    """Resolve a district by numeric id, canonical slug, or historical alias."""
    ref = district_ref.strip()
    if ref.isdigit():
        district = db.get(District, int(ref))
        if district:
            return district

    canonical_slug = normalize_district_slug(ref)
    district = db.scalar(select(District).where(District.slug == canonical_slug))
    if district:
        return district

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"District '{district_ref}' not found.",
    )


def resolve_taluka(db: Session, taluka_ref: str, district_id: Optional[int] = None) -> Taluka:
    """Resolve a taluka by numeric id or slug (optionally scoped by district_id)."""
    ref = taluka_ref.strip()
    if ref.isdigit():
        taluka = db.get(Taluka, int(ref))
        if taluka and (district_id is None or taluka.district_id == district_id):
            return taluka

    slug = slugify(ref)
    stmt = select(Taluka).where(Taluka.slug == slug)
    if district_id is not None:
        stmt = stmt.where(Taluka.district_id == district_id)
    taluka = db.scalar(stmt)
    if taluka:
        return taluka

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Taluka '{taluka_ref}' not found.",
    )


def list_districts_with_counts(db: Session) -> List[DistrictSummary]:
    """Return all Maharashtra districts with live destination and taluka counts."""
    dest_counts = dict(
        db.execute(
            select(Destination.district_id, func.count(Destination.id)).group_by(Destination.district_id)
        ).all()
    )
    taluka_counts = dict(
        db.execute(select(Taluka.district_id, func.count(Taluka.id)).group_by(Taluka.district_id)).all()
    )
    districts = db.scalars(select(District).order_by(District.name_en)).all()
    return [
        DistrictSummary(
            id=d.id,
            name_en=d.name_en,
            name_mr=d.name_mr,
            slug=d.slug,
            aliases=parse_aliases(d.aliases_json),
            division=d.division,
            description=d.description,
            description_mr=d.description_mr,
            latitude=d.latitude,
            longitude=d.longitude,
            image_url=d.image_url,
            has_verified_taluka_map=d.has_verified_taluka_map,
            taluka_data_note=d.taluka_data_note,
            destination_count=int(dest_counts.get(d.id, 0)),
            taluka_count=int(taluka_counts.get(d.id, 0)),
        )
        for d in districts
    ]


def get_district_detail(db: Session, district_ref: str) -> DistrictDetail:
    """Return full district info with talukas and destination counts."""
    d = resolve_district(db, district_ref)
    talukas = list_talukas_for_district(db, d.id)
    dest_count = db.scalar(select(func.count(Destination.id)).where(Destination.district_id == d.id)) or 0
    return DistrictDetail(
        id=d.id,
        name_en=d.name_en,
        name_mr=d.name_mr,
        slug=d.slug,
        aliases=parse_aliases(d.aliases_json),
        division=d.division,
        description=d.description,
        description_mr=d.description_mr,
        latitude=d.latitude,
        longitude=d.longitude,
        image_url=d.image_url,
        source_url=d.source_url,
        has_verified_taluka_map=d.has_verified_taluka_map,
        taluka_data_note=d.taluka_data_note,
        destination_count=int(dest_count),
        taluka_count=len(talukas),
        talukas=talukas,
    )


def list_talukas_for_district(db: Session, district_id: int) -> List[TalukaOut]:
    """Return talukas of a district with destination counts."""
    dest_counts = dict(
        db.execute(
            select(Destination.taluka_id, func.count(Destination.id))
            .where(Destination.district_id == district_id, Destination.taluka_id.is_not(None))
            .group_by(Destination.taluka_id)
        ).all()
    )
    talukas = db.scalars(
        select(Taluka).where(Taluka.district_id == district_id).order_by(Taluka.name_en)
    ).all()
    return [
        TalukaOut(
            id=t.id,
            district_id=t.district_id,
            name_en=t.name_en,
            name_mr=t.name_mr,
            slug=t.slug,
            latitude=t.latitude,
            longitude=t.longitude,
            source_url=t.source_url,
            has_verified_boundary=t.has_verified_boundary,
            destination_count=int(dest_counts.get(t.id, 0)),
        )
        for t in talukas
    ]


def list_categories_with_counts(db: Session) -> List[CategoryOut]:
    """Return tourism categories with live destination counts."""
    cat_counts = dict(
        db.execute(
            select(Destination.category_id, func.count(Destination.id)).group_by(Destination.category_id)
        ).all()
    )
    hidden_gem_count = db.scalar(
        select(func.count(Destination.id)).where(Destination.is_hidden_gem.is_(True))
    ) or 0
    categories = db.scalars(select(Category).order_by(Category.display_order, Category.name_en)).all()
    results: List[CategoryOut] = []
    for c in categories:
        count = int(cat_counts.get(c.id, 0))
        if c.slug == "hidden-gems":
            # Include destinations flagged is_hidden_gem even when their primary category differs.
            flagged_or_cat = db.scalar(
                select(func.count(Destination.id)).where(
                    (Destination.category_id == c.id) | (Destination.is_hidden_gem.is_(True))
                )
            )
            count = int(flagged_or_cat or hidden_gem_count)
        results.append(
            CategoryOut(
                id=c.id,
                name_en=c.name_en,
                name_mr=c.name_mr,
                slug=c.slug,
                icon=c.icon,
                display_order=c.display_order,
                destination_count=count,
            )
        )
    return results


@lru_cache(maxsize=4)
def _read_geojson_cached(file_path_str: str, mtime_ns: int) -> Dict[str, Any]:
    """Read and parse a local GeoJSON file (cache invalidates automatically on mtime change)."""
    _ = mtime_ns
    path = Path(file_path_str)
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _load_geojson_file(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"GeoJSON dataset '{path.name}' is not available.",
        )
    try:
        return _read_geojson_cached(str(path), path.stat().st_mtime_ns)
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Invalid GeoJSON dataset '{path.name}': {exc}",
        ) from exc


def get_maharashtra_geojson(db: Session) -> Dict[str, Any]:
    """Serve Maharashtra districts GeoJSON enriched with live database district metadata."""
    settings = get_settings()
    path = settings.geojson_dir / "maharashtra_districts.geojson"
    geojson = _load_geojson_file(path)

    districts = list_districts_with_counts(db)
    by_slug = {d.slug: d for d in districts}

    enriched_features: List[Dict[str, Any]] = []
    for feature in geojson.get("features", []):
        props = dict(feature.get("properties") or {})
        raw_slug = props.get("slug") or props.get("district_slug") or props.get("name_en") or props.get("district") or ""
        norm_slug = normalize_district_slug(str(raw_slug))
        dist = by_slug.get(norm_slug)
        if dist:
            props.update(
                {
                    "district_id": dist.id,
                    "slug": dist.slug,
                    "name_en": dist.name_en,
                    "name_mr": dist.name_mr,
                    "division": dist.division,
                    "destination_count": dist.destination_count,
                    "taluka_count": dist.taluka_count,
                    "has_verified_taluka_map": dist.has_verified_taluka_map,
                }
            )
        enriched_features.append(
            {
                "type": "Feature",
                "geometry": feature.get("geometry"),
                "properties": props,
            }
        )

    return {
        "type": "FeatureCollection",
        "metadata": {
            **(geojson.get("metadata") or {}),
            "district_count": len(enriched_features),
        },
        "features": enriched_features,
    }


def get_district_talukas_geojson(db: Session, district_ref: str) -> Dict[str, Any]:
    """Serve verified district taluka GeoJSON enriched with DB talukas, or honest unavailable status."""
    district = resolve_district(db, district_ref)
    settings = get_settings()
    taluka_file = settings.talukas_geojson_dir / f"{district.slug}.geojson"
    talukas = list_talukas_for_district(db, district.id)
    taluka_by_slug = {t.slug: t for t in talukas}
    taluka_by_name = {t.name_en.lower(): t for t in talukas}

    if not taluka_file.exists():
        return {
            "type": "FeatureCollection",
            "available": False,
            "district": {
                "id": district.id,
                "slug": district.slug,
                "name_en": district.name_en,
                "name_mr": district.name_mr,
                "has_verified_taluka_map": False,
                "taluka_data_note": district.taluka_data_note
                or "Verified taluka boundary geometry is currently unavailable for this district. Use the verified taluka selector below.",
            },
            "talukas": [t.model_dump() for t in talukas],
            "features": [],
        }

    geojson = _load_geojson_file(taluka_file)
    enriched_features: List[Dict[str, Any]] = []
    for feature in geojson.get("features", []):
        props = dict(feature.get("properties") or {})
        raw_slug = str(props.get("slug") or "")
        raw_name = str(props.get("name_en") or props.get("taluka") or props.get("sdtname") or "")
        t = taluka_by_slug.get(raw_slug) or taluka_by_slug.get(slugify(raw_name)) or taluka_by_name.get(raw_name.lower())
        if t:
            props.update(
                {
                    "taluka_id": t.id,
                    "district_id": district.id,
                    "district_slug": district.slug,
                    "slug": t.slug,
                    "name_en": t.name_en,
                    "name_mr": t.name_mr,
                    "destination_count": t.destination_count,
                }
            )
        enriched_features.append(
            {
                "type": "Feature",
                "geometry": feature.get("geometry"),
                "properties": props,
            }
        )

    return {
        "type": "FeatureCollection",
        "available": len(enriched_features) > 0,
        "metadata": geojson.get("metadata") or {},
        "district": {
            "id": district.id,
            "slug": district.slug,
            "name_en": district.name_en,
            "name_mr": district.name_mr,
            "has_verified_taluka_map": district.has_verified_taluka_map and len(enriched_features) > 0,
            "taluka_data_note": district.taluka_data_note,
        },
        "talukas": [t.model_dump() for t in talukas],
        "features": enriched_features,
    }


def get_coverage_report(db: Session) -> CoverageReportOut:
    """Compute real-time geographical and destination dataset coverage across Maharashtra."""
    districts = db.scalars(select(District).order_by(District.name_en)).all()
    taluka_totals = dict(
        db.execute(select(Taluka.district_id, func.count(Taluka.id)).group_by(Taluka.district_id)).all()
    )
    taluka_boundary_totals = dict(
        db.execute(
            select(Taluka.district_id, func.count(Taluka.id))
            .where(Taluka.has_verified_boundary.is_(True))
            .group_by(Taluka.district_id)
        ).all()
    )
    dest_totals = dict(
        db.execute(
            select(Destination.district_id, func.count(Destination.id)).group_by(Destination.district_id)
        ).all()
    )
    talukas_covered = dict(
        db.execute(
            select(Destination.district_id, func.count(func.distinct(Destination.taluka_id)))
            .where(Destination.taluka_id.is_not(None))
            .group_by(Destination.district_id)
        ).all()
    )

    items: List[DistrictCoverageItem] = []
    for d in districts:
        items.append(
            DistrictCoverageItem(
                district_id=d.id,
                name_en=d.name_en,
                name_mr=d.name_mr,
                slug=d.slug,
                has_verified_taluka_map=d.has_verified_taluka_map,
                taluka_data_note=d.taluka_data_note,
                taluka_count=int(taluka_totals.get(d.id, 0)),
                talukas_with_boundaries=int(taluka_boundary_totals.get(d.id, 0)),
                destination_count=int(dest_totals.get(d.id, 0)),
                talukas_with_destinations=int(talukas_covered.get(d.id, 0)),
            )
        )

    total_destinations = db.scalar(select(func.count(Destination.id))) or 0
    verified_destinations = db.scalar(
        select(func.count(Destination.id)).where(Destination.coordinates_verified.is_(True))
    ) or 0
    featured_destinations = db.scalar(
        select(func.count(Destination.id)).where(Destination.is_featured.is_(True))
    ) or 0
    hidden_gems = db.scalar(
        select(func.count(Destination.id)).where(Destination.is_hidden_gem.is_(True))
    ) or 0

    return CoverageReportOut(
        total_districts=len(districts),
        districts_with_taluka_maps=sum(1 for i in items if i.has_verified_taluka_map),
        total_talukas=sum(i.taluka_count for i in items),
        talukas_with_boundaries=sum(i.talukas_with_boundaries for i in items),
        total_destinations=int(total_destinations),
        verified_destinations=int(verified_destinations),
        featured_destinations=int(featured_destinations),
        hidden_gems=int(hidden_gems),
        districts=items,
    )
