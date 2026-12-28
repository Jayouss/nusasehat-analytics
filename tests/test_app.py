"""Unit & API regression tests for NusaSehat Analytics."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import app  # noqa: E402


def test_public_homepage_http_200():
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"NusaSehat" in resp.data
    assert b"archipelago3d.js" in resp.data

    resp_2d = client.get("/2d")
    assert resp_2d.status_code == 200
    assert b"NUSASEHAT_3D_PREVIEW" not in resp_2d.data

    resp_alias = client.get("/preview-3d")
    assert resp_alias.status_code == 200
    assert b"archipelago3d.js" in resp_alias.data


def test_health_endpoint_and_cache():
    client = app.test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["status"] == "ok"
    assert data["dataset"]["provinces"] == 34
    assert data["dataset"]["health_rows"] == 204
    assert data["dataset"]["disease_rows"] == 1224


def test_dashboard_api_default_and_filtered():
    client = app.test_client()

    r1 = client.get("/api/dashboard")
    assert r1.status_code == 200
    j1 = r1.get_json()
    assert j1["empty"] is False
    assert len(j1["kpis"]["cards"]) == 4
    assert len(j1["charts"]) == 6
    assert len(j1["table"]) == 34

    r2 = client.get(
        "/api/dashboard?year_start=2021&year_end=2024&regions=Sumatera&metric=doctor_ratio_per_1k"
    )
    assert r2.status_code == 200
    j2 = r2.get_json()
    assert j2["empty"] is False
    assert len(j2["table"]) == 10  # 10 provinces in Sumatera
    assert j2["active_metric"] == "doctor_ratio_per_1k"


def test_export_csv():
    client = app.test_client()
    resp = client.get("/api/export.csv?year_start=2024&year_end=2024")
    assert resp.status_code == 200
    assert "text/csv" in resp.content_type
    lines = resp.get_data(as_text=True).strip().splitlines()
    assert len(lines) == 35  # 1 header + 34 provinces


def test_geojson_endpoint_and_cached_dashboard():
    client = app.test_client()
    geo_resp = client.get("/api/geojson")
    assert geo_resp.status_code == 200
    assert "max-age=86400" in geo_resp.headers.get("Cache-Control", "")
    geo_data = geo_resp.get_json()
    assert len(geo_data["features"]) == 34

    dash_resp = client.get("/api/dashboard?metric=bed_ratio_per_1k&geo_cached=1")
    assert dash_resp.status_code == 200
    payload = dash_resp.get_json()
    assert payload["kpis"]["cards"][3]["metric_key"] == "bed_ratio_per_1k"
    assert payload["kpis"]["cards"][3]["is_active"] is True
    assert "geojson" not in payload["charts"]["geo"]["figure"]["data"][0]


def test_light_mode_theme_payload():
    client = app.test_client()
    resp = client.get("/api/dashboard?theme=light&geo_cached=1")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["theme"] == "light"
    assert data["charts"]["geo"]["figure"]["layout"]["geo"]["landcolor"] == "#DDE8E3"
    assert data["charts"]["disease"]["figure"]["data"][0]["textfont"]["color"] == "#FFFFFF"
