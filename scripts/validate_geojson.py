"""Validate local Maharashtra district and taluka GeoJSON files (WGS84, topology, counts, containment)."""

import json
from pathlib import Path
import sys
from typing import Any, Dict, List

from shapely.geometry import shape

REPO_ROOT = Path(__file__).resolve().parents[1]
GEOJSON_DIR = REPO_ROOT / "data" / "geojson"
TALUKAS_DIR = GEOJSON_DIR / "talukas"
SOURCES_DIR = REPO_ROOT / "data" / "sources"

MAHA_LON_MIN, MAHA_LON_MAX = 72.4, 81.2
MAHA_LAT_MIN, MAHA_LAT_MAX = 15.4, 22.4


def validate_coordinates(coords: Any, path_label: str) -> None:
    """Recursively verify all coordinates are valid WGS84 lon/lat within Maharashtra bounds."""
    if isinstance(coords, list):
        if coords and isinstance(coords[0], (int, float)):
            lon, lat = float(coords[0]), float(coords[1])
            if not (MAHA_LON_MIN <= lon <= MAHA_LON_MAX and MAHA_LAT_MIN <= lat <= MAHA_LAT_MAX):
                raise ValueError(f"{path_label}: coordinate ({lon}, {lat}) outside Maharashtra WGS84 bounds")
        else:
            for item in coords:
                validate_coordinates(item, path_label)


def main() -> int:
    with (SOURCES_DIR / "districts_canonical.json").open("r", encoding="utf-8") as fh:
        expected_slugs = {d["slug"] for d in json.load(fh)}

    state_file = GEOJSON_DIR / "maharashtra_districts.geojson"
    if not state_file.exists():
        print(f"ERROR: Missing {state_file}")
        return 1

    with state_file.open("r", encoding="utf-8") as fh:
        state_gj = json.load(fh)

    features = state_gj.get("features", [])
    if len(features) != 36:
        print(f"ERROR: Expected 36 districts, found {len(features)}")
        return 1

    district_geoms: Dict[str, Any] = {}
    found_slugs = set()
    for feat in features:
        props = feat.get("properties") or {}
        slug = props.get("slug")
        if not slug or slug in found_slugs:
            print(f"ERROR: Missing or duplicate district slug: {slug}")
            return 1
        found_slugs.add(slug)

        geom = shape(feat["geometry"])
        if geom.is_empty or not geom.is_valid:
            print(f"ERROR: Invalid or empty geometry for district '{slug}'")
            return 1

        validate_coordinates(feat["geometry"]["coordinates"], f"district:{slug}")
        district_geoms[slug] = geom

    if found_slugs != expected_slugs:
        missing = expected_slugs - found_slugs
        extra = found_slugs - expected_slugs
        print(f"ERROR: District mismatch. Missing={missing}, Extra={extra}")
        return 1

    total_talukas = 0
    warnings: List[str] = []

    for slug in sorted(expected_slugs):
        t_file = TALUKAS_DIR / f"{slug}.geojson"
        if not t_file.exists():
            print(f"ERROR: Missing taluka GeoJSON for district '{slug}'")
            return 1
        with t_file.open("r", encoding="utf-8") as fh:
            t_gj = json.load(fh)

        t_feats = t_gj.get("features", [])
        if not t_feats:
            print(f"ERROR: Empty taluka features in {t_file}")
            return 1

        seen_talukas = set()
        dist_geom = district_geoms[slug]
        for feat in t_feats:
            props = feat.get("properties") or {}
            t_slug = props.get("slug")
            if not t_slug or t_slug in seen_talukas:
                print(f"ERROR: Missing or duplicate taluka slug '{t_slug}' in '{slug}'")
                return 1
            seen_talukas.add(t_slug)

            t_geom = shape(feat["geometry"])
            if t_geom.is_empty or not t_geom.is_valid:
                print(f"ERROR: Invalid geometry for taluka '{slug}/{t_slug}'")
                return 1
            validate_coordinates(feat["geometry"]["coordinates"], f"taluka:{slug}/{t_slug}")

            # Verify spatial overlap with parent district
            overlap_ratio = dist_geom.intersection(t_geom).area / max(t_geom.area, 1e-12)
            if overlap_ratio < 0.85:
                warnings.append(
                    f"Low overlap ({overlap_ratio:.2%}) for taluka '{slug}/{t_slug}' inside parent district"
                )

            total_talukas += 1

    size_kb = round(state_file.stat().st_size / 1024, 1)
    print(f"VALIDATED: 36/36 districts ({size_kb} KB) and {total_talukas} talukas across 36 district files.")
    if warnings:
        print(f"Warnings ({len(warnings)}):")
        for w in warnings[:10]:
            print(" -", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
