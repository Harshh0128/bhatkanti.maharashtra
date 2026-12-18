"""SQLAlchemy models for districts, talukas, and destination categories."""

from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import Boolean, CheckConstraint, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.destination import Destination


class District(Base):
    """Maharashtra administrative district (36 canonical districts)."""

    __tablename__ = "districts"
    __table_args__ = (
        CheckConstraint("latitude IS NULL OR (latitude >= -90.0 AND latitude <= 90.0)", name="ck_district_lat"),
        CheckConstraint("longitude IS NULL OR (longitude >= -180.0 AND longitude <= 180.0)", name="ck_district_lng"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name_en: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    name_mr: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    aliases_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    division: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    description_mr: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    has_verified_taluka_map: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    taluka_data_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    talukas: Mapped[List["Taluka"]] = relationship(
        "Taluka",
        back_populates="district",
        cascade="all, delete-orphan",
        order_by="Taluka.name_en",
    )
    destinations: Mapped[List["Destination"]] = relationship(
        "Destination",
        back_populates="district",
    )


class Taluka(Base):
    """Maharashtra administrative sub-district / taluka / tehsil."""

    __tablename__ = "talukas"
    __table_args__ = (
        UniqueConstraint("district_id", "slug", name="uq_taluka_district_slug"),
        Index("ix_taluka_district_name", "district_id", "name_en"),
        CheckConstraint("latitude IS NULL OR (latitude >= -90.0 AND latitude <= 90.0)", name="ck_taluka_lat"),
        CheckConstraint("longitude IS NULL OR (longitude >= -180.0 AND longitude <= 180.0)", name="ck_taluka_lng"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    district_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("districts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name_en: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    name_mr: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    has_verified_boundary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    district: Mapped["District"] = relationship("District", back_populates="talukas")
    destinations: Mapped[List["Destination"]] = relationship("Destination", back_populates="taluka")


class Category(Base):
    """Tourism destination category."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name_en: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    name_mr: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    icon: Mapped[str] = mapped_column(String(60), nullable=False, default="MapPin")
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    destinations: Mapped[List["Destination"]] = relationship("Destination", back_populates="category")
