"""SQLAlchemy models for tourist destinations and their attributed images."""

from datetime import datetime, timezone
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    event,
)
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.geography import Category, District, Taluka
    from app.models.user import Favourite, Review, TripDestination


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Destination(Base):
    """Tourist destination inside Maharashtra."""

    __tablename__ = "destinations"
    __table_args__ = (
        CheckConstraint("latitude >= -90.0 AND latitude <= 90.0", name="ck_destination_lat"),
        CheckConstraint("longitude >= -180.0 AND longitude <= 180.0", name="ck_destination_lng"),
        Index("ix_destination_region_category", "district_id", "taluka_id", "category_id"),
        Index("ix_destination_flags", "is_featured", "is_hidden_gem"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("districts.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    taluka_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("talukas.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    category_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name_en: Mapped[str] = mapped_column(String(180), nullable=False, index=True)
    name_mr: Mapped[Optional[str]] = mapped_column(String(220), nullable=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    alternate_names: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_en: Mapped[str] = mapped_column(Text, nullable=False)
    description_mr: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    coordinates_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    image_attribution: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    image_license: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    entry_fee: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    opening_time: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    closing_time: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    best_time_to_visit: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    travel_information: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    historical_information: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    historical_information_mr: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    accessibility_information: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    is_featured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_hidden_gem: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    last_verified_at: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    district: Mapped["District"] = relationship("District", back_populates="destinations")
    taluka: Mapped[Optional["Taluka"]] = relationship("Taluka", back_populates="destinations")
    category: Mapped["Category"] = relationship("Category", back_populates="destinations")
    images: Mapped[List["DestinationImage"]] = relationship(
        "DestinationImage",
        back_populates="destination",
        cascade="all, delete-orphan",
        order_by="DestinationImage.display_order",
    )
    favourites: Mapped[List["Favourite"]] = relationship(
        "Favourite",
        back_populates="destination",
        cascade="all, delete-orphan",
    )
    reviews: Mapped[List["Review"]] = relationship(
        "Review",
        back_populates="destination",
        cascade="all, delete-orphan",
    )
    trip_items: Mapped[List["TripDestination"]] = relationship(
        "TripDestination",
        back_populates="destination",
        cascade="all, delete-orphan",
    )


class DestinationImage(Base):
    """Additional attributed gallery images for a destination."""

    __tablename__ = "destination_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    destination_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("destinations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    caption_en: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    caption_mr: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    attribution: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    license: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    destination: Mapped["Destination"] = relationship("Destination", back_populates="images")


@event.listens_for(Session, "before_flush")
def validate_destination_taluka_membership(session: Session, _flush_context, _instances) -> None:
    """Enforce that destination.taluka belongs to destination.district."""
    from app.models.geography import Taluka

    for obj in list(session.new) + list(session.dirty):
        if isinstance(obj, Destination) and obj.taluka_id is not None:
            taluka = obj.taluka if obj.taluka is not None else session.get(Taluka, obj.taluka_id)
            if taluka is None:
                raise ValueError(f"Taluka id {obj.taluka_id} does not exist.")
            if taluka.district_id != obj.district_id:
                raise ValueError(
                    f"Taluka '{taluka.name_en}' (district_id={taluka.district_id}) "
                    f"does not belong to district_id={obj.district_id}."
                )
