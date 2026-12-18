"""Initial MahaExplore schema with district-taluka integrity triggers.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-18 00:00:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "districts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_mr", sa.String(length=160), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("aliases_json", sa.Text(), nullable=True),
        sa.Column("division", sa.String(length=80), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("description_mr", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("has_verified_taluka_map", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("taluka_data_note", sa.Text(), nullable=True),
        sa.CheckConstraint("latitude IS NULL OR (latitude >= -90.0 AND latitude <= 90.0)", name="ck_district_lat"),
        sa.CheckConstraint("longitude IS NULL OR (longitude >= -180.0 AND longitude <= 180.0)", name="ck_district_lng"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name_en"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_districts_name_en", "districts", ["name_en"], unique=True)
    op.create_index("ix_districts_slug", "districts", ["slug"], unique=True)

    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name_en", sa.String(length=80), nullable=False),
        sa.Column("name_mr", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("icon", sa.String(length=60), nullable=False, server_default="MapPin"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name_en"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_categories_slug", "categories", ["slug"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
        sa.Column("preferred_language", sa.String(length=5), nullable=False, server_default="en"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("role IN ('user', 'admin')", name="ck_user_role"),
        sa.CheckConstraint("preferred_language IN ('en', 'mr')", name="ck_user_lang"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "revoked_tokens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("jti"),
    )
    op.create_index("ix_revoked_tokens_jti", "revoked_tokens", ["jti"], unique=True)

    op.create_table(
        "talukas",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district_id", sa.Integer(), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_mr", sa.String(length=160), nullable=True),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=True),
        sa.Column("longitude", sa.Float(), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("has_verified_boundary", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.CheckConstraint("latitude IS NULL OR (latitude >= -90.0 AND latitude <= 90.0)", name="ck_taluka_lat"),
        sa.CheckConstraint("longitude IS NULL OR (longitude >= -180.0 AND longitude <= 180.0)", name="ck_taluka_lng"),
        sa.ForeignKeyConstraint(["district_id"], ["districts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("district_id", "slug", name="uq_taluka_district_slug"),
    )
    op.create_index("ix_talukas_district_id", "talukas", ["district_id"])
    op.create_index("ix_talukas_name_en", "talukas", ["name_en"])
    op.create_index("ix_talukas_slug", "talukas", ["slug"])
    op.create_index("ix_taluka_district_name", "talukas", ["district_id", "name_en"])

    op.create_table(
        "destinations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("district_id", sa.Integer(), nullable=False),
        sa.Column("taluka_id", sa.Integer(), nullable=True),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("name_en", sa.String(length=180), nullable=False),
        sa.Column("name_mr", sa.String(length=220), nullable=True),
        sa.Column("slug", sa.String(length=180), nullable=False),
        sa.Column("alternate_names", sa.Text(), nullable=True),
        sa.Column("description_en", sa.Text(), nullable=False),
        sa.Column("description_mr", sa.Text(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("coordinates_verified", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("image_attribution", sa.String(length=300), nullable=True),
        sa.Column("image_license", sa.String(length=120), nullable=True),
        sa.Column("entry_fee", sa.String(length=200), nullable=True),
        sa.Column("opening_time", sa.String(length=120), nullable=True),
        sa.Column("closing_time", sa.String(length=120), nullable=True),
        sa.Column("best_time_to_visit", sa.String(length=160), nullable=True),
        sa.Column("travel_information", sa.Text(), nullable=True),
        sa.Column("historical_information", sa.Text(), nullable=True),
        sa.Column("historical_information_mr", sa.Text(), nullable=True),
        sa.Column("accessibility_information", sa.Text(), nullable=True),
        sa.Column("is_featured", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_hidden_gem", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("source_name", sa.String(length=200), nullable=True),
        sa.Column("last_verified_at", sa.String(length=40), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("latitude >= -90.0 AND latitude <= 90.0", name="ck_destination_lat"),
        sa.CheckConstraint("longitude >= -180.0 AND longitude <= 180.0", name="ck_destination_lng"),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["district_id"], ["districts.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["taluka_id"], ["talukas.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug"),
    )
    op.create_index("ix_destinations_category_id", "destinations", ["category_id"])
    op.create_index("ix_destinations_district_id", "destinations", ["district_id"])
    op.create_index("ix_destinations_taluka_id", "destinations", ["taluka_id"])
    op.create_index("ix_destinations_name_en", "destinations", ["name_en"])
    op.create_index("ix_destinations_slug", "destinations", ["slug"], unique=True)
    op.create_index("ix_destination_region_category", "destinations", ["district_id", "taluka_id", "category_id"])
    op.create_index("ix_destination_flags", "destinations", ["is_featured", "is_hidden_gem"])

    op.create_table(
        "destination_images",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("destination_id", sa.Integer(), nullable=False),
        sa.Column("image_url", sa.String(length=500), nullable=False),
        sa.Column("caption_en", sa.String(length=240), nullable=True),
        sa.Column("caption_mr", sa.String(length=240), nullable=True),
        sa.Column("attribution", sa.String(length=300), nullable=True),
        sa.Column("license", sa.String(length=120), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["destination_id"], ["destinations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_destination_images_destination_id", "destination_images", ["destination_id"])

    op.create_table(
        "favourites",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("destination_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["destination_id"], ["destinations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "destination_id", name="uq_favourite_user_destination"),
    )
    op.create_index("ix_favourites_destination_id", "favourites", ["destination_id"])
    op.create_index("ix_favourites_user_id", "favourites", ["user_id"])

    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("destination_id", sa.Integer(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="published"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_review_rating_range"),
        sa.CheckConstraint("status IN ('published', 'hidden', 'flagged')", name="ck_review_status"),
        sa.ForeignKeyConstraint(["destination_id"], ["destinations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "destination_id", name="uq_review_user_destination"),
    )
    op.create_index("ix_reviews_destination_id", "reviews", ["destination_id"])
    op.create_index("ix_reviews_user_id", "reviews", ["user_id"])

    op.create_table(
        "trips",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("trip_name", sa.String(length=160), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_trips_user_id", "trips", ["user_id"])

    op.create_table(
        "trip_destinations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("trip_id", sa.Integer(), nullable=False),
        sa.Column("destination_id", sa.Integer(), nullable=False),
        sa.Column("visit_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.CheckConstraint("visit_order >= 1", name="ck_trip_visit_order"),
        sa.ForeignKeyConstraint(["destination_id"], ["destinations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["trip_id"], ["trips.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trip_id", "destination_id", name="uq_trip_destination"),
    )
    op.create_index("ix_trip_destinations_destination_id", "trip_destinations", ["destination_id"])
    op.create_index("ix_trip_destinations_trip_id", "trip_destinations", ["trip_id"])

    # SQLite triggers ensuring destination.taluka_id belongs to destination.district_id
    op.execute(
        """
        CREATE TRIGGER trg_destinations_taluka_district_insert
        BEFORE INSERT ON destinations
        FOR EACH ROW
        WHEN NEW.taluka_id IS NOT NULL
        BEGIN
            SELECT CASE
                WHEN (SELECT district_id FROM talukas WHERE id = NEW.taluka_id) IS NOT NEW.district_id
                THEN RAISE(ABORT, 'Taluka does not belong to assigned district')
            END;
        END;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_destinations_taluka_district_update
        BEFORE UPDATE OF taluka_id, district_id ON destinations
        FOR EACH ROW
        WHEN NEW.taluka_id IS NOT NULL
        BEGIN
            SELECT CASE
                WHEN (SELECT district_id FROM talukas WHERE id = NEW.taluka_id) IS NOT NEW.district_id
                THEN RAISE(ABORT, 'Taluka does not belong to assigned district')
            END;
        END;
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_destinations_taluka_district_update;")
    op.execute("DROP TRIGGER IF EXISTS trg_destinations_taluka_district_insert;")
    op.drop_table("trip_destinations")
    op.drop_table("trips")
    op.drop_table("reviews")
    op.drop_table("favourites")
    op.drop_table("destination_images")
    op.drop_table("destinations")
    op.drop_table("talukas")
    op.drop_table("revoked_tokens")
    op.drop_table("users")
    op.drop_table("categories")
    op.drop_table("districts")
