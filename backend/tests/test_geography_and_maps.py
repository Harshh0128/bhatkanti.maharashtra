"""Tests for health, coverage, 36 districts, alias normalization, talukas, and GeoJSON endpoints."""

from fastapi.testclient import TestClient


def test_health_and_coverage(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["database"] == "connected"

    cov = client.get("/api/coverage")
    assert cov.status_code == 200
    data = cov.json()
    assert data["total_districts"] == 36
    assert data["districts_with_taluka_maps"] == 36
    assert data["total_talukas"] == 357
    assert data["total_destinations"] == 3


def test_all_36_districts_and_historical_aliases(client: TestClient) -> None:
    list_resp = client.get("/api/districts")
    assert list_resp.status_code == 200
    districts = list_resp.json()
    assert len(districts) == 36

    # Verify alias resolution for renamed Maharashtra districts
    alias_checks = [
        ("ahmednagar", "ahilyanagar"),
        ("aurangabad", "chhatrapati-sambhajinagar"),
        ("osmanabad", "dharashiv"),
    ]
    for alias, expected_slug in alias_checks:
        r = client.get(f"/api/districts/{alias}")
        assert r.status_code == 200
        assert r.json()["slug"] == expected_slug

    # Verify all 36 district GeoJSON taluka maps load cleanly
    for dist in districts:
        m_resp = client.get(f"/api/maps/district/{dist['slug']}")
        assert m_resp.status_code == 200
        gj = m_resp.json()
        assert gj["type"] == "FeatureCollection"
        assert gj["available"] is True
        assert len(gj["features"]) >= 1


def test_state_geojson_and_pune_talukas(client: TestClient) -> None:
    state_resp = client.get("/api/maps/maharashtra")
    assert state_resp.status_code == 200
    state_gj = state_resp.json()
    assert state_gj["type"] == "FeatureCollection"
    assert len(state_gj["features"]) == 36
    pune_feat = next(f for f in state_gj["features"] if f["properties"]["slug"] == "pune")
    assert pune_feat["properties"]["destination_count"] == 2
    assert pune_feat["properties"]["taluka_count"] == 14

    pune_talukas = client.get("/api/districts/pune/talukas").json()
    names = {t["name_en"] for t in pune_talukas}
    assert {"Maval", "Mulshi", "Junnar", "Haveli", "Bhor", "Baramati"}.issubset(names)


def test_missing_district_returns_404(client: TestClient) -> None:
    resp = client.get("/api/districts/atlantis")
    assert resp.status_code == 404
