"""ORM model exports for Alembic metadata discovery and app usage."""

from app.models.destination import Destination, DestinationImage
from app.models.geography import Category, District, Taluka
from app.models.user import Favourite, Review, RevokedToken, Trip, TripDestination, User

__all__ = [
    "Category",
    "Destination",
    "DestinationImage",
    "District",
    "Favourite",
    "Review",
    "RevokedToken",
    "Taluka",
    "Trip",
    "TripDestination",
    "User",
]
