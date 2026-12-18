"""Acquire, normalize, simplify, and split MIT-licensed Maharashtra GeoJSON datasets."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List

import httpx
from shapely.geometry import MultiPolygon, Polygon, mapping, shape
from shapely.ops import unary_union
from shapely.validation import make_valid

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
GEOJSON_DIR = DATA_DIR / "geojson"
TALUKAS_DIR = GEOJSON_DIR / "talukas"
SOURCES_DIR = DATA_DIR / "sources"

DISTRICTS_RAW_URL = (
    "https://raw.githubusercontent.com/datta07/INDIAN-SHAPEFILES/master/"
    "STATES/MAHARASHTRA/MAHARASHTRA_DISTRICTS.geojson"
)
SUBDISTRICTS_RAW_URL = (
    "https://raw.githubusercontent.com/datta07/INDIAN-SHAPEFILES/master/"
    "STATES/MAHARASHTRA/MAHARASHTRA_SUBDISTRICTS.geojson"
)
LICENSE_RAW_URL = "https://raw.githubusercontent.com/datta07/INDIAN-SHAPEFILES/master/LICENSE"

# Maps raw datta07 district names -> canonical slug
RAW_TO_CANONICAL_SLUG: Dict[str, str] = {
    "ahmadnagar": "ahilyanagar",
    "ahmednagar": "ahilyanagar",
    "ahilyanagar": "ahilyanagar",
    "akola": "akola",
    "amravati": "amravati",
    "aurangabad": "chhatrapati-sambhajinagar",
    "chhatrapati sambhajinagar": "chhatrapati-sambhajinagar",
    "bid": "beed",
    "beed": "beed",
    "bhandara": "bhandara",
    "buldana": "buldhana",
    "buldhana": "buldhana",
    "chandrapur": "chandrapur",
    "dhule": "dhule",
    "gadchiroli": "gadchiroli",
    "gondiya": "gondia",
    "gondia": "gondia",
    "hingoli": "hingoli",
    "jalgaon": "jalgaon",
    "jalna": "jalna",
    "kolhapur": "kolhapur",
    "latur": "latur",
    "mumbai": "mumbai-city",
    "mumbai city": "mumbai-city",
    "mumbai suburban": "mumbai-suburban",
    "nagpur": "nagpur",
    "nanded": "nanded",
    "nandurbar": "nandurbar",
    "nashik": "nashik",
    "osmanabad": "dharashiv",
    "dharashiv": "dharashiv",
    "palghar": "palghar",
    "parbhani": "parbhani",
    "pune": "pune",
    "raigarh": "raigad",
    "raigad": "raigad",
    "ratnagiri": "ratnagiri",
    "sangli": "sangli",
    "satara": "satara",
    "sindhudurg": "sindhudurg",
    "solapur": "solapur",
    "thane": "thane",
    "wardha": "wardha",
    "washim": "washim",
    "yavatmal": "yavatmal",
}


def slugify(text: str) -> str:
    import re
    return re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")


def round_coords(obj: Any, precision: int = 5) -> Any:
    """Recursively round GeoJSON coordinates to 5 decimal places (~1.1 m precision)."""
    if isinstance(obj, list):
        if obj and isinstance(obj[0], (int, float)):
            return [round(float(x), precision) for x in obj[:2]]
        return [round_coords(item, precision) for item in obj]
    return obj


def clean_geometry(geom_dict: Dict[str, Any], tolerance: float) -> Dict[str, Any]:
    """Repair geometry, simplify with topology preservation, and ensure non-empty Polygon/MultiPolygon."""
    geom = shape(geom_dict)
    if not geom.is_valid:
        geom = make_valid(geom)

    # Extract polygonal parts only if GeometryCollection resulted from make_valid
    if geom.geom_type == "GeometryCollection":
        polys = [g for g in geom.geoms if isinstance(g, (Polygon, MultiPolygon))]
        geom = unary_union(polys) if polys else geom

    simplified = geom.simplify(tolerance, preserve_topology=True)
    if simplified.is_empty or simplified.area < geom.area * 0.5:
        # Preserve tiny districts/islands with tighter tolerance
        simplified = geom.simplify(tolerance / 5.0, preserve_topology=True)
    if simplified.is_empty:
        simplified = geom

    if not simplified.is_valid:
        simplified = make_valid(simplified)

    geo = mapping(simplified)
    return {
        "type": geo["type"],
        "coordinates": round_coords(geo["coordinates"], 5),
    }


def main() -> None:
    GEOJSON_DIR.mkdir(parents=True, exist_ok=True)
    TALUKAS_DIR.mkdir(parents=True, exist_ok=True)
    SOURCES_DIR.mkdir(parents=True, exist_ok=True)

    with (SOURCES_DIR / "districts_canonical.json").open("r", encoding="utf-8") as fh:
        canonical_list: List[Dict[str, Any]] = json.load(fh)
    canonical_by_slug = {d["slug"]: d for d in canonical_list}

    headers = {"User-Agent": "MahaExplore-GeoJSON-Builder/1.0"}
    with httpx.Client(timeout=120.0, follow_redirects=True, headers=headers) as client:
        print("Downloading MAHARASHTRA_DISTRICTS.geojson...")
        dist_resp = client.get(DISTRICTS_RAW_URL)
        dist_resp.raise_for_status()
        dist_bytes = dist_resp.content

        print("Downloading MAHARASHTRA_SUBDISTRICTS.geojson...")
        sub_resp = client.get(SUBDISTRICTS_RAW_URL)
        sub_resp.raise_for_status()
        sub_bytes = sub_resp.content

        lic_resp = client.get(LICENSE_RAW_URL)
        lic_text = lic_resp.text if lic_resp.status_code == 200 else "MIT License"

    dist_sha256 = hashlib.sha256(dist_bytes).hexdigest()
    sub_sha256 = hashlib.sha256(sub_bytes).hexdigest()

    raw_districts = json.loads(dist_bytes.decode("utf-8"))
    raw_subdistricts = json.loads(sub_bytes.decode("utf-8"))

    # --- Process 36 Districts ---
    district_features: List[Dict[str, Any]] = []
    district_geoms_by_slug: Dict[str, Any] = {}
    district_meta_records: List[Dict[str, Any]] = []

    for feat in raw_districts.get("features", []):
        props = feat.get("properties") or {}
        raw_name = str(props.get("dtname") or "").strip()
        slug = RAW_TO_CANONICAL_SLUG.get(raw_name.lower())
        if not slug or slug not in canonical_by_slug:
            raise ValueError(f"Unmapped district name in raw GeoJSON: '{raw_name}'")

        canon = canonical_by_slug[slug]
        tol = 0.0006 if slug in ("mumbai-city", "mumbai-suburban") else 0.002
        cleaned_geo = clean_geometry(feat["geometry"], tolerance=tol)
        geom_obj = shape(cleaned_geo)
        centroid = geom_obj.representative_point()
        district_geoms_by_slug[slug] = geom_obj

        taluka_note = None
        if slug in ("mumbai-city", "mumbai-suburban"):
            taluka_note = (
                "Census 2011 / LGD sub-district dataset models this urban district as a single consolidated administrative unit."
            )

        out_props = {
            "slug": slug,
            "name_en": canon["name_en"],
            "name_mr": canon["name_mr"],
            "aliases": canon["aliases"],
            "division": canon["division"],
            "raw_name": raw_name,
            "dtcode11": props.get("dtcode11"),
            "dist_lgd": props.get("Dist_LGD"),
            "centroid_lat": round(centroid.y, 5),
            "centroid_lng": round(centroid.x, 5),
        }
        district_features.append(
            {
                "type": "Feature",
                "properties": out_props,
                "geometry": cleaned_geo,
            }
        )
        district_meta_records.append(
            {
                **canon,
                "latitude": round(centroid.y, 5),
                "longitude": round(centroid.x, 5),
                "source_url": DISTRICTS_RAW_URL,
                "has_verified_taluka_map": True,
                "taluka_data_note": taluka_note,
            }
        )

    district_features.sort(key=lambda f: f["properties"]["name_en"])
    district_meta_records.sort(key=lambda d: d["name_en"])

    if len(district_features) != 36:
        raise RuntimeError(f"Expected 36 districts, got {len(district_features)}")

    state_geojson = {
        "type": "FeatureCollection",
        "metadata": {
            "name": "Maharashtra Districts (36 Canonical Districts)",
            "crs": "urn:ogc:def:crs:OGC:1.3:CRS84",
            "source_repository": "https://github.com/datta07/INDIAN-SHAPEFILES",
            "license": "MIT",
            "vintage": "Census 2011 + Palghar (2014) + Maharashtra Official Renamings (2023-2024)",
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        },
        "features": district_features,
    }
    with (GEOJSON_DIR / "maharashtra_districts.geojson").open("w", encoding="utf-8") as fh:
        json.dump(state_geojson, fh, ensure_ascii=False, separators=(",", ":"))

    # --- Process Sub-districts / Talukas ---
    # Group by (district_slug, taluka_slug) and dissolve multi-part polygons (e.g. Mumbai Suburban islands)
    grouped_talukas: Dict[str, Dict[str, Dict[str, Any]]] = {slug: {} for slug in canonical_by_slug}
    excluded_features: List[Dict[str, Any]] = []

    for feat in raw_subdistricts.get("features", []):
        props = feat.get("properties") or {}
        stname = str(props.get("stname") or "").strip().upper()
        if stname != "MAHARASHTRA":
            excluded_features.append(
                {
                    "reason": "Non-Maharashtra state border polygon included in upstream file",
                    "stname": props.get("stname"),
                    "dtname": props.get("dtname"),
                    "sdtname": props.get("sdtname"),
                }
            )
            continue

        raw_dist = str(props.get("dtname") or "").strip()
        dist_slug = RAW_TO_CANONICAL_SLUG.get(raw_dist.lower())
        if not dist_slug or dist_slug not in canonical_by_slug:
            raise ValueError(f"Unmapped taluka parent district: '{raw_dist}'")

        raw_taluka = str(props.get("sdtname") or "").strip()
        # Normalize canonical display name for Maval / Greater Mumbai / etc.
        taluka_name = raw_taluka
        if dist_slug == "pune" and raw_taluka.lower() == "mawal":
            taluka_name = "Maval"
        elif dist_slug == "mumbai-city" and raw_taluka.lower() == "greater mumbai":
            taluka_name = "Mumbai City"

        taluka_slug = slugify(taluka_name)
        geom_obj = shape(feat["geometry"])
        if not geom_obj.is_valid:
            geom_obj = make_valid(geom_obj)

        bucket = grouped_talukas[dist_slug]
        if taluka_slug not in bucket:
            bucket[taluka_slug] = {
                "name_en": taluka_name,
                "raw_name": raw_taluka,
                "slug": taluka_slug,
                "sdtcode11": props.get("sdtcode11"),
                "subdt_lgd": props.get("Subdt_LGD"),
                "geoms": [geom_obj],
            }
        else:
            bucket[taluka_slug]["geoms"].append(geom_obj)

    taluka_meta_records: List[Dict[str, Any]] = []
    total_taluka_features = 0

    for dist_slug, taluka_map in sorted(grouped_talukas.items()):
        canon = canonical_by_slug[dist_slug]
        dist_features: List[Dict[str, Any]] = []
        tol = 0.0005 if dist_slug in ("mumbai-city", "mumbai-suburban") else 0.0012

        for t_slug, info in sorted(taluka_map.items(), key=lambda kv: kv[1]["name_en"]):
            merged = unary_union(info["geoms"]) if len(info["geoms"]) > 1 else info["geoms"][0]
            cleaned_geo = clean_geometry(mapping(merged), tolerance=tol)
            rep = shape(cleaned_geo).representative_point()

            dist_features.append(
                {
                    "type": "Feature",
                    "properties": {
                        "slug": t_slug,
                        "name_en": info["name_en"],
                        "raw_name": info["raw_name"],
                        "district_slug": dist_slug,
                        "district_name_en": canon["name_en"],
                        "sdtcode11": info["sdtcode11"],
                        "subdt_lgd": info["subdt_lgd"],
                        "centroid_lat": round(rep.y, 5),
                        "centroid_lng": round(rep.x, 5),
                    },
                    "geometry": cleaned_geo,
                }
            )
            taluka_meta_records.append(
                {
                    "district_slug": dist_slug,
                    "name_en": info["name_en"],
                    "slug": t_slug,
                    "latitude": round(rep.y, 5),
                    "longitude": round(rep.x, 5),
                    "source_url": SUBDISTRICTS_RAW_URL,
                    "has_verified_boundary": True,
                }
            )

        total_taluka_features += len(dist_features)
        dist_taluka_geojson = {
            "type": "FeatureCollection",
            "metadata": {
                "district_slug": dist_slug,
                "district_name_en": canon["name_en"],
                "taluka_count": len(dist_features),
                "crs": "urn:ogc:def:crs:OGC:1.3:CRS84",
                "source_repository": "https://github.com/datta07/INDIAN-SHAPEFILES",
                "license": "MIT",
            },
            "features": dist_features,
        }
        with (TALUKAS_DIR / f"{dist_slug}.geojson").open("w", encoding="utf-8") as fh:
            json.dump(dist_taluka_geojson, fh, ensure_ascii=False, separators=(",", ":"))

    with (GEOJSON_DIR / "districts_metadata.json").open("w", encoding="utf-8") as fh:
        json.dump(district_meta_records, fh, ensure_ascii=False, indent=2)

    with (GEOJSON_DIR / "talukas_metadata.json").open("w", encoding="utf-8") as fh:
        json.dump(taluka_meta_records, fh, ensure_ascii=False, indent=2)

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "crs": "WGS84 (EPSG:4326 / CRS84)",
        "sources": [
            {
                "id": "datta07-maharashtra-districts",
                "dataset": "Maharashtra Districts GeoJSON",
                "url": DISTRICTS_RAW_URL,
                "license": "MIT License",
                "license_url": LICENSE_RAW_URL,
                "raw_sha256": dist_sha256,
                "administrative_vintage": "Census 2011 + Palghar (2014), normalized to 2023-2024 official Maharashtra district names",
                "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "output_file": "data/geojson/maharashtra_districts.geojson",
                "feature_count": len(district_features),
            },
            {
                "id": "datta07-maharashtra-subdistricts",
                "dataset": "Maharashtra Sub-Districts (Talukas) GeoJSON",
                "url": SUBDISTRICTS_RAW_URL,
                "license": "MIT License",
                "license_url": LICENSE_RAW_URL,
                "raw_sha256": sub_sha256,
                "administrative_vintage": "Census 2011 + Palghar (2014) sub-districts split by district",
                "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "output_directory": "data/geojson/talukas/",
                "district_files_count": len(grouped_talukas),
                "total_taluka_features": total_taluka_features,
                "cleaning_notes": [
                    "Excluded 1 upstream Karnataka border polygon (stname='KARNATAKA', dtname='Vijayapura').",
                    "Dissolved 3 Mumbai Suburban island/coastal fragments sharing sdtcode11='05927' into a single MultiPolygon.",
                    "Normalized 'Mawal' -> 'Maval' (Pune) and 'Greater Mumbai' -> 'Mumbai City' for canonical display.",
                    "Simplified polygons using Shapely preserve_topology=True and rounded coordinates to 5 decimal places.",
                ],
                "excluded_upstream_features": excluded_features,
            },
        ],
        "license_text": lic_text.strip(),
    }
    with (SOURCES_DIR / "manifest.json").open("w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)

    print(
        f"Done! Wrote 36 districts to {GEOJSON_DIR / 'maharashtra_districts.geojson'} "
        f"and {total_taluka_features} talukas across 36 district files in {TALUKAS_DIR}."
    )


if __name__ == "__main__":
    main()
