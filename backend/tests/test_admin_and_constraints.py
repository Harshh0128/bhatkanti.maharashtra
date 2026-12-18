"""Tests for admin authorization, bulk import, and SQLite district-taluka integrity constraints."""

import json

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.geography import Category, District, Taluka


def test_admin_rbac_enforced(client: TestClient) -> None:
    # Unauthenticated -> 401
    assert client.get("/api/admin/coverage").status_code == 401

    # Normal traveler -> 403
    user_token = client.post(
        "/api/auth/login",
        json={"email": "traveler@example.com", "password": "TravelPass123!"},
    ).json()["access_token"]
    assert (
        client.get("/api/admin/coverage", headers={"Authorization": f"Bearer {user_token}"}).status_code
        == 403
    )

    # Admin -> 200
    admin_token = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    ).json()["access_token"]
    resp = client.get("/api/admin/coverage", headers={"Authorization": f"Bearer {admin_token}"})
    assert resp.status_code == 200
    assert resp.json()["total_districts"] == 36


def test_admin_json_import_with_duplicate_skip(client: TestClient) -> None:
    admin_token = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    ).json()["access_token"]

    payload = [
        {
            "name_en": "Shaniwar Wada",
            "name_mr": "शनिवार वाडा",
            "slug": "shaniwar-wada",
            "district_slug": "pune",
            "taluka_slug": "pune-city",
            "category_slug": "historical-places",
            "description_en": "18th-century fortification in the heart of Pune built by the Peshwas.",
            "latitude": 18.5196,
            "longitude": 73.8554,
            "is_featured": True,
        },
        {
            "name_en": "Sinhagad Fort",
            "slug": "sinhagad-fort",
            "district_slug": "pune",
            "category_slug": "forts",
            "description_en": "Duplicate entry should be skipped.",
            "latitude": 18.3663,
            "longitude": 73.7559,
        },
    ]

    resp = client.post(
        "/api/admin/import",
        files={"file": ("import.json", json.dumps(payload).encode("utf-8"), "application/json")},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    summary = resp.json()
    assert summary["created"] == 1
    assert summary["skipped_duplicates"] == 1
    assert summary["errors"] == []


def test_sqlite_trigger_rejects_mismatched_taluka_district(test_db_session: Session) -> None:
    pune = test_db_session.scalar(select(District).where(District.slug == "pune"))
    satara = test_db_session.scalar(select(District).where(District.slug == "satara"))
    satara_taluka = test_db_session.scalar(select(Taluka).where(Taluka.district_id == satara.id))
    cat = test_db_session.scalar(select(Category).limit(1))

    with pytest.raises(IntegrityError):
        test_db_session.execute(
            text(
                """
                INSERT INTO destinations (
                    district_id, taluka_id, category_id, name_en, slug,
                    description_en, latitude, longitude, coordinates_verified,
                    is_featured, is_hidden_gem, created_at, updated_at
                ) VALUES (
                    :d_id, :t_id, :c_id, 'Bad Cross District Place', 'bad-cross-district',
                    'Should fail trigger.', 18.5, 73.8, 1, 0, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                )
                """
            ),
            {"d_id": pune.id, "t_id": satara_taluka.id, "c_id": cat.id},
        )
        test_db_session.commit()
    test_db_session.rollback()
