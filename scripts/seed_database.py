"""Seed districts, talukas, categories, and optional destinations / admin user into SQLite."""

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List

from alembic import command
from alembic.config import Config
from sqlalchemy import select

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.security import hash_password  # noqa: E402
from app.database.session import SessionLocal  # noqa: E402
from app.models.geography import Category, District, Taluka  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.seed_data import CATEGORIES  # noqa: E402

DATA_DIR = REPO_ROOT / "data"
DISTRICTS_META = DATA_DIR / "geojson" / "districts_metadata.json"
TALUKAS_META = DATA_DIR / "geojson" / "talukas_metadata.json"
DESTINATIONS_FILE = DATA_DIR / "destinations" / "maharashtra_destinations.json"


def run_migrations() -> None:
    """Apply all Alembic migrations up to head."""
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    command.upgrade(alembic_cfg, "head")


def seed_geography_and_categories() -> None:
    """Upsert all 36 districts, 357 talukas, and 11 tourism categories."""
    with DISTRICTS_META.open("r", encoding="utf-8") as fh:
        districts_data: List[Dict[str, Any]] = json.load(fh)
    with TALUKAS_META.open("r", encoding="utf-8") as fh:
        talukas_data: List[Dict[str, Any]] = json.load(fh)

    db = SessionLocal()
    try:
        # 1. Categories
        for cat in CATEGORIES:
            existing = db.scalar(select(Category).where(Category.slug == cat["slug"]))
            if existing is None:
                db.add(Category(**cat))
            else:
                existing.name_en = cat["name_en"]
                existing.name_mr = cat["name_mr"]
                existing.icon = cat["icon"]
                existing.display_order = cat["display_order"]
        db.flush()

        # 2. Districts
        district_by_slug: Dict[str, District] = {}
        for d in districts_data:
            existing = db.scalar(select(District).where(District.slug == d["slug"]))
            aliases_json = json.dumps(d.get("aliases") or [], ensure_ascii=False)
            if existing is None:
                obj = District(
                    name_en=d["name_en"],
                    name_mr=d["name_mr"],
                    slug=d["slug"],
                    aliases_json=aliases_json,
                    division=d.get("division"),
                    description=d.get("description"),
                    description_mr=d.get("description_mr"),
                    latitude=d.get("latitude"),
                    longitude=d.get("longitude"),
                    source_url=d.get("source_url"),
                    has_verified_taluka_map=bool(d.get("has_verified_taluka_map", False)),
                    taluka_data_note=d.get("taluka_data_note"),
                )
                db.add(obj)
                db.flush()
                district_by_slug[d["slug"]] = obj
            else:
                existing.name_en = d["name_en"]
                existing.name_mr = d["name_mr"]
                existing.aliases_json = aliases_json
                existing.division = d.get("division")
                existing.description = d.get("description")
                existing.description_mr = d.get("description_mr")
                existing.latitude = d.get("latitude")
                existing.longitude = d.get("longitude")
                existing.source_url = d.get("source_url")
                existing.has_verified_taluka_map = bool(d.get("has_verified_taluka_map", False))
                existing.taluka_data_note = d.get("taluka_data_note")
                district_by_slug[d["slug"]] = existing
        db.flush()

        # 3. Talukas
        for t in talukas_data:
            dist = district_by_slug[t["district_slug"]]
            existing = db.scalar(
                select(Taluka).where(Taluka.district_id == dist.id, Taluka.slug == t["slug"])
            )
            if existing is None:
                db.add(
                    Taluka(
                        district_id=dist.id,
                        name_en=t["name_en"],
                        name_mr=t.get("name_mr"),
                        slug=t["slug"],
                        latitude=t.get("latitude"),
                        longitude=t.get("longitude"),
                        source_url=t.get("source_url"),
                        has_verified_boundary=bool(t.get("has_verified_boundary", False)),
                    )
                )
            else:
                existing.name_en = t["name_en"]
                existing.name_mr = t.get("name_mr") or existing.name_mr
                existing.latitude = t.get("latitude")
                existing.longitude = t.get("longitude")
                existing.source_url = t.get("source_url")
                existing.has_verified_boundary = bool(t.get("has_verified_boundary", False))

        # 4. Optional environment-configured admin user bootstrap
        admin_email = os.getenv("ADMIN_BOOTSTRAP_EMAIL", "").strip().lower()
        admin_password = os.getenv("ADMIN_BOOTSTRAP_PASSWORD", "").strip()
        if admin_email and admin_password:
            existing_admin = db.scalar(select(User).where(User.email == admin_email))
            if existing_admin is None:
                db.add(
                    User(
                        name="MahaExplore Admin",
                        email=admin_email,
                        password_hash=hash_password(admin_password),
                        role="admin",
                        preferred_language="en",
                    )
                )

        db.commit()
        print(
            f"Seeded {len(CATEGORIES)} categories, {len(districts_data)} districts, "
            f"and {len(talukas_data)} talukas."
        )
    finally:
        db.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate and seed MahaExplore SQLite database.")
    parser.add_argument("--skip-destinations", action="store_true", help="Skip importing destinations JSON.")
    args = parser.parse_args()

    run_migrations()
    seed_geography_and_categories()

    if not args.skip_destinations and DESTINATIONS_FILE.exists():
        from scripts.import_destinations import import_destinations

        return import_destinations(DESTINATIONS_FILE, update_existing=True)
    return 0


if __name__ == "__main__":
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    sys.exit(main())
