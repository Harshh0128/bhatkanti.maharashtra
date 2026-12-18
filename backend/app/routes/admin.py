"""Protected administrative endpoints for CRUD, imports, coverage, and review moderation."""

import csv
import io
import json
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.deps import require_admin
from app.database.session import get_db
from app.models.destination import Destination
from app.models.geography import Category, District, Taluka
from app.models.user import Review, User
from app.schemas.admin import (
    CategoryAdminIn,
    DistrictAdminIn,
    ImportSummaryOut,
    ReviewModerationIn,
    TalukaAdminIn,
)
from app.schemas.destination import DestinationCardOut, DestinationCreate, DestinationUpdate
from app.schemas.geography import CategoryOut, CoverageReportOut, DistrictSummary, TalukaOut
from app.schemas.user import ReviewOut
from app.services.destination_service import get_review_stats_map, to_destination_card
from app.services.geography_service import get_coverage_report, get_maharashtra_geojson, normalize_district_slug, parse_aliases, slugify

router = APIRouter(prefix="/admin", tags=["Administration"], dependencies=[Depends(require_admin)])

MAX_UPLOAD_BYTES = 5 * 1024 * 1024


@router.get("/coverage", response_model=CoverageReportOut)
def admin_coverage(db: Session = Depends(get_db)) -> CoverageReportOut:
    """Detailed district, taluka, and destination dataset coverage report."""
    return get_coverage_report(db)


# --- Districts CRUD ---


def _has_district_boundary(db: Session, slug: str) -> bool:
    return any(feature["properties"].get("slug") == slug for feature in get_maharashtra_geojson(db)["features"])


@router.post("/districts", response_model=DistrictSummary, status_code=status.HTTP_201_CREATED)
def admin_create_district(payload: DistrictAdminIn, db: Session = Depends(get_db)) -> DistrictSummary:
    district = District(
        name_en=payload.name_en.strip(),
        name_mr=payload.name_mr.strip(),
        slug=payload.slug.strip().lower(),
        aliases_json=json.dumps(payload.aliases, ensure_ascii=False),
        division=payload.division,
        description=payload.description,
        description_mr=payload.description_mr,
        latitude=payload.latitude,
        longitude=payload.longitude,
        image_url=payload.image_url,
        source_url=payload.source_url,
        has_verified_taluka_map=payload.has_verified_taluka_map,
        taluka_data_note=payload.taluka_data_note,
    )
    db.add(district)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="District already exists.") from exc
    db.refresh(district)
    return DistrictSummary(
        id=district.id,
        name_en=district.name_en,
        name_mr=district.name_mr,
        slug=district.slug,
        aliases=parse_aliases(district.aliases_json),
        division=district.division,
        description=district.description,
        description_mr=district.description_mr,
        latitude=district.latitude,
        longitude=district.longitude,
        image_url=district.image_url,
        has_verified_taluka_map=district.has_verified_taluka_map,
        taluka_data_note=district.taluka_data_note,
    )


@router.put("/districts/{id}", response_model=DistrictSummary)
def admin_update_district(id: int, payload: DistrictAdminIn, db: Session = Depends(get_db)) -> DistrictSummary:
    district = db.get(District, id)
    if district is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="District not found.")
    if district.slug != payload.slug and _has_district_boundary(db, district.slug):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The district slug is used by a published map boundary.")
    district.name_en = payload.name_en.strip()
    district.name_mr = payload.name_mr.strip()
    district.slug = payload.slug.strip().lower()
    district.aliases_json = json.dumps(payload.aliases, ensure_ascii=False)
    district.division = payload.division
    district.description = payload.description
    district.description_mr = payload.description_mr
    district.latitude = payload.latitude
    district.longitude = payload.longitude
    district.image_url = payload.image_url
    district.source_url = payload.source_url
    district.has_verified_taluka_map = payload.has_verified_taluka_map
    district.taluka_data_note = payload.taluka_data_note
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="District slug/name conflict.") from exc
    db.refresh(district)
    return DistrictSummary(
        id=district.id,
        name_en=district.name_en,
        name_mr=district.name_mr,
        slug=district.slug,
        aliases=parse_aliases(district.aliases_json),
        division=district.division,
        description=district.description,
        description_mr=district.description_mr,
        latitude=district.latitude,
        longitude=district.longitude,
        image_url=district.image_url,
        has_verified_taluka_map=district.has_verified_taluka_map,
        taluka_data_note=district.taluka_data_note,
    )


@router.delete("/districts/{id}")
def admin_delete_district(id: int, db: Session = Depends(get_db)) -> dict:
    district = db.get(District, id)
    if district is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="District not found.")
    if _has_district_boundary(db, district.slug) or district.talukas or district.destinations:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This district is in use by boundaries, talukas, or destinations.")
    db.delete(district)
    db.commit()
    return {"message": "District deleted."}


# --- Talukas CRUD ---


@router.post("/talukas", response_model=TalukaOut, status_code=status.HTTP_201_CREATED)
def admin_create_taluka(payload: TalukaAdminIn, db: Session = Depends(get_db)) -> TalukaOut:
    if db.get(District, payload.district_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent district not found.")
    taluka = Taluka(
        district_id=payload.district_id,
        name_en=payload.name_en.strip(),
        name_mr=payload.name_mr,
        slug=payload.slug.strip().lower(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        source_url=payload.source_url,
        has_verified_boundary=payload.has_verified_boundary,
    )
    db.add(taluka)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Taluka slug already exists in district.") from exc
    db.refresh(taluka)
    return TalukaOut.model_validate(taluka)


@router.put("/talukas/{id}", response_model=TalukaOut)
def admin_update_taluka(id: int, payload: TalukaAdminIn, db: Session = Depends(get_db)) -> TalukaOut:
    taluka = db.get(Taluka, id)
    if taluka is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Taluka not found.")
    if db.get(District, payload.district_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent district not found.")
    if taluka.has_verified_boundary and (taluka.slug != payload.slug or taluka.district_id != payload.district_id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The taluka is linked to a published map boundary.")
    taluka.district_id = payload.district_id
    taluka.name_en = payload.name_en.strip()
    taluka.name_mr = payload.name_mr
    taluka.slug = payload.slug.strip().lower()
    taluka.latitude = payload.latitude
    taluka.longitude = payload.longitude
    taluka.source_url = payload.source_url
    taluka.has_verified_boundary = payload.has_verified_boundary
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Taluka conflict.") from exc
    db.refresh(taluka)
    return TalukaOut.model_validate(taluka)


@router.delete("/talukas/{id}")
def admin_delete_taluka(id: int, db: Session = Depends(get_db)) -> dict:
    taluka = db.get(Taluka, id)
    if taluka is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Taluka not found.")
    if taluka.has_verified_boundary:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="The taluka is linked to a published map boundary.")
    db.delete(taluka)
    db.commit()
    return {"message": "Taluka deleted."}


# --- Categories CRUD ---


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def admin_create_category(payload: CategoryAdminIn, db: Session = Depends(get_db)) -> CategoryOut:
    cat = Category(
        name_en=payload.name_en.strip(),
        name_mr=payload.name_mr.strip(),
        slug=payload.slug.strip().lower(),
        icon=payload.icon,
        display_order=payload.display_order,
    )
    db.add(cat)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category already exists.") from exc
    db.refresh(cat)
    return CategoryOut.model_validate(cat)


@router.put("/categories/{id}", response_model=CategoryOut)
def admin_update_category(id: int, payload: CategoryAdminIn, db: Session = Depends(get_db)) -> CategoryOut:
    cat = db.get(Category, id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    cat.name_en = payload.name_en.strip()
    cat.name_mr = payload.name_mr.strip()
    cat.slug = payload.slug.strip().lower()
    cat.icon = payload.icon
    cat.display_order = payload.display_order
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category conflict.") from exc
    db.refresh(cat)
    return CategoryOut.model_validate(cat)


@router.delete("/categories/{id}")
def admin_delete_category(id: int, db: Session = Depends(get_db)) -> dict:
    cat = db.get(Category, id)
    if cat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    try:
        db.delete(cat)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete category that still has destinations assigned.",
        ) from exc
    return {"message": "Category deleted."}


# --- Destinations CRUD ---


def _validate_dest_fk_relations(
    db: Session,
    district_id: int,
    taluka_id: int | None,
    category_id: int,
) -> None:
    if db.get(District, district_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="District not found.")
    if db.get(Category, category_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
    if taluka_id is not None:
        taluka = db.get(Taluka, taluka_id)
        if taluka is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Taluka not found.")
        if taluka.district_id != district_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Taluka '{taluka.name_en}' does not belong to district_id={district_id}.",
            )


def _reload_dest_card(db: Session, dest_id: int) -> DestinationCardOut:
    dest = db.scalar(
        select(Destination)
        .options(
            joinedload(Destination.district),
            joinedload(Destination.taluka),
            joinedload(Destination.category),
        )
        .where(Destination.id == dest_id)
    )
    stats = get_review_stats_map(db, [dest_id])
    return to_destination_card(dest, stats)


@router.post("/destinations", response_model=DestinationCardOut, status_code=status.HTTP_201_CREATED)
def admin_create_destination(payload: DestinationCreate, db: Session = Depends(get_db)) -> DestinationCardOut:
    _validate_dest_fk_relations(db, payload.district_id, payload.taluka_id, payload.category_id)
    dest = Destination(**payload.model_dump())
    db.add(dest)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Destination slug already exists.") from exc
    return _reload_dest_card(db, dest.id)


@router.put("/destinations/{id}", response_model=DestinationCardOut)
def admin_update_destination(
    id: int,
    payload: DestinationUpdate,
    db: Session = Depends(get_db),
) -> DestinationCardOut:
    dest = db.get(Destination, id)
    if dest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Destination not found.")

    update_data = payload.model_dump(exclude_unset=True)
    new_district_id = update_data.get("district_id", dest.district_id)
    new_taluka_id = update_data.get("taluka_id", dest.taluka_id)
    new_category_id = update_data.get("category_id", dest.category_id)
    _validate_dest_fk_relations(db, new_district_id, new_taluka_id, new_category_id)

    for key, val in update_data.items():
        setattr(dest, key, val)
    try:
        db.commit()
    except (IntegrityError, ValueError) as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return _reload_dest_card(db, dest.id)


@router.delete("/destinations/{id}")
def admin_delete_destination(id: int, db: Session = Depends(get_db)) -> dict:
    dest = db.get(Destination, id)
    if dest is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Destination not found.")
    db.delete(dest)
    db.commit()
    return {"message": "Destination deleted."}


# --- CSV / JSON Bulk Import ---


@router.post("/import", response_model=ImportSummaryOut)
async def admin_import_destinations(
    file: UploadFile = File(...),
    update_existing: bool = False,
    db: Session = Depends(get_db),
) -> ImportSummaryOut:
    """Import destinations from validated JSON array or CSV file with duplicate checks."""
    filename = (file.filename or "").lower()
    if not (filename.endswith(".json") or filename.endswith(".csv")):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .json and .csv files are supported.",
        )

    raw_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Import file exceeds 5 MB limit.",
        )

    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File must be UTF-8 encoded.") from exc

    records: List[Dict[str, Any]]
    if filename.endswith(".json"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict) and isinstance(parsed.get("destinations"), list):
                records = parsed["destinations"]
            elif isinstance(parsed, list):
                records = parsed
            else:
                raise ValueError("JSON must be an array or an object with a 'destinations' list.")
        except (json.JSONDecodeError, ValueError) as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    else:
        reader = csv.DictReader(io.StringIO(text))
        records = [dict(row) for row in reader]

    districts_by_slug = {d.slug: d for d in db.scalars(select(District)).all()}
    categories_by_slug = {c.slug: c for c in db.scalars(select(Category)).all()}
    talukas_by_key = {(t.district_id, t.slug): t for t in db.scalars(select(Taluka)).all()}

    created = 0
    updated = 0
    skipped = 0
    errors: List[str] = []

    for idx, row in enumerate(records, start=1):
        try:
            name_en = str(row.get("name_en") or "").strip()
            if not name_en:
                raise ValueError("Missing name_en")

            dist_raw = str(row.get("district_slug") or row.get("district") or "").strip()
            dist_slug = normalize_district_slug(dist_raw)
            district = districts_by_slug.get(dist_slug)
            if district is None:
                raise ValueError(f"Unknown district '{dist_raw}'")

            cat_raw = str(row.get("category_slug") or row.get("category") or "").strip()
            cat_slug = slugify(cat_raw)
            category = categories_by_slug.get(cat_slug)
            if category is None:
                raise ValueError(f"Unknown category '{cat_raw}'")

            taluka_id = None
            taluka_raw = str(row.get("taluka_slug") or row.get("taluka") or "").strip()
            if taluka_raw:
                t_obj = talukas_by_key.get((district.id, slugify(taluka_raw)))
                if t_obj is None:
                    raise ValueError(f"Taluka '{taluka_raw}' not found in district '{district.name_en}'")
                taluka_id = t_obj.id

            lat = float(row["latitude"])
            lng = float(row["longitude"])
            if not (15.4 <= lat <= 22.3 and 72.4 <= lng <= 81.2):
                raise ValueError(f"Coordinates ({lat}, {lng}) outside Maharashtra bounds")

            slug = str(row.get("slug") or slugify(name_en)).strip().lower()
            existing = db.scalar(select(Destination).where(Destination.slug == slug))
            if existing is not None:
                if not update_existing:
                    skipped += 1
                    continue
                existing.district_id = district.id
                existing.taluka_id = taluka_id
                existing.category_id = category.id
                existing.name_en = name_en
                existing.name_mr = row.get("name_mr") or existing.name_mr
                existing.description_en = str(row.get("description_en") or existing.description_en)
                existing.description_mr = row.get("description_mr") or existing.description_mr
                existing.latitude = lat
                existing.longitude = lng
                existing.is_featured = str(row.get("is_featured", "")).lower() in ("1", "true", "yes")
                existing.is_hidden_gem = str(row.get("is_hidden_gem", "")).lower() in ("1", "true", "yes")
                existing.source_url = row.get("source_url") or existing.source_url
                updated += 1
            else:
                dest = Destination(
                    district_id=district.id,
                    taluka_id=taluka_id,
                    category_id=category.id,
                    name_en=name_en,
                    name_mr=row.get("name_mr") or None,
                    slug=slug,
                    alternate_names=row.get("alternate_names") or None,
                    description_en=str(row.get("description_en") or "").strip(),
                    description_mr=row.get("description_mr") or None,
                    latitude=lat,
                    longitude=lng,
                    coordinates_verified=str(row.get("coordinates_verified", "true")).lower() in ("1", "true", "yes"),
                    image_url=row.get("image_url") or None,
                    image_attribution=row.get("image_attribution") or None,
                    image_license=row.get("image_license") or None,
                    entry_fee=row.get("entry_fee") or None,
                    opening_time=row.get("opening_time") or None,
                    closing_time=row.get("closing_time") or None,
                    best_time_to_visit=row.get("best_time_to_visit") or None,
                    travel_information=row.get("travel_information") or None,
                    historical_information=row.get("historical_information") or None,
                    historical_information_mr=row.get("historical_information_mr") or None,
                    accessibility_information=row.get("accessibility_information") or None,
                    is_featured=str(row.get("is_featured", "")).lower() in ("1", "true", "yes"),
                    is_hidden_gem=str(row.get("is_hidden_gem", "")).lower() in ("1", "true", "yes"),
                    source_url=row.get("source_url") or None,
                    source_name=row.get("source_name") or None,
                    last_verified_at=row.get("last_verified_at") or None,
                )
                db.add(dest)
                db.flush()
                created += 1
        except Exception as exc:  # noqa: BLE001
            errors.append(f"Row {idx}: {exc}")

    db.commit()
    return ImportSummaryOut(
        created=created,
        updated=updated,
        skipped_duplicates=skipped,
        errors=errors[:50],
    )


# --- Review Moderation ---


@router.get("/reviews", response_model=List[ReviewOut])
def admin_list_reviews(db: Session = Depends(get_db)) -> List[ReviewOut]:
    """List all reviews across all moderation statuses."""
    reviews = (
        db.scalars(
            select(Review)
            .options(joinedload(Review.user), joinedload(Review.destination))
            .order_by(Review.created_at.desc())
        )
        .unique()
        .all()
    )
    return [
        ReviewOut(
            id=r.id,
            user_id=r.user_id,
            user_name=r.user.name,
            destination_id=r.destination_id,
            destination_name_en=r.destination.name_en if r.destination else None,
            rating=r.rating,
            comment=r.comment,
            status=r.status,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in reviews
    ]


@router.patch("/reviews/{id}", response_model=ReviewOut)
def admin_moderate_review(
    id: int,
    payload: ReviewModerationIn,
    db: Session = Depends(get_db),
) -> ReviewOut:
    """Update review moderation status (published, hidden, flagged)."""
    review = db.scalar(
        select(Review)
        .options(joinedload(Review.user), joinedload(Review.destination))
        .where(Review.id == id)
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
    review.status = payload.status
    db.commit()
    db.refresh(review)
    return ReviewOut(
        id=review.id,
        user_id=review.user_id,
        user_name=review.user.name,
        destination_id=review.destination_id,
        destination_name_en=review.destination.name_en if review.destination else None,
        rating=review.rating,
        comment=review.comment,
        status=review.status,
        created_at=review.created_at,
        updated_at=review.updated_at,
    )


@router.delete("/reviews/{id}")
def admin_delete_review(id: int, db: Session = Depends(get_db)) -> dict:
    """Permanently delete a review."""
    review = db.get(Review, id)
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
    db.delete(review)
    db.commit()
    return {"message": "Review deleted."}
