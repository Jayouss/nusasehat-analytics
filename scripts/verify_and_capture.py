"""
Automated End-to-End Verification & Visual Capture Script
=========================================================
1. Tests all Flask routes (/health, /, /api/dashboard, /api/export.csv) via test client
   plus filter combinations & cache hit behavior.
2. Starts local Flask server on an ephemeral port and launches headless Chromium via Playwright
   to inspect console errors, horizontal overflow, rendered charts, filter reactivity,
   and capture desktop (1440x900) + mobile (375x812) screenshots into report/assets/.
"""

from __future__ import annotations

import socket
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from app import app  # noqa: E402

ASSETS_DIR = ROOT_DIR / "report" / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)


def run_api_checks() -> None:
    client = app.test_client()

    r_home = client.get("/")
    assert r_home.status_code == 200, f"GET / failed: {r_home.status_code}"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    h_json = r_health.get_json()
    assert h_json["status"] == "ok" and h_json["dataset"]["provinces"] == 34

    # Default dashboard payload
    r_dash = client.get("/api/dashboard")
    assert r_dash.status_code == 200
    d_json = r_dash.get_json()
    assert d_json["empty"] is False
    assert len(d_json["kpis"]["cards"]) == 4
    assert set(d_json["charts"].keys()) == {"trend", "geo", "workforce", "disease", "distribution", "correlation"}
    assert len(d_json["table"]) == 34

    # Multi-filter test
    r_filt = client.get(
        "/api/dashboard?year_start=2021&year_end=2024&regions=Nusa+Tenggara,Maluku+%26+Papua"
        "&province=Nusa+Tenggara+Timur&metric=bor_pct&disease_category=Penyakit+Menular+(PM)"
    )
    assert r_filt.status_code == 200
    f_json = r_filt.get_json()
    assert f_json["empty"] is False
    assert len(f_json["table"]) == 6  # 2 Nusa Tenggara + 4 Maluku & Papua
    assert f_json["active_metric"] == "bor_pct"

    # CSV export test
    r_csv = client.get("/api/export.csv?year_start=2023&year_end=2024")
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.content_type
    lines = r_csv.get_data(as_text=True).strip().splitlines()
    assert len(lines) == 69  # header + 34 * 2 years

    # Cache hit check
    h2 = client.get("/health").get_json()
    assert h2["cache"]["health_cache_hits"] >= 1
    print("[PASS] API & Cache verification passed (6 charts, 5 filters, CSV export, LRU cache hits).")


def get_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def run_browser_checks() -> None:
    port = get_free_port()
    server_thread = threading.Thread(
        target=lambda: app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False),
        daemon=True,
    )
    server_thread.start()
    time.sleep(1.2)

    base_url = f"http://127.0.0.1:{port}"
    console_errors: list[str] = []
    page_errors: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch()

        # Desktop 1440x900
        page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(base_url, wait_until="networkidle", timeout=45000)
        page.wait_for_selector(".kpi-val", timeout=20000)
        page.wait_for_selector("#chart-trend .plot-container", timeout=20000)
        page.wait_for_selector("#chart-geo .plot-container", timeout=20000)
        page.wait_for_selector("#chart-disease .plot-container", timeout=20000)
        page.wait_for_timeout(1400)

        overflow_desktop = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        chart_count = page.evaluate("document.querySelectorAll('.js-plotly-plot .plot-container').length")
        assert chart_count == 6, f"Expected 6 Plotly charts, got {chart_count}"
        assert not overflow_desktop, "Desktop horizontal overflow detected!"

        # Capture above-the-fold hero & full panels for inspection + Technical Report PDF
        page.screenshot(path=str(ASSETS_DIR / "desktop_hero.png"), full_page=False)
        page.locator("#panel-geo").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.locator("#section-geospatial").screenshot(path=str(ASSETS_DIR / "desktop_geo_box.png"))
        page.locator("#section-workforce").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.locator("#section-workforce").screenshot(path=str(ASSETS_DIR / "desktop_workforce_corr.png"))
        page.locator("#panel-disease").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.locator("#panel-disease").screenshot(path=str(ASSETS_DIR / "desktop_heatmap.png"))

        # Test interactive filtering in live browser (select region + reset)
        page.evaluate("window.scrollTo(0, 0)")
        page.click('button.reg-btn[data-region="Nusa Tenggara"]')
        page.wait_for_timeout(900)
        scope_text = page.locator("#scope-value").inner_text()
        assert "2 Provinsi" in scope_text, f"Expected 2 Provinsi after Nusa Tenggara filter, got: {scope_text}"

        # Reset filters
        page.click("#reset-filters-btn")
        page.wait_for_timeout(900)
        scope_reset = page.locator("#scope-value").inner_text()
        assert "34 Provinsi" in scope_reset, f"Expected 34 Provinsi after reset, got: {scope_reset}"

        # Mobile 375x812
        m_page = browser.new_page(viewport={"width": 375, "height": 812}, device_scale_factor=2)
        m_page.on("console", lambda msg: console_errors.append(f"[mobile] {msg.text}") if msg.type == "error" else None)
        m_page.goto(base_url, wait_until="networkidle", timeout=45000)
        m_page.wait_for_selector(".kpi-val", timeout=20000)
        m_page.wait_for_timeout(1200)
        overflow_mobile = m_page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
        assert not overflow_mobile, "Mobile 375px horizontal overflow detected!"
        m_page.screenshot(path=str(ASSETS_DIR / "mobile_hero.png"), full_page=False)

        browser.close()

    assert not console_errors, f"Console errors found: {console_errors}"
    assert not page_errors, f"Page errors found: {page_errors}"
    print("[PASS] Playwright Desktop (1440px) & Mobile (375px) render, 6 charts, interactive filter & 0 console errors!")


if __name__ == "__main__":
    run_api_checks()
    run_browser_checks()
