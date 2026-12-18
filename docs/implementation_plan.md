# MahaExplore Implementation Plan

## Phase 1: Environment & Project Scaffolding
- Preserve existing `requirement (1).md` and create `.gitignore`, `.env.example`, `backend/`, `frontend/`, `data/`, `scripts/`, `docs/`.
- Set up Python `.venv` with FastAPI, SQLAlchemy, Alembic, Pydantic, Argon2/bcrypt, PyJWT, pytest, httpx, and geometry validation tools.
- Ensure Node.js LTS is available and set up React + Vite + TypeScript + Tailwind CSS + D3 + Leaflet + Framer Motion (`motion`) + Lucide + Vitest + Playwright.

## Phase 2: Verified Geographical Datasets (`data/geojson/`, `data/sources/`)
- Evaluate open-licensed Maharashtra boundary datasets (e.g. `indiageodata` / Survey of India / LGD / DataMeet / `udit-001/india-maps-data` / `datta07/INDIAN-SHAPEFILES`).
- Normalize all 36 district names and historical aliases (`Ahmednagar` -> `Ahilyanagar`, `Aurangabad` -> `Chhatrapati Sambhajinagar`, `Osmanabad` -> `Dharashiv`) with stable slugs.
- Validate WGS84 CRS, valid GeoJSON polygon geometry, topology, district count (36), and district-to-taluka containment/mapping.
- Split verified taluka GeoJSON per district under `data/geojson/talukas/{district_slug}.geojson` for lazy loading and record full source URL, license, administrative vintage, and retrieval date in `data/sources/manifest.json`.
- If any district lacks verified taluka geometry, mark it explicitly in the manifest and provide verified text-based taluka fallback without generating fake polygons.

## Phase 3: Backend & Database (`backend/`)
- Implement SQLAlchemy models with SQLite `PRAGMA foreign_keys=ON`, unique constraints, indexes, and coordinate/rating validators:
  - `districts`, `talukas`, `categories`, `destinations`, `destination_images`, `users`, `favourites`, `reviews`, `trips`, `trip_destinations`.
- Configure Alembic migrations and repeatable import/seed scripts (`scripts/validate_geojson.py`, `scripts/import_destinations.py`, `scripts/seed_database.py`).
- Build REST API under `/api`:
  - Public geography & discovery: `/health`, `/districts`, `/districts/{id}`, `/districts/{id}/talukas`, `/districts/{id}/destinations`, `/talukas/{id}/destinations`, `/destinations`, `/destinations/{id}`, `/categories`, `/search`, `/maps/maharashtra`, `/maps/district/{id}`, `/coverage`.
  - Auth & user features: `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me` (Argon2id hashing, JWT cookie/header, rate limiting).
  - User persistence: `/favourites`, `/trips`, `/destinations/{id}/reviews`, `/reviews/{id}`.
  - Protected Admin APIs: `/admin/*` CRUD, JSON/CSV import, review moderation, coverage diagnostics.

## Phase 4: Curated & Verified Maharashtra Destinations Dataset (`data/destinations/`)
- Build an auditable, verified dataset covering all 36 districts using verified facts, real WGS84 coordinates inside matching district/taluka boundaries, Marathi & English names/descriptions, source URLs, and honest handling of unverified fields (`null` rather than invented).
- Validate district/taluka membership, duplicate detection, and generate a dataset coverage report.

## Phase 5: Frontend Application (`frontend/`)
- Design system: `#214E3D`, `#A9C5A0`, `#E68549`, `#F5F3EB`, `#20362E`, `#FFFFFF`, Inter + Noto Sans Devanagari, light/dark themes, topographic accents.
- Core P0 split-screen experience:
  - D3 SVG interactive Maharashtra map (36 districts, hover/focus tooltips, zoom/pan/reset/fullscreen, accessible district selector).
  - Smooth animated district drill-down loading district taluka GeoJSON + labels + breadcrumbs (`Maharashtra / District / Taluka`) + accessible taluka list fallback.
  - Synchronized right-side dashboard with category pills, sorting, search, loading/empty/error states, and bidirectional marker-to-card sync.
  - Destination detail view with Leaflet map, external Google Maps directions, nearby attractions, verified metadata, image attribution, and honest unavailable-field indicators.
  - Global debounced search autocomplete and URL query/route state synchronization (`Browser Back/Forward` + reload persistence).
- P1 features: Auth modals/pages, Guest + SQLite Favourites, Trip Planner (no fabricated distances), EN/MR i18n, User Reviews, Admin Dashboard.

## Phase 6: Verification & Documentation
- Backend `pytest` suite (schema constraints, API contracts, auth/RBAC, rate-limiting, search, filters, coverage).
- GeoJSON & dataset validation scripts + coverage report.
- Frontend `vitest` unit/component tests + production `vite build`.
- End-to-end Playwright browser tests (desktop + mobile, keyboard navigation, all 36 districts, drill-down, filters, auth/trips/favourites, reduced motion).
- Comprehensive `README.md` with verified local commands, sources, licenses, and coverage summary.
