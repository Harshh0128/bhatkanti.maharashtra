"""Pydantic schemas for authentication, user profiles, favourites, reviews, and trips."""

from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.schemas.destination import DestinationCardOut


class UserRegister(BaseModel):
    """User registration request."""

    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    preferred_language: str = Field(default="en", pattern=r"^(en|mr)$")


class UserLogin(BaseModel):
    """User sign-in request."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserProfileOut(BaseModel):
    """Safe public/self user representation (never exposes password_hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: str
    preferred_language: str
    created_at: datetime


class UserProfileUpdate(BaseModel):
    """Profile update request."""

    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    preferred_language: Optional[str] = Field(default=None, pattern=r"^(en|mr)$")


class AuthResponse(BaseModel):
    """Auth response returning token, CSRF token, and user profile."""

    access_token: str
    token_type: str = "bearer"
    csrf_token: str
    user: UserProfileOut


class FavouriteCreate(BaseModel):
    """Add destination to user favourites."""

    destination_id: int


class FavouriteOut(BaseModel):
    """Favourite item with nested destination summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    destination_id: int
    created_at: datetime
    destination: DestinationCardOut


class ReviewCreate(BaseModel):
    """Create a destination review."""

    rating: int = Field(ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=2000)


class ReviewUpdate(BaseModel):
    """Update own review."""

    rating: Optional[int] = Field(default=None, ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=2000)


class ReviewOut(BaseModel):
    """Public review response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_name: str
    destination_id: int
    destination_name_en: Optional[str] = None
    rating: int
    comment: Optional[str] = None
    status: str
    created_at: datetime
    updated_at: datetime


class TripDestinationItemIn(BaseModel):
    """Destination entry inside a trip payload."""

    destination_id: int
    visit_order: int = Field(ge=1)
    notes: Optional[str] = Field(default=None, max_length=300)


class TripCreate(BaseModel):
    """Create a planned trip."""

    trip_name: str = Field(min_length=2, max_length=160)
    notes: Optional[str] = Field(default=None, max_length=2000)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    destinations: List[TripDestinationItemIn] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_dates(self) -> "TripCreate":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        return self


class TripUpdate(BaseModel):
    """Update an existing trip and optionally replace/reorder its destinations."""

    trip_name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    notes: Optional[str] = Field(default=None, max_length=2000)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    destinations: Optional[List[TripDestinationItemIn]] = None

    @model_validator(mode="after")
    def validate_dates(self) -> "TripUpdate":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date cannot be earlier than start_date")
        return self


class TripDestinationOut(BaseModel):
    """Ordered trip stop with destination metadata."""

    id: int
    destination_id: int
    visit_order: int
    notes: Optional[str] = None
    destination: DestinationCardOut


class TripOut(BaseModel):
    """Full trip itinerary response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    trip_name: str
    notes: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    created_at: datetime
    updated_at: datetime
    destinations: List[TripDestinationOut] = Field(default_factory=list)
