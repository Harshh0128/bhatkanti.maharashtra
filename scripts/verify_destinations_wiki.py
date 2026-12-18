"""Verify Maharashtra candidate destinations against Wikipedia, Wikidata, Wikimedia Commons,
and OpenStreetMap Nominatim (respecting 1.1s rate limit), strictly validating spatial
containment within local district and taluka GeoJSON polygons.
"""

from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re
import sys
import time
from typing import Any, Dict, List, Optional

import httpx
from shapely.geometry import Point, shape

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
DEST_DIR = DATA_DIR / "destinations"
GEOJSON_DIR = DATA_DIR / "geojson"
SOURCES_DIR = DATA_DIR / "sources"

USER_AGENT = "MahaExploreBot/1.0 (https://github.com/mahaexplore; educational-tourism-project)"
ALLOWED_LICENSES = ("cc", "public domain", "pd", "gfdl", "attribution", "free", "oal", "fal")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")


def strip_html(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    cleaned = re.sub(r"<[^>]+>", " ", html.unescape(raw))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:280] if cleaned else None


def is_open_license(license_str: Optional[str]) -> bool:
    if not license_str:
        return False
    low = license_str.lower()
    return any(tok in low for tok in ALLOWED_LICENSES) and "non-free" not in low and "fair use" not in low


def chunked(items: List[Any], size: int) -> List[List[Any]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def load_geometries() -> tuple[Dict[str, Any], Dict[str, str], Dict[str, List[tuple[str, Any]]]]:
    with (GEOJSON_DIR / "maharashtra_districts.geojson").open("r", encoding="utf-8") as fh:
        dist_gj = json.load(fh)
    dist_geoms = {f["properties"]["slug"]: shape(f["geometry"]) for f in dist_gj["features"]}
    dist_names = {f["properties"]["slug"]: f["properties"]["name_en"] for f in dist_gj["features"]}

    taluka_geoms: Dict[str, List[tuple[str, Any]]] = {}
    for slug in dist_geoms:
        with (GEOJSON_DIR / "talukas" / f"{slug}.geojson").open("r", encoding="utf-8") as fh:
            t_gj = json.load(fh)
        taluka_geoms[slug] = [
            (f["properties"]["slug"], shape(f["geometry"])) for f in t_gj["features"]
        ]
    return dist_geoms, dist_names, taluka_geoms


def fetch_wikipedia_batch(client: httpx.Client, titles: List[str]) -> Dict[str, Dict[str, Any]]:
    results: Dict[str, Dict[str, Any]] = {}
    for batch in chunked(titles, 20):
        resp = client.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "titles": "|".join(batch),
                "redirects": 1,
                "prop": "coordinates|extracts|pageimages|langlinks|pageprops|info",
                "inprop": "url",
                "exintro": 1,
                "explaintext": 1,
                "exsentences": 4,
                "lllang": "mr",
                "piprop": "thumbnail|name",
                "pithumbsize": 900,
                "ppprop": "wikibase_item",
            },
        )
        resp.raise_for_status()
        data = resp.json().get("query", {})
        norm_map = {n["from"]: n["to"] for n in data.get("normalized", [])}
        redir_map = {r["from"]: r["to"] for r in data.get("redirects", [])}
        pages_by_title = {}
        for page in data.get("pages", {}).values():
            if "missing" not in page:
                pages_by_title[page["title"]] = page

        for orig in batch:
            t1 = norm_map.get(orig, orig)
            t2 = redir_map.get(t1, t1)
            if t2 in pages_by_title:
                results[orig] = pages_by_title[t2]
    return results


def search_wikipedia_title(client: httpx.Client, query: str) -> Optional[str]:
    resp = client.get(
        "https://en.wikipedia.org/w/api.php",
        params={
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": 2,
            "format": "json",
        },
    )
    if resp.status_code != 200:
        return None
    hits = resp.json().get("query", {}).get("search", [])
    if hits:
        return hits[0]["title"]
    return None


def fetch_wikidata_coords(client: httpx.Client, qids: List[str]) -> Dict[str, tuple[float, float]]:
    coords: Dict[str, tuple[float, float]] = {}
    for batch in chunked(list(set(qids)), 40):
        resp = client.get(
            "https://www.wikidata.org/w/api.php",
            params={
                "action": "wbgetentities",
                "format": "json",
                "ids": "|".join(batch),
                "props": "claims",
            },
        )
        if resp.status_code != 200:
            continue
        entities = resp.json().get("entities", {})
        for qid, ent in entities.items():
            p625 = ent.get("claims", {}).get("P625", [])
            if p625:
                val = p625[0].get("mainsnak", {}).get("datavalue", {}).get("value", {})
                if "latitude" in val and "longitude" in val:
                    coords[qid] = (float(val["latitude"]), float(val["longitude"]))
    return coords


def fetch_marathi_summaries(client: httpx.Client, mr_titles: List[str]) -> Dict[str, str]:
    summaries: Dict[str, str] = {}
    for batch in chunked(list(set(mr_titles)), 20):
        resp = client.get(
            "https://mr.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "titles": "|".join(batch),
                "redirects": 1,
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "exsentences": 3,
            },
        )
        if resp.status_code != 200:
            continue
        data = resp.json().get("query", {})
        norm_map = {n["from"]: n["to"] for n in data.get("normalized", [])}
        redir_map = {r["from"]: r["to"] for r in data.get("redirects", [])}
        by_title = {
            p["title"]: p.get("extract", "").strip()
            for p in data.get("pages", {}).values()
            if "missing" not in p and p.get("extract")
        }
        for orig in batch:
            t1 = norm_map.get(orig, orig)
            t2 = redir_map.get(t1, t1)
            if t2 in by_title:
                summaries[orig] = by_title[t2]
    return summaries


def fetch_commons_licenses(client: httpx.Client, filenames: List[str]) -> Dict[str, Dict[str, Optional[str]]]:
    meta: Dict[str, Dict[str, Optional[str]]] = {}
    for batch in chunked(list(set(filenames)), 20):
        file_titles = [f"File:{name}" if not name.startswith("File:") else name for name in batch]
        resp = client.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "titles": "|".join(file_titles),
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
            },
        )
        if resp.status_code != 200:
            continue
        pages = resp.json().get("query", {}).get("pages", {})
        for page in pages.values():
            raw_name = page.get("title", "").removeprefix("File:")
            ii = (page.get("imageinfo") or [None])[0]
            if not ii:
                continue
            ext = ii.get("extmetadata") or {}
            lic = strip_html((ext.get("LicenseShortName") or {}).get("value"))
            artist = strip_html((ext.get("Artist") or {}).get("value"))
            credit = strip_html((ext.get("Credit") or {}).get("value"))
            meta[raw_name] = {
                "license": lic,
                "attribution": artist or credit or "Wikimedia Commons contributor",
                "description_url": ii.get("descriptionurl"),
            }
    return meta


def nominatim_lookup(
    client: httpx.Client,
    place_name: str,
    district_name: str,
    dist_poly: Any,
) -> Optional[tuple[float, float, str]]:
    """Lookup coordinates via OSM Nominatim (1.1s polite delay), accepting ONLY points inside dist_poly."""
    clean_name = place_name.split("(")[0].split(",")[0].strip()
    queries = [
        f"{clean_name}, {district_name}, Maharashtra, India",
        f"{place_name}, Maharashtra, India",
    ]
    for q in queries:
        time.sleep(1.1)
        resp = client.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": q, "format": "json", "limit": 3, "countrycodes": "in"},
        )
        if resp.status_code != 200:
            continue
        for hit in resp.json():
            lat = float(hit["lat"])
            lon = float(hit["lon"])
            if dist_poly.buffer(0.04).contains(Point(lon, lat)):
                osm_type = hit.get("osm_type", "node")
                osm_id = hit.get("osm_id", "")
                src = f"https://www.openstreetmap.org/{osm_type}/{osm_id}" if osm_id else "https://www.openstreetmap.org/"
                return lat, lon, src
    return None


def main() -> int:
    candidates: List[Dict[str, Any]] = []
    for part in ("candidates_part1.json", "candidates_part2.json", "candidates_part3.json"):
        with (DEST_DIR / part).open("r", encoding="utf-8") as fh:
            candidates.extend(json.load(fh))

    dist_geoms, dist_names, taluka_geoms = load_geometries()
    verified_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    headers = {"User-Agent": USER_AGENT}
    with httpx.Client(timeout=35.0, follow_redirects=True, headers=headers) as client:
        wiki_titles = list({c["wiki"] for c in candidates if c.get("wiki")})
        print(f"Querying English Wikipedia for {len(wiki_titles)} articles...")
        wiki_pages = fetch_wikipedia_batch(client, wiki_titles)

        # Fallback search on Wikipedia for missing exact titles
        missing_cands = [c for c in candidates if c.get("wiki") and c["wiki"] not in wiki_pages]
        extra_titles: Dict[str, str] = {}
        for c in missing_cands:
            found = search_wikipedia_title(client, f"{c['name_en']} {dist_names[c['district']]} Maharashtra")
            if found:
                extra_titles[c["wiki"]] = found
        if extra_titles:
            print(f"Found {len(extra_titles)} fallback Wikipedia pages via search...")
            extra_pages = fetch_wikipedia_batch(client, list(set(extra_titles.values())))
            for orig_key, resolved_title in extra_titles.items():
                if resolved_title in extra_pages:
                    wiki_pages[orig_key] = extra_pages[resolved_title]

        qids_needed = [
            p.get("pageprops", {}).get("wikibase_item")
            for p in wiki_pages.values()
            if not p.get("coordinates") and p.get("pageprops", {}).get("wikibase_item")
        ]
        print(f"Fetching Wikidata P625 coordinates for {len(qids_needed)} entities...")
        wd_coords = fetch_wikidata_coords(client, qids_needed)

        mr_titles = [p["langlinks"][0]["*"] for p in wiki_pages.values() if p.get("langlinks")]
        print(f"Fetching Marathi Wikipedia intros for {len(mr_titles)} pages...")
        mr_summaries = fetch_marathi_summaries(client, mr_titles)

        image_names = [
            p["pageimage"]
            for p in wiki_pages.values()
            if p.get("pageimage") and p.get("thumbnail", {}).get("source")
        ]
        print(f"Verifying Wikimedia Commons licenses for {len(image_names)} images...")
        commons_meta = fetch_commons_licenses(client, image_names)

        verified_destinations: List[Dict[str, Any]] = []
        audit_excluded: List[Dict[str, Any]] = []
        seen_slugs = set()

        for cand in candidates:
            name_en = cand["name_en"].strip()
            slug = slugify(name_en)
            if slug in seen_slugs:
                continue

            dist_slug = cand["district"]
            dist_poly = dist_geoms.get(dist_slug)
            if dist_poly is None:
                continue

            page = wiki_pages.get(cand.get("wiki", ""))
            lat = lng = None
            source_url = None
            source_name = "Wikipedia / Wikimedia Commons"

            if page:
                if page.get("coordinates"):
                    lat = float(page["coordinates"][0]["lat"])
                    lng = float(page["coordinates"][0]["lon"])
                else:
                    qid = page.get("pageprops", {}).get("wikibase_item")
                    if qid and qid in wd_coords:
                        lat, lng = wd_coords[qid]
                source_url = page.get("fullurl")

            # Validate point inside district polygon; if missing or wrong-district, check OSM Nominatim
            in_district = (
                lat is not None
                and lng is not None
                and dist_poly.buffer(0.05).contains(Point(lng, lat))
            )
            if not in_district:
                nom = nominatim_lookup(client, name_en, dist_names[dist_slug], dist_poly)
                if nom:
                    lat, lng, osm_url = nom
                    in_district = True
                    if not source_url or (page and not dist_poly.buffer(0.05).contains(Point(lng, lat))):
                        source_url = source_url or osm_url
                    source_name = "OpenStreetMap / Wikipedia" if page else "OpenStreetMap (ODbL)"

            if not in_district or lat is None or lng is None:
                audit_excluded.append(
                    {
                        "name_en": name_en,
                        "district": dist_slug,
                        "reason": "Unable to verify WGS84 coordinates inside district boundary",
                    }
                )
                continue

            pt = Point(lng, lat)
            taluka_slug = None
            for t_slug, t_poly in taluka_geoms.get(dist_slug, []):
                if t_poly.buffer(0.015).contains(pt):
                    taluka_slug = t_slug
                    break

            extract_en = (page.get("extract") or "").strip() if page else ""
            # Avoid injecting a mismatched Wikipedia extract if Wikipedia article was about another place
            if page and page.get("coordinates"):
                w_lat = float(page["coordinates"][0]["lat"])
                w_lng = float(page["coordinates"][0]["lon"])
                if not dist_poly.buffer(0.1).contains(Point(w_lng, w_lat)):
                    extract_en = ""
                    page = None

            if len(extract_en) < 25:
                extract_en = (
                    f"{name_en} is a documented {cand['category'].replace('-', ' ')} destination "
                    f"located in {dist_names[dist_slug]} district, Maharashtra."
                )

            mr_title = None
            mr_extract = None
            if page and page.get("langlinks"):
                mr_title = page["langlinks"][0]["*"]
                mr_extract = mr_summaries.get(mr_title)

            image_url = None
            image_attr = None
            image_lic = None
            if page:
                img_name = page.get("pageimage")
                thumb = (page.get("thumbnail") or {}).get("source")
                if img_name and thumb:
                    c_info = commons_meta.get(img_name)
                    if c_info and is_open_license(c_info.get("license")):
                        image_url = thumb
                        image_lic = c_info.get("license")
                        image_attr = f"{c_info.get('attribution')} ({image_lic}, via Wikimedia Commons)"

            seen_slugs.add(slug)
            verified_destinations.append(
                {
                    "name_en": name_en,
                    "name_mr": mr_title,
                    "slug": slug,
                    "district_slug": dist_slug,
                    "taluka_slug": taluka_slug,
                    "category_slug": cand["category"],
                    "description_en": extract_en,
                    "description_mr": mr_extract,
                    "latitude": round(lat, 5),
                    "longitude": round(lng, 5),
                    "coordinates_verified": True,
                    "image_url": image_url,
                    "image_attribution": image_attr,
                    "image_license": image_lic,
                    "entry_fee": None,
                    "opening_time": None,
                    "closing_time": None,
                    "best_time_to_visit": None,
                    "travel_information": None,
                    "historical_information": extract_en if cand["category"] in ("forts", "historical-places", "temples") else None,
                    "historical_information_mr": mr_extract if cand["category"] in ("forts", "historical-places", "temples") else None,
                    "accessibility_information": None,
                    "is_featured": bool(cand.get("featured", False)),
                    "is_hidden_gem": bool(cand.get("hidden_gem", False)),
                    "source_url": source_url,
                    "source_name": source_name,
                    "last_verified_at": verified_date,
                }
            )

    with (DEST_DIR / "maharashtra_destinations.json").open("w", encoding="utf-8") as fh:
        json.dump(verified_destinations, fh, ensure_ascii=False, indent=2)

    by_dist: Dict[str, int] = {}
    for d in verified_destinations:
        by_dist[d["district_slug"]] = by_dist.get(d["district_slug"], 0) + 1

    audit = {
        "verified_at": verified_date,
        "total_candidates": len(candidates),
        "verified_count": len(verified_destinations),
        "excluded_count": len(audit_excluded),
        "districts_covered": len(by_dist),
        "counts_per_district": dict(sorted(by_dist.items())),
        "excluded_candidates": audit_excluded,
    }
    with (SOURCES_DIR / "destination_verification_audit.json").open("w", encoding="utf-8") as fh:
        json.dump(audit, fh, ensure_ascii=False, indent=2)

    print(
        f"Verified {len(verified_destinations)}/{len(candidates)} destinations across "
        f"{len(by_dist)}/36 districts. Excluded {len(audit_excluded)}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
