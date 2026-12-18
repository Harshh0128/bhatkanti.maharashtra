"""Authenticated user features: favourites, trip planner, and genuine user reviews."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models.destination import Destination
from app.models.user import Favourite, Review, Trip, TripDestination, User
from app.schemas.user import (
    FavouriteCreate,
    FavouriteOut,
    ReviewCreate,
    ReviewOut,
    ReviewUpdate,
    TripCreate,
    TripDestinationOut,
    TripOut,
    TripUpdate,
)
from app.services.destination_service import get_review_stats_map, resolve_destination, to_destination_card

router = APIRouter(tags=["User Features"])


def _load_destination_with_relations(db: Session, destination_id: int) -> Destination:
    dest = db.scalar(
        select(Destination)
        .options(
            joinedload(Destination.district),
            joinedload(Destination.taluka),
            joinedload(Destination.category),
        )
        .where(Destination.id == destination_id)
    )
    if dest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Destination id {destination_id} not found.",
        )
    return dest


# --- Favourites ---


@router.get("/favourites", response_model=List[FavouriteOut])
def list_favourites(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[FavouriteOut]:
    """List destinations saved by the authenticated user."""
    favs = (
        db.scalars(
            select(Favourite)
            .options(
                joinedload(Favourite.destination).joinedload(Destination.district),
                joinedload(Favourite.destination).joinedload(Destination.taluka),
                joinedload(Favourite.destination).joinedload(Destination.category),
            )
            .where(Favourite.user_id == current_user.id)
            .order_by(Favourite.created_at.desc())
        )
        .unique()
        .all()
    )
    stats = get_review_stats_map(db, [f.destination_id for f in favs])
    return [
        FavouriteOut(
            id=f.id,
            destination_id=f.destination_id,
            created_at=f.created_at,
            destination=to_destination_card(f.destination, stats),
        )
        for f in favs
    ]


@router.post("/favourites", response_model=FavouriteOut, status_code=status.HTTP_201_CREATED)
def add_favourite(
    payload: FavouriteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FavouriteOut:
    """Save a destination to the authenticated user's favourites (idempotent)."""
    dest = _load_destination_with_relations(db, payload.destination_id)
    existing = db.scalar(
        select(Favourite).where(
            Favourite.user_id == current_user.id,
            Favourite.destination_id == dest.id,
        )
    )
    if existing is None:
        existing = Favourite(user_id=current_user.id, destination_id=dest.id)
        db.add(existing)
        db.commit()
        db.refresh(existing)

    stats = get_review_stats_map(db, [dest.id])
    return FavouriteOut(
        id=existing.id,
        destination_id=existing.destination_id,
        created_at=existing.created_at,
        destination=to_destination_card(dest, stats),
    )


@router.delete("/favourites/{destination_id}", status_code=status.HTTP_200_OK)
def remove_favourite(
    destination_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Remove a destination from the authenticated user's favourites."""
    fav = db.scalar(
        select(Favourite).where(
            Favourite.user_id == current_user.id,
            Favourite.destination_id == destination_id,
        )
    )
    if fav is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Favourite not found.",
        )
    db.delete(fav)
    db.commit()
    return {"message": "Removed from favourites."}


# --- Trips ---


def _serialize_trip(db: Session, trip: Trip) -> TripOut:
    dest_ids = [item.destination_id for item in trip.destinations]
    stats = get_review_stats_map(db, dest_ids)
    ordered_items = sorted(trip.destinations, key=lambda x: x.visit_order)
    return TripOut(
        id=trip.id,
        user_id=trip.user_id,
        trip_name=trip.trip_name,
        notes=trip.notes,
        start_date=trip.start_date,
        end_date=trip.end_date,
        created_at=trip.created_at,
        updated_at=trip.updated_at,
        destinations=[
            TripDestinationOut(
                id=item.id,
                destination_id=item.destination_id,
                visit_order=item.visit_order,
                notes=item.notes,
                destination=to_destination_card(item.destination, stats),
            )
            for item in ordered_items
        ],
    )


def _get_owned_trip(db: Session, trip_id: int, user_id: int) -> Trip:
    trip = db.scalar(
        select(Trip)
        .options(
            joinedload(Trip.destinations).joinedload(TripDestination.destination).joinedload(Destination.district),
            joinedload(Trip.destinations).joinedload(TripDestination.destination).joinedload(Destination.taluka),
            joinedload(Trip.destinations).joinedload(TripDestination.destination).joinedload(Destination.category),
        )
        .where(Trip.id == trip_id)
    )
    if trip is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Trip not found.")
    if trip.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this trip.")
    return trip


@router.get("/trips", response_model=List[TripOut])
def list_trips(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[TripOut]:
    """List trips created by the authenticated user."""
    trips = (
        db.scalars(
            select(Trip)
            .options(
                joinedload(Trip.destinations).joinedload(TripDestination.destination).joinedload(Destination.district),
                joinedload(Trip.destinations).joinedload(TripDestination.destination).joinedload(Destination.taluka),
                joinedload(Trip.destinations).joinedload(TripDestination.destination).joinedload(Destination.category),
            )
            .where(Trip.user_id == current_user.id)
            .order_by(Trip.created_at.desc())
        )
        .unique()
        .all()
    )
    return [_serialize_trip(db, t) for t in trips]


@router.post("/trips", response_model=TripOut, status_code=status.HTTP_201_CREATED)
def create_trip(
    payload: TripCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TripOut:
    """Create a new trip itinerary with optional ordered destinations."""
    trip = Trip(
        user_id=current_user.id,
        trip_name=payload.trip_name.strip(),
        notes=payload.notes,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    db.add(trip)
    db.flush()

    seen_dest_ids = set()
    for idx, item in enumerate(sorted(payload.destinations, key=lambda x: x.visit_order), start=1):
        if item.destination_id in seen_dest_ids:
            continue
        _load_destination_with_relations(db, item.destination_id)
        seen_dest_ids.add(item.destination_id)
        db.add(
            TripDestination(
                trip_id=trip.id,
                destination_id=item.destination_id,
                visit_order=idx,
                notes=item.notes,
            )
        )

    db.commit()
    loaded = _get_owned_trip(db, trip.id, current_user.id)
    return _serialize_trip(db, loaded)


@router.get("/trips/{id}", response_model=TripOut)
def get_trip(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TripOut:
    """Read an owned trip itinerary."""
    trip = _get_owned_trip(db, id, current_user.id)
    return _serialize_trip(db, trip)


@router.put("/trips/{id}", response_model=TripOut)
def update_trip(
    id: int,
    payload: TripUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TripOut:
    """Update trip metadata or replace/reorder trip destinations."""
    trip = _get_owned_trip(db, id, current_user.id)
    provided = payload.model_fields_set
    new_start = payload.start_date if "start_date" in provided else trip.start_date
    new_end = payload.end_date if "end_date" in provided else trip.end_date
    if new_start and new_end and new_end < new_start:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="end_date cannot be earlier than start_date.",
        )

    if payload.trip_name is not None:
        trip.trip_name = payload.trip_name.strip()
    if "notes" in provided:
        trip.notes = payload.notes
    trip.start_date = new_start
    trip.end_date = new_end

    if payload.destinations is not None:
        trip.destinations.clear()
        db.flush()
        seen_dest_ids = set()
        for idx, item in enumerate(sorted(payload.destinations, key=lambda x: x.visit_order), start=1):
            if item.destination_id in seen_dest_ids:
                continue
            _load_destination_with_relations(db, item.destination_id)
            seen_dest_ids.add(item.destination_id)
            trip.destinations.append(
                TripDestination(
                    trip_id=trip.id,
                    destination_id=item.destination_id,
                    visit_order=idx,
                    notes=item.notes,
                )
            )

    db.commit()
    reloaded = _get_owned_trip(db, trip.id, current_user.id)
    return _serialize_trip(db, reloaded)


@router.delete("/trips/{id}")
def delete_trip(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete an owned trip."""
    trip = _get_owned_trip(db, id, current_user.id)
    db.delete(trip)
    db.commit()
    return {"message": "Trip deleted successfully."}


# --- Reviews ---


def _serialize_review(r: Review) -> ReviewOut:
    return ReviewOut(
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


@router.get("/destinations/{id}/reviews", response_model=List[ReviewOut])
def list_destination_reviews(id: str, db: Session = Depends(get_db)) -> List[ReviewOut]:
    """List genuine published user reviews for a destination."""
    dest = resolve_destination(db, id)
    reviews = (
        db.scalars(
            select(Review)
            .options(joinedload(Review.user), joinedload(Review.destination))
            .where(Review.destination_id == dest.id, Review.status == "published")
            .order_by(Review.created_at.desc())
        )
        .unique()
        .all()
    )
    return [_serialize_review(r) for r in reviews]


@router.get("/destinations/{id}/reviews/mine", response_model=ReviewOut | None)
def get_own_destination_review(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewOut | None:
    """Return the caller's review, including when moderation has hidden it."""
    dest = resolve_destination(db, id)
    review = db.scalar(
        select(Review)
        .options(joinedload(Review.user), joinedload(Review.destination))
        .where(Review.destination_id == dest.id, Review.user_id == current_user.id)
    )
    return _serialize_review(review) if review else None


@router.post("/destinations/{id}/reviews", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_destination_review(
    id: str,
    payload: ReviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewOut:
    """Submit a genuine review for a destination (one review per user per destination)."""
    dest = resolve_destination(db, id)
    existing = db.scalar(
        select(Review).where(Review.user_id == current_user.id, Review.destination_id == dest.id)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already reviewed this destination. Edit or delete your existing review instead.",
        )

    review = Review(
        user_id=current_user.id,
        destination_id=dest.id,
        rating=payload.rating,
        comment=payload.comment.strip() if payload.comment else None,
        status="published",
    )
    db.add(review)
    db.commit()
    loaded = db.scalar(
        select(Review)
        .options(joinedload(Review.user), joinedload(Review.destination))
        .where(Review.id == review.id)
    )
    return _serialize_review(loaded)


@router.put("/reviews/{id}", response_model=ReviewOut)
def update_review(
    id: int,
    payload: ReviewUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReviewOut:
    """Update the authenticated user's own review."""
    review = db.scalar(
        select(Review)
        .options(joinedload(Review.user), joinedload(Review.destination))
        .where(Review.id == id)
    )
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
    if review.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only edit your own reviews.")

    if payload.rating is not None:
        review.rating = payload.rating
    if payload.comment is not None:
        review.comment = payload.comment.strip() or None
    db.commit()
    db.refresh(review)
    return _serialize_review(review)


@router.delete("/reviews/{id}")
def delete_review(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Delete the authenticated user's own review (or any review as admin)."""
    review = db.get(Review, id)
    if review is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found.")
    if review.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own reviews.")
    db.delete(review)
    db.commit()
    return {"message": "Review deleted successfully."}
