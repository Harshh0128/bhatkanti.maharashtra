"""Start the real API against an isolated, seeded browser-test database."""

import os
import secrets
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root))
scratch = root / "frontend" / ".e2e-data"
scratch.mkdir(exist_ok=True)

with TemporaryDirectory(prefix="db-", dir=scratch) as directory:
    os.environ["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'browser.db').as_posix()}"
    os.environ["APP_ENV"] = "testing"
    os.environ["SECRET_KEY"] = secrets.token_urlsafe(64)
    os.environ["ADMIN_BOOTSTRAP_EMAIL"] = "admin@example.com"
    os.environ["ADMIN_BOOTSTRAP_PASSWORD"] = "browser-test-admin-123"
    from scripts.seed_database import run_migrations, seed_geography_and_categories
    from scripts import import_destinations
    from app.database.session import engine

    import_destinations.COVERAGE_REPORT_FILE = Path(directory) / "coverage.json"
    run_migrations()
    seed_geography_and_categories()
    if import_destinations.import_destinations():
        raise RuntimeError("Could not seed the browser-test database")
    try:
        uvicorn.run("app.main:app", host="127.0.0.1", port=8001)
    finally:
        engine.dispose()
