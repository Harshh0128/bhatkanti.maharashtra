# MahaExplore — Project Requirements

**Project:** MahaExplore — Smart Maharashtra Tourism Discovery Platform  
**Tagline:** Discover Maharashtra, One City at a Time.  
**Version:** 1.0  
**Audience:** Google Antigravity development agent and project developers

## 1. Development objective

Build a complete, responsive, animated, map-first tourism web application for Maharashtra, India. Users must be able to discover popular attractions, historical places, forts, temples, waterfalls, beaches, hill stations, wildlife destinations and hidden gems by selecting geographical regions.

The main user journey is:

**Maharashtra → District → Taluka → Tourist destinations → Destination details**

The interactive map is the primary feature, not a decorative image. The application must be functional with a real backend, local SQLite database and verified geographical data. Do not stop at a static UI mockup.

## 2. Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, TypeScript |
| Styling | Tailwind CSS |
| Animation | Motion for React / Framer Motion |
| Administrative maps | D3.js, SVG, GeoJSON |
| Destination maps | Leaflet.js |
| Icons | Lucide React |
| Backend | Python, FastAPI, Pydantic |
| ORM and migrations | SQLAlchemy, Alembic |
| Database | SQLite |
| Testing | Vitest, Playwright, pytest |
| Localization | English and Marathi, Unicode-compatible fonts |

Use compatible stable dependencies. Pin versions in dependency files. Core browsing must not require paid APIs or authentication.

## 3. Design system

Create an original nature-inspired premium interface reflecting Maharashtra's landscapes, Sahyadri mountains, heritage and culture.

| Design token | Value |
| --- | --- |
| Primary forest green | `#214E3D` |
| Secondary sage green | `#A9C5A0` |
| Accent saffron | `#E68549` |
| Ivory background | `#F5F3EB` |
| Dark green | `#20362E` |
| White | `#FFFFFF` |
| Typography | Inter or Poppins; Noto Sans Devanagari for Marathi |

Use subtle topographic patterns, refined shadows, rounded cards, restrained glass effects, crisp typography, generous spacing and high-quality licensed photos. Provide light and dark themes with accessible contrast. Avoid generic Bootstrap designs, excessive gradients, distracting effects and large hero sections that hide the map below the fold.

## 4. Main layout

The initial screen must show the complete Maharashtra map immediately.

Desktop layout:

```text
+-------------------------------------------------------------------+
| MahaExplore    Explore | Destinations | Hidden Gems | My Trips    |
|                                     Search | EN/MR | Theme | User |
+-------------------------------------------------------------------+
| Discover Your Maharashtra                                         |
| Every district has a story. Find your next adventure.              |
+-----------------------------------------+-------------------------+
| Maharashtra / Selected district         | Explore Maharashtra     |
|                                         | Search destinations     |
|                                         | Category filters        |
|        INTERACTIVE MAP                  |                         |
|        Districts / Talukas              | Destination card        |
|                                         | Destination card        |
|                                         | Destination card        |
| Zoom + / - | Reset | Fullscreen          | Independently scrollable|
+-----------------------------------------+-------------------------+
```

- Left panel: approximately 65% of available width, map and controls.
- Right panel: approximately 35%, independently scrollable dashboard.
- Keep both panels visible on desktop and preserve map context while scrolling the dashboard.
- Mobile: map first, then a responsive dashboard or accessible bottom sheet; no horizontal overflow.
- Provide sticky navigation, breadcrumbs, a clear back button and accessible keyboard focus.

## 5. Interactive Maharashtra map (P0 — mandatory)

### 5.1 State view

Render real administrative boundaries as individually interactive SVG paths using D3 and verified GeoJSON. Do not use a static image, fake polygons or a schematic as the production map.

Support all 36 districts:

Ahilyanagar, Akola, Amravati, Chhatrapati Sambhajinagar, Beed, Bhandara, Buldhana, Chandrapur, Dhule, Gadchiroli, Gondia, Hingoli, Jalgaon, Jalna, Kolhapur, Latur, Mumbai City, Mumbai Suburban, Nagpur, Nanded, Nandurbar, Nashik, Dharashiv, Palghar, Parbhani, Pune, Raigad, Ratnagiri, Sangli, Satara, Sindhudurg, Solapur, Thane, Wardha, Washim and Yavatmal.

- Display district names and hover/focus tooltips.
- Highlight hovered and selected districts with distinguishable styles.
- Support clicking, touch and keyboard selection.
- Provide zoom in/out, pan, reset and fullscreen controls.
- Maintain correct geographical proportions and geometry.
- Provide a searchable district selector as an accessible alternative, especially for small districts.
- Show destination counts derived from the database when available.
- Normalize historical names, including Ahmednagar, Aurangabad and Osmanabad, to stable district identifiers.

### 5.2 District view

On district selection:

1. Highlight the selected district and dim the others.
2. Animate a smooth zoom into its geographical extent.
3. Load its verified taluka boundaries and fit them to the map viewport.
4. Display the district name and taluka labels.
5. Update the breadcrumb to `Maharashtra / District`.
6. Update the dashboard immediately with destinations from that district only.
7. Allow the user to return to the complete Maharashtra map.

For example, selecting Pune must reveal its talukas, such as Maval, Mulshi, Junnar, Haveli, Bhor, Baramati and others, based on the verified administrative dataset. The same flow must work for every district, not only Pune.

Where a verified taluka boundary is unavailable, show a clear data limitation and offer a verified text-based taluka selector. Never generate fake boundaries or claim complete coverage without checking it.

### 5.3 Taluka view

- Select and highlight a taluka and fit the map to its region.
- Update breadcrumbs to `Maharashtra / District / Taluka`.
- Filter the right dashboard by both district and taluka identifiers.
- Show verified tourist destination coordinates as clickable markers.
- Clicking a marker selects and scrolls to its matching card; clicking a card highlights its marker.
- Provide a back action to the district view without losing navigation context.
- Avoid stale API responses overwriting a newer selection.

### 5.4 Map data requirements

- Store district and district-wise taluka GeoJSON files locally.
- Prefer authoritative or appropriately licensed sources; record source URL, license, administrative vintage and retrieval date.
- Validate geometry, coordinate reference system (WGS84 / longitude-latitude for GeoJSON), district count, stable identifiers and district/taluka relationships.
- Simplify geometry only as needed while preserving topology and small regions.
- Cache map data and lazy-load taluka files on selection.
- Handle network failure, missing files and invalid geometry with clear error states and retry options.
- Verify district/taluka membership and flag coordinate mismatches for review.

## 6. Tourist dashboard (P0)

The right dashboard must react to geographical selections without a full page reload.

| Map selection | Dashboard content |
| --- | --- |
| Maharashtra | Featured destinations across Maharashtra |
| District | Destinations belonging to that district |
| Taluka | Destinations belonging to that taluka |

Display a region title, short description, available destination count, search input, category filters and destination cards. Include loading, empty, error and retry states. Reset incompatible filters on region changes and keep search/filter state synchronized with the UI.

Categories: All, Forts, Temples, Waterfalls, Beaches, Hill Stations, Historical Places, Wildlife, Museums, Nature, Adventure and Hidden Gems.

Sorting: Featured, name, popularity only if reliable popularity data exists, and rating only if genuine reviews exist.

## 7. Destination cards and details (P0)

Each destination card should contain a licensed image or honest placeholder, name, district, taluka, category, short description, favourite action, View Details and Get Directions actions. Show genuine ratings only when available.

The detail page/panel should provide:

- Destination image gallery, description and historical/cultural significance.
- District, taluka, category and verified coordinates.
- Opening hours, entry fee, best season, travel and accessibility information when verified.
- Nearby attractions when supported by data.
- Leaflet map and external Google Maps directions link.
- Favourite and Add to Trip actions.
- Information source links, image attribution and last verified date.

Unknown facts must be marked as unavailable. Do not invent photos, ratings, fees, visitor statistics, schedules or route distances.

## 8. Search and navigation (P0)

Implement a debounced global search with autocomplete for districts, talukas, destinations, categories, English names, Marathi names and alternate spellings. Selecting a destination must navigate to the appropriate district/taluka and highlight the destination marker or show its details. Provide keyboard navigation, loading indicators and no-results messaging.

Use URL-based routes or query parameters so geographical selections can be shared, bookmarked and restored after refresh. Browser back/forward navigation must work.

## 9. Animations and accessibility

- Initial map entrance and subtle animated compass logo.
- District hover and selected boundary transitions.
- Smooth district-to-taluka zoom and reverse transition.
- Dashboard slide/fade transitions and staggered card entry.
- Subtle marker pulse, card hover elevation and favourite animation.
- Skeleton loading and smooth theme changes.
- Respect `prefers-reduced-motion`; avoid flashing, long blocking animations and excessive movement.
- Provide semantic elements, accessible names, visible focus, adequate touch target sizes, alternative text and sufficient contrast.
- Do not convey selected state by colour alone. Ensure map functionality is also accessible through text controls.

## 10. Additional functionality (P1 — after core maps)

### 10.1 Authentication and favourites

Allow registration, login, logout and profile management. Public browsing must remain accessible without login. Guests may save favourites locally; authenticated users may store their own favourites in SQLite. Provide a favourites page and removal actions. Store password hashes, not plain-text passwords.

### 10.2 Trip planner

Users can create a named trip, choose dates, add/remove/reorder destinations and save their own trips. Provide external map links. Display routing distances and times only when returned by a configured routing provider. Do not fabricate estimates.

### 10.3 Bilingual interface

Support English and Marathi through translation dictionaries and bilingual database fields. Translate navigation, controls, categories, map labels and content where translations are available. Provide an English fallback for missing translations. Persist language and theme preferences.

### 10.4 User reviews

Authenticated users can submit and manage their own destination ratings and reviews. Validate rating values, display genuine aggregate ratings and allow appropriate moderation. Do not seed fabricated user reviews.

### 10.5 Administration

Create a secure admin dashboard for district, taluka, category and destination management; image attribution; featured and hidden-gem flags; CSV/JSON import; dataset coverage reporting; and review moderation. Require server-side role authorization and confirmation for destructive actions.

## 11. Database schema

Use SQLite with SQLAlchemy, migrations, foreign keys enabled, unique constraints, indexes and validation. Suggested fields:

| Table | Fields |
| --- | --- |
| districts | id, name_en, name_mr, slug, description, latitude, longitude, image_url, source_url |
| talukas | id, district_id, name_en, name_mr, slug, latitude, longitude, source_url |
| categories | id, name_en, name_mr, slug, icon |
| destinations | id, district_id, taluka_id, category_id, name_en, name_mr, slug, description_en, description_mr, latitude, longitude, image_url, image_attribution, entry_fee, opening_time, closing_time, best_time_to_visit, historical_information, accessibility_information, is_featured, is_hidden_gem, source_url, last_verified_at |
| destination_images | id, destination_id, image_url, attribution, license, source_url |
| users | id, name, email, password_hash, role, created_at |
| favourites | id, user_id, destination_id, created_at |
| reviews | id, user_id, destination_id, rating, comment, created_at |
| trips | id, user_id, trip_name, start_date, end_date, created_at |
| trip_destinations | id, trip_id, destination_id, visit_order |

Ensure destination taluka belongs to its assigned district. Allow null values for unknown facts, and an unassigned taluka when membership cannot yet be verified. Use unique constraints for user emails, slugs in appropriate scopes and favourite pairs; validate coordinates and rating range. Add indexes for region/category filters, search and relationships. Use parameterized ORM queries.

## 12. Backend API contract

Expose REST JSON APIs under `/api`. Use Pydantic validation, consistent response schemas, meaningful status codes, pagination and documented query filters.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | /api/health | Health check |
| GET | /api/districts | List districts |
| GET | /api/districts/{id} | District details |
| GET | /api/districts/{id}/talukas | List district talukas |
| GET | /api/districts/{id}/destinations | Filter district destinations |
| GET | /api/talukas/{id}/destinations | Filter taluka destinations |
| GET | /api/destinations | Paginated destinations |
| GET | /api/destinations/{id} | Destination details |
| GET | /api/categories | List categories |
| GET | /api/search?q= | Global search |
| GET | /api/maps/maharashtra | State district GeoJSON |
| GET | /api/maps/district/{id} | District taluka GeoJSON |
| POST | /api/auth/register | Create account |
| POST | /api/auth/login | Sign in |
| POST | /api/auth/logout | Sign out |
| GET | /api/auth/me | Current profile |
| GET, POST | /api/favourites | List/add favourites |
| DELETE | /api/favourites/{destination_id} | Remove favourite |
| GET, POST | /api/trips | List/create trips |
| GET, PUT, DELETE | /api/trips/{id} | Read/update/delete trip |
| GET, POST | /api/destinations/{id}/reviews | List/add reviews |
| PUT, DELETE | /api/reviews/{id} | Update/delete own review |

Provide protected admin CRUD and import endpoints under `/api/admin`. Document with FastAPI OpenAPI. Support category, district, taluka, query, sorting and pagination on relevant destination endpoints. Return 404 for missing resources and appropriate 401/403 for authorization failures.

## 13. Dataset requirements

Cover all 36 districts with verified destinations, targeting at least 10 per district where sufficient reliable information is available. Do not invent entries to meet a target. Track coverage per district and taluka.

Initial seed candidates to verify:

| District | Candidate attractions |
| --- | --- |
| Pune | Sinhagad Fort, Shaniwar Wada, Lonavala, Shivneri Fort, Aga Khan Palace, Mulshi Dam |
| Raigad | Raigad Fort, Alibaug Beach, Murud-Janjira Fort |
| Satara | Mahabaleshwar, Panchgani, Kaas Plateau, Thoseghar Waterfall, Pratapgad Fort |
| Chhatrapati Sambhajinagar | Ajanta Caves, Ellora Caves, Bibi Ka Maqbara, Daulatabad Fort |
| Nashik | Trimbakeshwar Temple, Panchavati, Saptashrungi, Pandavleni Caves |
| Kolhapur | Mahalaxmi Temple, Panhala Fort, Rankala Lake |
| Sindhudurg | Tarkarli Beach, Sindhudurg Fort, Devbag Beach |

Potential sources (verify availability, terms, licenses and accuracy before importing):

- Maharashtra Tourism: https://maharashtratourism.gov.in/
- Maharashtra government district portals: https://maharashtra.s3waas.gov.in/
- Maharashtra Common Village Master: https://mahavillages.mahabhumi.gov.in/
- Archaeological Survey of India: https://asi.nic.in/
- OpenStreetMap: https://www.openstreetmap.org/ (comply with ODbL and tile-service usage policies)
- Candidate community boundary repository: https://github.com/rahulwebgis/maharashtra-ndvi-explorer (inspect data and license before use).

Maintain an auditable data source manifest. Implement repeatable import and validation scripts, reject or flag duplicates, and generate coverage reports. Use licensed photos with attribution or local placeholders. Never scrape restricted services or bypass API terms.

## 14. Repository structure

```text
MahaExplore/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── maps/
│   │   ├── animations/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── context/
│   │   ├── types/
│   │   ├── locales/
│   │   └── assets/
│   ├── public/
│   ├── tests/
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── routes/
│   │   ├── services/
│   │   └── database/
│   ├── migrations/
│   ├── tests/
│   └── requirements.txt
├── data/
│   ├── geojson/
│   │   ├── maharashtra_districts.geojson
│   │   └── talukas/
│   ├── destinations/
│   └── sources/
├── scripts/
│   ├── seed_database.py
│   ├── import_destinations.py
│   └── validate_geojson.py
├── docs/
├── .env.example
├── .gitignore
├── requirement.md
└── README.md
```

Adapt this structure when necessary, but keep frontend, backend, geography, data and documentation separated. Preserve important existing files. Do not delete data or overwrite user work unnecessarily.

## 15. Security and privacy

- Secure password hashing using Argon2id or bcrypt; never store raw passwords.
- Implement secure sessions or token authentication, expiration and logout.
- Enforce role-based and resource-owner authorization on the backend.
- Use safe database queries, input validation, escaped user content and upload restrictions.
- Restrict CORS to configured origins; implement CSRF protection when applicable.
- Rate-limit sensitive authentication endpoints.
- Keep secrets in environment variables; commit only `.env.example` with placeholders.
- Do not collect precise user location without explicit permission. Allow all browsing without sharing location.
- Avoid exposing private account details or stack traces.

## 16. Performance and reliability

- Cache GeoJSON and lazy-load district detail maps.
- Use responsive optimized images and lazy loading.
- Debounce search, cancel stale requests and paginate long results.
- Use indexed database queries and efficient D3 updates.
- Implement accessible loading, error and empty states.
- Handle unavailable external maps or photos without breaking the core application.
- Ensure production build works without developer-only services or paid credentials.

## 17. Acceptance criteria and tests

Core completion criteria (P0):

- [ ] Initial view displays a geographically accurate map with all 36 districts.
- [ ] Every district is selectable with mouse, touch and keyboard.
- [ ] Selection displays the correct district and verified taluka map or a clearly labeled missing-data fallback.
- [ ] District selection animates and updates the right dashboard without full reload.
- [ ] Taluka selection filters destinations correctly.
- [ ] Map markers and destination cards stay synchronized.
- [ ] Back/reset and browser navigation restore appropriate map states.
- [ ] Search and category filters return correct results.
- [ ] Destination details and external directions links work.
- [ ] Core data is served from SQLite and FastAPI.
- [ ] Mobile layout, keyboard access and reduced motion are supported.
- [ ] Missing data, invalid requests, empty results and API failures are handled.
- [ ] Map geometry and destination dataset pass validation, with limitations reported.
- [ ] Frontend build, automated tests and browser interaction tests pass or failures are documented.

Additional criteria (P1):

- [ ] Authentication and owner-only resources are protected.
- [ ] Favourites and trip planning work and persist correctly.
- [ ] English/Marathi localization and dark/light themes function.
- [ ] Admin CRUD, imports and review moderation work with appropriate access checks.

Test all 36 district selections systematically, district/taluka boundary matching, rapid selection changes, small district accessibility, data validation, mobile and desktop screen sizes, database constraints and API authorization. Add regression tests for fixed issues.

## 18. Implementation phases for Antigravity

1. Inspect the existing workspace and create a concise implementation plan. If the prior MahaExplore HTML prototype is present, use it as visual inspiration.
2. Set up the React/FastAPI project, design system and responsive split-screen layout.
3. Acquire, license-check and validate geographical datasets. Render the state map and all district selections.
4. Implement real district-to-taluka drill-down, transitions, breadcrumbs and accessible fallback navigation.
5. Build the destination dashboard, SQLite models, migrations, seed/import scripts and APIs.
6. Connect data, region filters, map markers, details and global search.
7. Add authentication, favourites, trip planner, localization and admin features after the core flow works.
8. Refine animations, performance, accessibility and mobile design.
9. Run automated tests and actual browser interaction tests where available; fix issues.
10. Complete documentation and report actual results.

## 19. Required deliverables

- Complete working source code with frontend and backend.
- Verified local GeoJSON datasets and source/license manifest.
- SQLite schema, migrations, import/seed scripts and destination dataset.
- Responsive animated interactive map and destination dashboard.
- Tests and a dataset coverage report.
- `.env.example`, `.gitignore`, dependency manifests and comprehensive `README.md`.

README must contain exact Windows and other supported local setup commands, database initialization, dataset import, backend/frontend startup, API documentation, test commands, sources, licenses and known limitations. Expected local development commands may include `npm install`, `npm run dev`, `pip install -r requirements.txt`, and `python -m uvicorn app.main:app --reload`; verify the actual commands against the implemented repository and document correct working directories.

## 20. Final instructions to the development agent

Read this entire requirements file before implementing. Prioritize the real map-based district-to-taluka navigation and synchronized right-side dashboard. Do not replace the core interaction with dropdown-only navigation, static images or fake geometry. Create actual working files, wire the UI to the backend, install necessary dependencies where permitted, and test the result. Do not claim that untested or missing features are complete. Clearly distinguish verified data, sample data and unavailable data.

At the end, provide a summary of completed functionality, files created, actual district and taluka map coverage, destination counts, tests executed, unresolved issues and exact local run commands. Begin implementation in the current workspace.
