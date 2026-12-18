"""Pytest fixtures providing isolated migrated SQLite DB and FastAPI TestClient."""

import json
from pathlib import Path
import sys
from typing import Generator

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rate_limit import auth_rate_limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.database.session import create_db_engine, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.destination import Destination  # noqa: E402
from app.models.geography import Category, District, Taluka  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.seed_data import CATEGORIES  # noqa: E402


@pytest.fixture()
def test_db_session(tmp_path: Path, monkeypatch) -> Generator[Session, None, None]:
    """Create a fresh SQLite DB, apply Alembic migrations, seed geography & sample destinations."""
    db_path = tmp_path / "test_mahaexplore.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)

    from app.core.config import get_settings

    get_settings.cache_clear()

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(db_url)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)
    db = TestingSessionLocal()

    try:
        # Seed categories
        for cat in CATEGORIES:
            db.add(Category(**cat))
        db.flush()

        # Seed all 36 districts & 357 talukas from metadata
        with (REPO_ROOT / "data" / "geojson" / "districts_metadata.json").open("r", encoding="utf-8") as fh:
            dists = json.load(fh)
        dist_map = {}
        for d in dists:
            obj = District(
                name_en=d["name_en"],
                name_mr=d["name_mr"],
                slug=d["slug"],
                aliases_json=json.dumps(d.get("aliases") or [], ensure_ascii=False),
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
            dist_map[d["slug"]] = obj

        with (REPO_ROOT / "data" / "geojson" / "talukas_metadata.json").open("r", encoding="utf-8") as fh:
            talukas = json.load(fh)
        for t in talukas:
            db.add(
                Taluka(
                    district_id=dist_map[t["district_slug"]].id,
                    name_en=t["name_en"],
                    slug=t["slug"],
                    latitude=t.get("latitude"),
                    longitude=t.get("longitude"),
                    source_url=t.get("source_url"),
                    has_verified_boundary=bool(t.get("has_verified_boundary", False)),
                )
            )
        db.flush()

        # Seed 3 verified test destinations across Pune & Satara
        pune = dist_map["pune"]
        satara = dist_map["satara"]
        haveli = db.scalar(select(Taluka).where(Taluka.district_id == pune.id, Taluka.slug == "haveli"))
        maval = db.scalar(select(Taluka).where(Taluka.district_id == pune.id, Taluka.slug == "maval"))
        mahabaleshwar_t = db.scalar(
            select(Taluka).where(Taluka.district_id == satara.id, Taluka.slug == "mahabaleshwar")
        )
        forts_cat = db.scalar(select(Category).where(Category.slug == "forts"))
        hill_cat = db.scalar(select(Category).where(Category.slug == "hill-stations"))

        db.add_all(
            [
                Destination(
                    district_id=pune.id,
                    taluka_id=haveli.id,
                    category_id=forts_cat.id,
                    name_en="Sinhagad Fort",
                    name_mr="सिंहगड किल्ला",
                    slug="sinhagad-fort",
                    alternate_names="Kondhana",
                    description_en="Historic hill fortress perched on the Bhuleshwar range southwest of Pune.",
                    description_mr="पुण्याजवळील ऐतिहासिक डोंगरी किल्ला.",
                    latitude=18.3663,
                    longitude=73.7559,
                    is_featured=True,
                    is_hidden_gem=False,
                    source_name="Wikipedia",
                    source_url="https://en.wikipedia.org/wiki/Sinhagad",
                ),
                Destination(
                    district_id=pune.id,
                    taluka_id=maval.id,
                    category_id=hill_cat.id,
                    name_en="Lonavala",
                    name_mr="लोणावळा",
                    slug="lonavala",
                    description_en="Popular Sahyadri hill station known for lush monsoon valleys and caves.",
                    latitude=18.7557,
                    longitude=73.4091,
                    is_featured=True,
                    is_hidden_gem=False,
                ),
                Destination(
                    district_id=satara.id,
                    taluka_id=mahabaleshwar_t.id,
                    category_id=forts_cat.id,
                    name_en="Pratapgad Fort",
                    name_mr="प्रतापगड किल्ला",
                    slug="pratapgad-fort",
                    description_en="Mountain fort built in 1656 near Mahabaleshwar in Satara district.",
                    latitude=17.9372,
                    longitude=73.5806,
                    is_featured=False,
                    is_hidden_gem=True,
                ),
            ]
        )

        # Seed regular user & admin user
        db.add(
            User(
                name="Traveler One",
                email="traveler@example.com",
                password_hash=hash_password("TravelPass123!"),
                role="user",
            )
        )
        db.add(
            User(
                name="Admin User",
                email="admin@example.com",
                password_hash=hash_password("AdminPass123!"),
                role="admin",
            )
        )
        db.commit()
        yield db
    finally:
        db.close()
        engine.dispose()
        get_settings.cache_clear()


@pytest.fixture()
def client(test_db_session: Session) -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient wired to the isolated test DB."""
    auth_rate_limiter.reset()

    def override_get_db():
        try:
            yield test_db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()
