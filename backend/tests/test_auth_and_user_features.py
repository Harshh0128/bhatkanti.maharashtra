"""Tests for authentication, token revocation, favourites, trips, reviews, and owner protection."""

from fastapi.testclient import TestClient


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_register_login_profile_and_logout_revocation(client: TestClient) -> None:
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Aarav Kulkarni",
            "email": "aarav@example.com",
            "password": "StrongPassword99!",
            "preferred_language": "mr",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "user"
    assert "password_hash" not in reg.json()["user"]

    me = client.get("/api/auth/me", headers=_auth_headers(token))
    assert me.status_code == 200
    assert me.json()["preferred_language"] == "mr"

    logout = client.post("/api/auth/logout", headers=_auth_headers(token))
    assert logout.status_code == 200

    # Token must be rejected immediately after logout
    after_logout = client.get("/api/auth/me", headers=_auth_headers(token))
    assert after_logout.status_code == 401


def test_favourites_trips_and_owner_only_isolation(client: TestClient) -> None:
    login1 = client.post("/api/auth/login", json={"email": "traveler@example.com", "password": "TravelPass123!"})
    assert login1.status_code == 200
    t1 = login1.json()["access_token"]

    login2 = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "AdminPass123!"})
    t2 = login2.json()["access_token"]

    dest_id = client.get("/api/destinations/sinhagad-fort").json()["id"]
    dest2_id = client.get("/api/destinations/lonavala").json()["id"]

    # Favourites CRUD
    fav_add = client.post("/api/favourites", json={"destination_id": dest_id}, headers=_auth_headers(t1))
    assert fav_add.status_code == 201
    favs = client.get("/api/favourites", headers=_auth_headers(t1)).json()
    assert len(favs) == 1

    # Trip CRUD + reordering
    trip_create = client.post(
        "/api/trips",
        json={
            "trip_name": "Sahyadri Weekend",
            "start_date": "2026-12-20",
            "end_date": "2026-12-22",
            "destinations": [
                {"destination_id": dest_id, "visit_order": 1},
                {"destination_id": dest2_id, "visit_order": 2},
            ],
        },
        headers=_auth_headers(t1),
    )
    assert trip_create.status_code == 201
    trip_id = trip_create.json()["id"]
    assert len(trip_create.json()["destinations"]) == 2

    # Another user cannot read/modify/delete traveler's trip
    assert client.get(f"/api/trips/{trip_id}", headers=_auth_headers(t2)).status_code == 403
    assert client.delete(f"/api/trips/{trip_id}", headers=_auth_headers(t2)).status_code == 403

    # Owner reorders trip destinations
    trip_upd = client.put(
        f"/api/trips/{trip_id}",
        json={
            "destinations": [
                {"destination_id": dest2_id, "visit_order": 1},
                {"destination_id": dest_id, "visit_order": 2},
            ]
        },
        headers=_auth_headers(t1),
    )
    assert trip_upd.status_code == 200
    assert trip_upd.json()["destinations"][0]["destination_id"] == dest2_id
    assert trip_upd.json()["start_date"] == "2026-12-20"

    cleared = client.put(f"/api/trips/{trip_id}", json={"start_date": None}, headers=_auth_headers(t1))
    assert cleared.status_code == 200
    assert cleared.json()["start_date"] is None
    assert cleared.json()["end_date"] == "2026-12-22"


def test_reviews_validation_and_ownership(client: TestClient) -> None:
    t1 = client.post(
        "/api/auth/login",
        json={"email": "traveler@example.com", "password": "TravelPass123!"},
    ).json()["access_token"]
    t2 = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    ).json()["access_token"]

    # Invalid rating fails validation
    bad = client.post(
        "/api/destinations/sinhagad-fort/reviews",
        json={"rating": 6, "comment": "Too high"},
        headers=_auth_headers(t1),
    )
    assert bad.status_code == 422

    # Valid review
    ok = client.post(
        "/api/destinations/sinhagad-fort/reviews",
        json={"rating": 5, "comment": "Breathtaking views and crisp heritage plaques."},
        headers=_auth_headers(t1),
    )
    assert ok.status_code == 201
    review_id = ok.json()["id"]

    # Duplicate review rejected with 409
    dup = client.post(
        "/api/destinations/sinhagad-fort/reviews",
        json={"rating": 4, "comment": "Second try"},
        headers=_auth_headers(t1),
    )
    assert dup.status_code == 409

    # Aggregate rating reflects genuine review
    detail = client.get("/api/destinations/sinhagad-fort").json()
    assert detail["average_rating"] == 5.0
    assert detail["review_count"] == 1
    assert client.get("/api/destinations?district=pune&page_size=1").json()["has_ratings"] is True

    # Regular user (register user 3) cannot edit user 1's review
    t3 = client.post(
        "/api/auth/register",
        json={"name": "User Three", "email": "u3@example.com", "password": "Password123!"},
    ).json()["access_token"]
    forbidden = client.put(
        f"/api/reviews/{review_id}",
        json={"rating": 1},
        headers=_auth_headers(t3),
    )
    assert forbidden.status_code == 403

    # Admin can moderate review status to hidden
    mod = client.patch(
        f"/api/admin/reviews/{review_id}",
        json={"status": "hidden"},
        headers=_auth_headers(t2),
    )
    assert mod.status_code == 200
    assert client.get("/api/destinations/sinhagad-fort").json()["review_count"] == 0
    assert client.get("/api/destinations?district=pune").json()["has_ratings"] is False

    own = "/api/destinations/sinhagad-fort/reviews/mine"
    assert client.get(own, headers=_auth_headers(t1)).json()["status"] == "hidden"
    assert client.get(own, headers=_auth_headers(t3)).json() is None
