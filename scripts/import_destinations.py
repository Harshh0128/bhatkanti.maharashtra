"""Repeatable validation and import script for Maharashtra destinations dataset."""

import argparse
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

from shapely.geometry import Point, shape
from sqlalchemy import select

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.session import SessionLocal  # noqa: E402
from app.models.destination import Destination, DestinationImage  # noqa: E402
from app.models.geography import Category, District, Taluka  # noqa: E402
from app.services.geography_service import normalize_district_slug, slugify  # noqa: E402

DATA_DIR = REPO_ROOT / "data"
DESTINATIONS_FILE = DATA_DIR / "destinations" / "maharashtra_destinations.json"
GEOJSON_DIR = DATA_DIR / "geojson"
TALUKAS_GEO_DIR = GEOJSON_DIR / "talukas"
COVERAGE_REPORT_FILE = DATA_DIR / "sources" / "coverage_report.json"


def load_district_and_taluka_geoms() -> tuple[Dict[str, Any], Dict[str, List[tuple[str, Any]]]]:
    """Load district and taluka polygons for spatial coordinate verification."""
    with (GEOJSON_DIR / "maharashtra_districts.geojson").open("r", encoding="utf-8") as fh:
        dist_gj = json.load(fh)
    dist_geoms = {
        feat["properties"]["slug"]: shape(feat["geometry"])
        for feat in dist_gj.get("features", [])
    }

    taluka_geoms: Dict[str, List[tuple[str, Any]]] = {}
    for slug in dist_geoms:
        t_path = TALUKAS_GEO_DIR / f"{slug}.geojson"
        if t_path.exists():
            with t_path.open("r", encoding="utf-8") as fh:
                t_gj = json.load(fh)
            taluka_geoms[slug] = [
                (feat["properties"]["slug"], shape(feat["geometry"]))
                for feat in t_gj.get("features", [])
            ]
    return dist_geoms, taluka_geoms


def import_destinations(file_path: Path = DESTINATIONS_FILE, update_existing: bool = True) -> int:
    """Validate and upsert destination records into SQLite and generate a coverage report."""
    if not file_path.exists():
        print(f"ERROR: Destination file not found: {file_path}")
        return 1

    with file_path.open("r", encoding="utf-8") as fh:
        raw_data = json.load(fh)
    records: List[Dict[str, Any]] = raw_data if isinstance(raw_data, list) else raw_data.get("destinations", [])

    dist_geoms, taluka_geoms = load_district_and_taluka_geoms()

    db = SessionLocal()
    created = 0
    updated = 0
    skipped = 0
    spatial_warnings: List[str] = []
    errors: List[str] = []
    seen_slugs = set()

    try:
        districts_by_slug = {d.slug: d for d in db.scalars(select(District)).all()}
        categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
        talukas_by_key = {(t.district_id, t.slug): t for t in db.scalars(select(Taluka)).all()}

        for idx, item in enumerate(records, start=1):
            name_en = str(item.get("name_en") or "").strip()
            if not name_en:
                errors.append(f"Record {idx}: missing name_en")
                continue

            slug = str(item.get("slug") or slugify(name_en)).strip().lower()
            if slug in seen_slugs:
                skipped += 1
                spatial_warnings.append(f"Duplicate slug in input skipped: '{slug}'")
                continue
            seen_slugs.add(slug)

            dist_slug = normalize_district_slug(str(item.get("district_slug") or item.get("district") or ""))
            district = districts_by_slug.get(dist_slug)
            if district is None:
                errors.append(f"Record {idx} ({name_en}): unknown district '{item.get('district_slug')}'")
                continue

            cat_slug = slugify(str(item.get("category_slug") or item.get("category") or ""))
            category = categories_by_slug.get(cat_slug)
            if category is None:
                errors.append(f"Record {idx} ({name_en}): unknown category '{item.get('category_slug')}'")
                continue

            lat = float(item["latitude"])
            lng = float(item["longitude"])
            if not (15.4 <= lat <= 22.4 and 72.4 <= lng <= 81.2):
                errors.append(f"Record {idx} ({name_en}): coordinates ({lat}, {lng}) out of Maharashtra bounds")
                continue

            pt = Point(lng, lat)
            dist_poly = dist_geoms.get(dist_slug)
            if dist_poly is not None and not dist_poly.buffer(0.03).contains(pt):
                spatial_warnings.append(
                    f"Coordinate review: '{name_en}' ({lat}, {lng}) is outside buffered boundary of {district.name_en}"
                )

            taluka_id = None
            taluka_slug = str(item.get("taluka_slug") or "").strip().lower()
            if not taluka_slug and dist_slug in taluka_geoms:
                # Infer verified taluka via spatial point-in-polygon when coordinates are inside a taluka polygon
                for t_slug, t_poly in taluka_geoms[dist_slug]:
                    if t_poly.contains(pt):
                        taluka_slug = t_slug
                        break

            if taluka_slug:
                t_obj = talukas_by_key.get((district.id, taluka_slug))
                if t_obj is not None:
                    taluka_id = t_obj.id
                else:
                    spatial_warnings.append(
                        f"Taluka '{taluka_slug}' not found for '{name_en}' in {district.name_en}; leaving taluka unassigned"
                    )

            existing = db.scalar(select(Destination).where(Destination.slug == slug))
            fields = {
                "district_id": district.id,
                "taluka_id": taluka_id,
                "category_id": category.id,
                "name_en": name_en,
                "name_mr": item.get("name_mr"),
                "slug": slug,
                "alternate_names": item.get("alternate_names"),
                "description_en": item["description_en"],
                "description_mr": item.get("description_mr"),
                "latitude": lat,
                "longitude": lng,
                "coordinates_verified": bool(item.get("coordinates_verified", True)),
                "image_url": item.get("image_url"),
                "image_attribution": item.get("image_attribution"),
                "image_license": item.get("image_license"),
                "entry_fee": item.get("entry_fee"),
                "opening_time": item.get("opening_time"),
                "closing_time": item.get("closing_time"),
                "best_time_to_visit": item.get("best_time_to_visit"),
                "travel_information": item.get("travel_information"),
                "historical_information": item.get("historical_information"),
                "historical_information_mr": item.get("historical_information_mr"),
                "accessibility_information": item.get("accessibility_information"),
                "is_featured": bool(item.get("is_featured", False)),
                "is_hidden_gem": bool(item.get("is_hidden_gem", False)),
                "source_url": item.get("source_url"),
                "source_name": item.get("source_name"),
                "last_verified_at": item.get("last_verified_at"),
            }

            if existing is not None:
                if not update_existing:
                    skipped += 1
                    continue
                for k, v in fields.items():
                    setattr(existing, k, v)
                dest_obj = existing
                updated += 1
            else:
                dest_obj = Destination(**fields)
                db.add(dest_obj)
                db.flush()
                created += 1

            # Sync additional gallery images if provided
            gallery = item.get("gallery") or []
            if gallery and dest_obj.id:
                existing_urls = {img.image_url for img in dest_obj.images}
                for g_idx, g_item in enumerate(gallery):
                    g_url = g_item.get("image_url")
                    if g_url and g_url not in existing_urls:
                        db.add(
                            DestinationImage(
                                destination_id=dest_obj.id,
                                image_url=g_url,
                                caption_en=g_item.get("caption_en"),
                                caption_mr=g_item.get("caption_mr"),
                                attribution=g_item.get("attribution"),
                                license=g_item.get("license"),
                                source_url=g_item.get("source_url"),
                                display_order=g_idx,
                            )
                        )

        db.commit()

        from app.services.geography_service import get_coverage_report

        coverage = get_coverage_report(db).model_dump()
        coverage["spatial_warnings"] = spatial_warnings
        coverage["import_errors"] = errors
        COVERAGE_REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
        with COVERAGE_REPORT_FILE.open("w", encoding="utf-8") as fh:
            json.dump(coverage, fh, ensure_ascii=False, indent=2)

        print(
            f"Destinations import complete: created={created}, updated={updated}, "
            f"skipped={skipped}, warnings={len(spatial_warnings)}, errors={len(errors)}"
        )
        if errors:
            for e in errors[:10]:
                print("  ERROR:", e)
            return 1
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import validated Maharashtra destinations into SQLite.")
    parser.add_argument("--file", type=Path, default=DESTINATIONS_FILE, help="Path to destinations JSON file.")
    parser.add_argument("--no-update", action="store_true", help="Skip updating existing slugs.")
    args = parser.parse_args()
    sys.exit(import_destinations(args.file, update_existing=not args.no_update))
