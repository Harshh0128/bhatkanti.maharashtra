"""Services for querying destinations, computing genuine ratings, nearby stops, and search."""

import math
from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import Select, and_, case, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.destination import Destination
from app.models.geography import Category, District, Taluka
from app.models.user import Review
from app.schemas.destination import (
    DestinationCardOut,
    DestinationDetailOut,
    DestinationImageOut,
    DestinationListOut,
    DestinationRef,
    GlobalSearchOut,
    NearbyDestinationOut,
    SearchCategoryHit,
    SearchDestinationHit,
    SearchDistrictHit,
    SearchTalukaHit,
)
from app.services.geography_service import normalize_district_slug, resolve_district, resolve_taluka


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two WGS84 points in kilometers."""
    radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(d_lon / 2) ** 2
    )
    return 2 * radius_km * math.asin(min(1.0, math.sqrt(a)))


def get_review_stats_map(db: Session, destination_ids: List[int]) -> Dict[int, Tuple[Optional[float], int]]:
    """Fetch genuine published review averages and counts per destination_id."""
    if not destination_ids:
        return {}
    rows = db.execute(
        select(
            Review.destination_id,
            func.avg(Review.rating),
            func.count(Review.id),
        )
        .where(
            Review.destination_id.in_(destination_ids),
            Review.status == "published",
        )
        .group_by(Review.destination_id)
    ).all()
    stats: Dict[int, Tuple[Optional[float], int]] = {}
    for dest_id, avg_val, count_val in rows:
        rounded = round(float(avg_val), 2) if avg_val is not None and count_val > 0 else None
        stats[int(dest_id)] = (rounded, int(count_val))
    return stats


def to_destination_card(
    dest: Destination,
    review_stats: Optional[Dict[int, Tuple[Optional[float], int]]] = None,
) -> DestinationCardOut:
    """Map an ORM Destination (with joined relations) to DestinationCardOut."""
    avg_rating, review_count = (None, 0)
    if review_stats and dest.id in review_stats:
        avg_rating, review_count = review_stats[dest.id]

    return DestinationCardOut(
        id=dest.id,
        name_en=dest.name_en,
        name_mr=dest.name_mr,
        slug=dest.slug,
        alternate_names=dest.alternate_names,
        description_en=dest.description_en,
        description_mr=dest.description_mr,
        latitude=dest.latitude,
        longitude=dest.longitude,
        coordinates_verified=dest.coordinates_verified,
        image_url=dest.image_url,
        image_attribution=dest.image_attribution,
        image_license=dest.image_license,
        is_featured=dest.is_featured,
        is_hidden_gem=dest.is_hidden_gem,
        district=DestinationRef(
            id=dest.district.id,
            name_en=dest.district.name_en,
            name_mr=dest.district.name_mr,
            slug=dest.district.slug,
        ),
        taluka=(
            DestinationRef(
                id=dest.taluka.id,
                name_en=dest.taluka.name_en,
                name_mr=dest.taluka.name_mr,
                slug=dest.taluka.slug,
            )
            if dest.taluka
            else None
        ),
        category=DestinationRef(
            id=dest.category.id,
            name_en=dest.category.name_en,
            name_mr=dest.category.name_mr,
            slug=dest.category.slug,
        ),
        average_rating=avg_rating,
        review_count=review_count,
    )


def _apply_destination_filters(
    stmt: Select,
    db: Session,
    district_ref: Optional[str] = None,
    taluka_ref: Optional[str] = None,
    category_ref: Optional[str] = None,
    q: Optional[str] = None,
    featured: Optional[bool] = None,
    hidden_gem: Optional[bool] = None,
) -> Select:
    resolved_district_id: Optional[int] = None
    if district_ref:
        district = resolve_district(db, district_ref)
        resolved_district_id = district.id
        stmt = stmt.where(Destination.district_id == district.id)

    if taluka_ref:
        taluka = resolve_taluka(db, taluka_ref, district_id=resolved_district_id)
        stmt = stmt.where(Destination.taluka_id == taluka.id)

    if category_ref and category_ref.lower() != "all":
        cat_clean = category_ref.strip().lower()
        if cat_clean == "hidden-gems":
            cat = db.scalar(select(Category).where(Category.slug == "hidden-gems"))
            if cat:
                stmt = stmt.where(
                    or_(Destination.category_id == cat.id, Destination.is_hidden_gem.is_(True))
                )
            else:
                stmt = stmt.where(Destination.is_hidden_gem.is_(True))
        elif cat_clean.isdigit():
            stmt = stmt.where(Destination.category_id == int(cat_clean))
        else:
            cat = db.scalar(select(Category).where(Category.slug == cat_clean))
            if not cat:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Category '{category_ref}' not found.",
                )
            stmt = stmt.where(Destination.category_id == cat.id)

    if featured is not None:
        stmt = stmt.where(Destination.is_featured.is_(featured))

    if hidden_gem is not None:
        stmt = stmt.where(Destination.is_hidden_gem.is_(hidden_gem))

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                Destination.name_en.ilike(pattern),
                Destination.name_mr.ilike(pattern),
                Destination.alternate_names.ilike(pattern),
                Destination.description_en.ilike(pattern),
                Destination.description_mr.ilike(pattern),
                Destination.slug.ilike(pattern),
            )
        )

    return stmt


def list_destinations(
    db: Session,
    district_ref: Optional[str] = None,
    taluka_ref: Optional[str] = None,
    category_ref: Optional[str] = None,
    q: Optional[str] = None,
    featured: Optional[bool] = None,
    hidden_gem: Optional[bool] = None,
    sort: str = "featured",
    page: int = 1,
    page_size: int = 24,
) -> DestinationListOut:
    """Query paginated, filtered, sorted destinations."""
    base_stmt = select(Destination)
    filtered_stmt = _apply_destination_filters(
        base_stmt,
        db=db,
        district_ref=district_ref,
        taluka_ref=taluka_ref,
        category_ref=category_ref,
        q=q,
        featured=featured,
        hidden_gem=hidden_gem,
    )

    total = db.scalar(select(func.count()).select_from(filtered_stmt.subquery())) or 0

    query_stmt = filtered_stmt.options(
        joinedload(Destination.district),
        joinedload(Destination.taluka),
        joinedload(Destination.category),
    )

    sort_key = (sort or "featured").lower()
    if sort_key == "name":
        query_stmt = query_stmt.order_by(Destination.name_en.asc())
    elif sort_key == "rating":
        rating_sub = (
            select(
                Review.destination_id.label("dest_id"),
                func.avg(Review.rating).label("avg_rating"),
                func.count(Review.id).label("rev_count"),
            )
            .where(Review.status == "published")
            .group_by(Review.destination_id)
            .subquery()
        )
        query_stmt = query_stmt.outerjoin(rating_sub, Destination.id == rating_sub.c.dest_id).order_by(
            case((rating_sub.c.avg_rating.is_(None), 1), else_=0),
            rating_sub.c.avg_rating.desc(),
            rating_sub.c.rev_count.desc(),
            Destination.is_featured.desc(),
            Destination.name_en.asc(),
        )
    elif featured and not district_ref:
        query_stmt = query_stmt.order_by(Destination.image_url.is_(None), Destination.name_en.asc())
    else:
        query_stmt = query_stmt.order_by(Destination.is_featured.desc(), Destination.name_en.asc())

    offset = (page - 1) * page_size
    rows = db.scalars(query_stmt.offset(offset).limit(page_size)).unique().all()
    stats = get_review_stats_map(db, [d.id for d in rows])
    items = [to_destination_card(d, stats) for d in rows]
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    has_ratings = bool(stats) or bool(
        db.scalar(
            filtered_stmt.with_only_columns(Destination.id)
            .where(select(Review.id).where(Review.destination_id == Destination.id, Review.status == "published").exists())
            .limit(1)
        )
    )

    return DestinationListOut(
        items=items,
        total=int(total),
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_ratings=has_ratings,
    )


def resolve_destination(db: Session, dest_ref: str) -> Destination:
    """Resolve destination by id or slug with full relationships loaded."""
    ref = dest_ref.strip()
    stmt = select(Destination).options(
        joinedload(Destination.district),
        joinedload(Destination.taluka),
        joinedload(Destination.category),
        joinedload(Destination.images),
    )
    if ref.isdigit():
        dest = db.scalar(stmt.where(Destination.id == int(ref)))
    else:
        dest = db.scalar(stmt.where(Destination.slug == ref.lower()))

    if dest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Destination '{dest_ref}' not found.",
        )
    return dest


def get_destination_detail(db: Session, dest_ref: str) -> DestinationDetailOut:
    """Return full destination detail payload including nearby destinations within 75 km."""
    dest = resolve_destination(db, dest_ref)
    stats = get_review_stats_map(db, [dest.id])
    card = to_destination_card(dest, stats)

    # Compute nearby destinations using genuine coordinates from DB (within ~1.2 deg bounding box first).
    candidates = (
        db.scalars(
            select(Destination)
            .options(joinedload(Destination.district), joinedload(Destination.category))
            .where(
                and_(
                    Destination.id != dest.id,
                    Destination.latitude.between(dest.latitude - 1.1, dest.latitude + 1.1),
                    Destination.longitude.between(dest.longitude - 1.1, dest.longitude + 1.1),
                )
            )
        )
        .unique()
        .all()
    )

    nearby: List[NearbyDestinationOut] = []
    for cand in candidates:
        dist_km = haversine_km(dest.latitude, dest.longitude, cand.latitude, cand.longitude)
        if dist_km <= 80.0:
            nearby.append(
                NearbyDestinationOut(
                    id=cand.id,
                    name_en=cand.name_en,
                    name_mr=cand.name_mr,
                    slug=cand.slug,
                    category_name_en=cand.category.name_en,
                    category_name_mr=cand.category.name_mr,
                    district_name_en=cand.district.name_en,
                    latitude=cand.latitude,
                    longitude=cand.longitude,
                    distance_km=round(dist_km, 1),
                    image_url=cand.image_url,
                )
            )
    nearby.sort(key=lambda item: item.distance_km)

    return DestinationDetailOut(
        **card.model_dump(),
        entry_fee=dest.entry_fee,
        opening_time=dest.opening_time,
        closing_time=dest.closing_time,
        best_time_to_visit=dest.best_time_to_visit,
        travel_information=dest.travel_information,
        historical_information=dest.historical_information,
        historical_information_mr=dest.historical_information_mr,
        accessibility_information=dest.accessibility_information,
        source_url=dest.source_url,
        source_name=dest.source_name,
        last_verified_at=dest.last_verified_at,
        created_at=dest.created_at,
        updated_at=dest.updated_at,
        images=[DestinationImageOut.model_validate(img) for img in dest.images],
        nearby_destinations=nearby[:6],
    )


def global_search(db: Session, query: str, limit: int = 8) -> GlobalSearchOut:
    """Search districts (with historical aliases), talukas, categories, and destinations."""
    clean_q = query.strip()
    if not clean_q:
        return GlobalSearchOut(query="")

    pattern = f"%{clean_q}%"
    alias_slug = normalize_district_slug(clean_q)

    # Districts
    district_rows = db.scalars(
        select(District)
        .where(
            or_(
                District.name_en.ilike(pattern),
                District.name_mr.ilike(pattern),
                District.aliases_json.ilike(pattern),
                District.slug == alias_slug,
            )
        )
        .order_by(District.name_en)
        .limit(limit)
    ).all()
    dest_counts = dict(
        db.execute(
            select(Destination.district_id, func.count(Destination.id)).group_by(Destination.district_id)
        ).all()
    )
    district_hits = [
        SearchDistrictHit(
            id=d.id,
            name_en=d.name_en,
            name_mr=d.name_mr,
            slug=d.slug,
            destination_count=int(dest_counts.get(d.id, 0)),
        )
        for d in district_rows
    ]

    # Talukas
    taluka_rows = (
        db.scalars(
            select(Taluka)
            .options(joinedload(Taluka.district))
            .where(or_(Taluka.name_en.ilike(pattern), Taluka.name_mr.ilike(pattern), Taluka.slug.ilike(pattern)))
            .order_by(Taluka.name_en)
            .limit(limit)
        )
        .unique()
        .all()
    )
    taluka_hits = [
        SearchTalukaHit(
            id=t.id,
            name_en=t.name_en,
            name_mr=t.name_mr,
            slug=t.slug,
            district_id=t.district_id,
            district_name_en=t.district.name_en,
            district_slug=t.district.slug,
        )
        for t in taluka_rows
    ]

    # Categories
    category_rows = db.scalars(
        select(Category)
        .where(or_(Category.name_en.ilike(pattern), Category.name_mr.ilike(pattern), Category.slug.ilike(pattern)))
        .order_by(Category.display_order)
        .limit(limit)
    ).all()
    category_hits = [
        SearchCategoryHit(
            id=c.id,
            name_en=c.name_en,
            name_mr=c.name_mr,
            slug=c.slug,
            icon=c.icon,
        )
        for c in category_rows
    ]

    # Destinations
    dest_rows = (
        db.scalars(
            select(Destination)
            .options(
                joinedload(Destination.district),
                joinedload(Destination.taluka),
                joinedload(Destination.category),
            )
            .where(
                or_(
                    Destination.name_en.ilike(pattern),
                    Destination.name_mr.ilike(pattern),
                    Destination.alternate_names.ilike(pattern),
                    Destination.slug.ilike(pattern),
                )
            )
            .order_by(Destination.is_featured.desc(), Destination.name_en.asc())
            .limit(limit)
        )
        .unique()
        .all()
    )
    dest_hits = [
        SearchDestinationHit(
            id=d.id,
            name_en=d.name_en,
            name_mr=d.name_mr,
            slug=d.slug,
            district_id=d.district_id,
            district_name_en=d.district.name_en,
            district_slug=d.district.slug,
            taluka_id=d.taluka_id,
            taluka_name_en=d.taluka.name_en if d.taluka else None,
            taluka_slug=d.taluka.slug if d.taluka else None,
            category_name_en=d.category.name_en,
            category_slug=d.category.slug,
        )
        for d in dest_rows
    ]

    return GlobalSearchOut(
        query=clean_q,
        districts=district_hits,
        talukas=taluka_hits,
        categories=category_hits,
        destinations=dest_hits,
    )
