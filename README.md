# भटकंती

भटकंती is a map-first guide to Maharashtra. Choose a district on the state map, open a taluka, and explore the recorded attractions. Public browsing, search, details, and guest favourites are available without an account.

## Set up on Windows

Use PowerShell from the project root with Python 3.12 and Node.js 22 or newer installed.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe scripts/validate_geojson.py
.\.venv\Scripts\python.exe scripts/seed_database.py
Set-Location frontend
npm.cmd ci
```

The seed command applies the Alembic migrations, populates geography and categories, and imports the verified destination JSON into `backend/mahaexplore.db`. Re-running it upserts records from the bundled dataset and regenerates the coverage report. To import just the destination dataset after migration, run `.\.venv\Scripts\python.exe scripts/import_destinations.py` from the root. Add `--file path/to/data.json` for another compatible file or `--no-update` to skip existing destination slugs.

Open two terminals at the project root. Start the backend in the first terminal.

```powershell
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend in the second terminal.

```powershell
Set-Location frontend
npm.cmd run dev
```

Open [भटकंती](http://127.0.0.1:5173). If Windows file permissions prevent the development optimizer from reading dependency paths, the production preview uses the same API proxy. Run `npm.cmd run build` and then `npm.cmd run preview -- --port 5173` from `frontend`.

## Set up on macOS or Linux

Run these commands from the project root.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python scripts/validate_geojson.py
.venv/bin/python scripts/seed_database.py
npm --prefix frontend ci
```

Start the API with `cd backend` followed by `../.venv/bin/python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`. In a second terminal from the project root, run `npm --prefix frontend run dev`.

## Configuration and administration

Backend defaults work locally. Copy `.env.example` to `.env` in the project root to override the backend defaults. For production set `APP_ENV=production` and a strong random `SECRET_KEY`. Use HTTPS, serve `frontend/dist` with an SPA fallback, and route `/api` to FastAPI on the same origin so the browser can use the HttpOnly session and CSRF cookies. Set `VITE_API_BASE_URL` in `frontend/.env` at build time if you use a different API path. The optional `VITE_TILE_URL` and `VITE_TILE_ATTRIBUTION` configure the destination basemap.

To bootstrap an admin, set the `ADMIN_BOOTSTRAP_EMAIL` and `ADMIN_BOOTSTRAP_PASSWORD` environment variables in the shell running `scripts/seed_database.py`. The script creates an administrator for a new email and hashes its password. On Windows the variables are set with `$env:ADMIN_BOOTSTRAP_EMAIL` and `$env:ADMIN_BOOTSTRAP_PASSWORD`. Remove the variables after seeding. Sign in and open **Admin** for coverage, content editing, attribution fields, CSV/JSON import, and review moderation.

The import accepts UTF-8 CSV or JSON up to 5 MB. JSON can contain an array or a `destinations` array property. Use the bundled dataset for field names and examples. Each row needs a unique slug, English name and description, coordinates, `district_slug`, and `category_slug`. Use `taluka_slug` for a known taluka. FastAPI exposes the complete schemas and protected editing endpoints in [Swagger UI](http://127.0.0.1:8000/api/docs), [ReDoc](http://127.0.0.1:8000/api/redoc), and [OpenAPI JSON](http://127.0.0.1:8000/api/openapi.json). The [health check](http://127.0.0.1:8000/api/health) and [coverage endpoint](http://127.0.0.1:8000/api/coverage) are public.

## Test the project

Run the Python checks from the project root on Windows, then switch to `frontend` for the Node checks.

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q -p no:cacheprovider --basetemp .test-py-run
.\.venv\Scripts\python.exe scripts/validate_geojson.py
Set-Location frontend
npm.cmd test
npm.cmd run build
npx.cmd playwright install chromium
npm.cmd run test:e2e
```

On macOS and Linux, use `.venv/bin/python` from the root for Python commands. Run `npm test`, `npm run build`, `npx playwright install chromium`, and `npm run test:e2e` from `frontend`. The browser suite starts its own API on port 8001 and a production preview on port 5174. It applies migrations and seeds a disposable SQLite database. Set `MAHA_TEST_BROWSER` to the executable path to use an installed Chromium-based browser, or `MAHA_TEST_PYTHON` to use Python from a different virtual environment.

If the Windows sandbox blocks Playwright's server cleanup, run its fixtures in separate terminals from `frontend`. Start `..\.venv\Scripts\python.exe tests/e2e/server.py` in the first terminal. In the second, set `$env:MAHA_API_TARGET = 'http://127.0.0.1:8001'`, build with `npm.cmd run build`, and run `npm.cmd run preview -- --port 5174`. In a third, set `$env:MAHA_E2E_EXTERNAL_SERVERS = '1'` and run `npm.cmd run test:e2e`.

## Data coverage and sources

| Measure | Bundled coverage |
| --- | ---: |
| District boundaries | 36 of 36 |
| Districts with taluka polygons | 36 of 36 |
| Taluka polygons | 357 |
| Verified destinations | 231 across 36 districts |
| Featured destinations | 93 |
| Hidden gems | 69 |
| Destinations with licensed photo URLs | 23 |
| Districts with bundled cover photos | 36 of 36 |
| Temple entries with matched bundled photos | 41 of 56 |

The frontend photo collection contains 69 local images, with source pages and photographer or publisher credits in [the photo manifest](frontend/src/data/photoReferences.json). District cards, destination cards, carousels, thumbnails, and detail drawers share these references. The remaining 15 temple entries use an explicitly labelled district view when an exact image is missing or cannot load; a district view is not presented as a photograph of that temple. Empty visitor-information fields are omitted from the detail drawer.

Photo credits are linked from the footer and detail views. Existing Wikimedia images retain their recorded licenses; official tourism references retain the source website's terms and are not assigned a new open license. To validate the bundled assets without network access, run `.\.venv\Scripts\python.exe scripts/download_photos.py --check`. Running the script without `--check` downloads missing images that have a recorded download URL in the manifest.

- **Boundaries.** The local WGS84 files use the datta07 Indian Shapefiles MIT-licensed Census 2011 and Palghar-era geometry. District names follow the normalized names and aliases recorded in the local manifest. The manifest contains the license, source URLs, retrieval dates, upstream checksums, and processing notes. [Boundary manifest](data/sources/manifest.json), [upstream MIT license](https://github.com/datta07/INDIAN-SHAPEFILES/blob/master/LICENSE).
- **Destinations.** The published JSON includes source links, verification dates, coordinate checks, and image licenses where available. The verification audit records 286 candidates, 231 accepted places, and 55 exclusions. The seed report records district and taluka coverage, import errors, and spatial warnings. [Verification audit](data/sources/destination_verification_audit.json), [coverage report](data/sources/coverage_report.json), [destination dataset](data/destinations/maharashtra_destinations.json).
- **Detail basemaps.** Leaflet loads OpenStreetMap tiles when a detail view opens, with visible attribution. The state and district maps use local GeoJSON. [OpenStreetMap attribution](https://www.openstreetmap.org/copyright), [tile usage policy](https://operations.osmfoundation.org/policies/tiles/).

## Known limitations

- Six districts have at least ten verified destinations. The other 30 have between one and nine. The Mumbai datasets represent each urban district as one consolidated unit. The boundary vintage may differ from current administrative subdivisions.
- Taluka labels and destination content fall back to English where Marathi source fields are missing. Administrative editing fields are in English.
- Places without a matched or reachable photo use a labelled local district view. If both images fail, the card retains its destination name and category icon. Some visit information has not been recorded; these empty fields are hidden. Bundled photos and fonts work locally; detail basemaps, external photo URLs, and live directions depend on network access.
- Trip itineraries link to live directions for verified stops. The app has no configured routing provider for route lengths or durations.

The full specification is in [the project requirements](<requirement (1).md>). The React source is under `frontend/src`, the FastAPI application and Alembic migrations are under `backend`, and the datasets and repeatable validation and import scripts are under `data` and `scripts`.
