"""Tests for destination filtering, pagination, detail view, nearby places, and global search."""

from fastapi.testclient import TestClient


def test_destination_filters_and_pagination(client: TestClient) -> None:
    all_resp = client.get("/api/destinations")
    assert all_resp.status_code == 200
    assert all_resp.json()["total"] == 3

    pune_resp = client.get("/api/districts/pune/destinations")
    assert pune_resp.status_code == 200
    assert pune_resp.json()["total"] == 2

    maval_resp = client.get("/api/talukas/maval/destinations?district=pune")
    assert maval_resp.status_code == 200
    maval_data = maval_resp.json()
    assert maval_data["total"] == 1
    assert maval_data["items"][0]["slug"] == "lonavala"

    hidden_resp = client.get("/api/destinations?category=hidden-gems")
    assert hidden_resp.status_code == 200
    assert hidden_resp.json()["total"] == 1
    assert hidden_resp.json()["items"][0]["slug"] == "pratapgad-fort"


def test_destination_detail_and_nearby(client: TestClient) -> None:
    resp = client.get("/api/destinations/sinhagad-fort")
    assert resp.status_code == 200
    data = resp.json()
    assert data["name_en"] == "Sinhagad Fort"
    assert data["district"]["slug"] == "pune"
    assert data["taluka"]["slug"] == "haveli"
    # Lonavala and Pratapgad are both within 80 km of Sinhagad
    nearby_slugs = {n["slug"] for n in data["nearby_destinations"]}
    assert "lonavala" in nearby_slugs


def test_global_search_english_marathi_and_aliases(client: TestClient) -> None:
    # Alternate name match
    r1 = client.get("/api/search?q=Kondhana")
    assert r1.status_code == 200
    assert any(d["slug"] == "sinhagad-fort" for d in r1.json()["destinations"])

    # Marathi match
    r2 = client.get("/api/search?q=सिंहगड")
    assert r2.status_code == 200
    assert any(d["slug"] == "sinhagad-fort" for d in r2.json()["destinations"])

    # Historical district alias match
    r3 = client.get("/api/search?q=Aurangabad")
    assert r3.status_code == 200
    assert any(d["slug"] == "chhatrapati-sambhajinagar" for d in r3.json()["districts"])
