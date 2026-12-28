"""
NusaSehat Analytics — Sistem Visualisasi Data Kesehatan Publik Indonesia
========================================================================
Aplikasi web analitik interaktif (Flask + Plotly Python + Tema Kustom)
untuk Proyek Kelompok Mata Kuliah Visualisasi Data dan Informasi (Sektor 1: Kesehatan).

Endpoint:
  - GET /               : Antarmuka Dashboard Interaktif (Peta Satelit 3D WebGL default, HTTP 200)
  - GET /2d             : Mode Peta Koroplet 2D Plotly (alternatif ringan tanpa WebGL)
  - GET /preview-3d     : Alias untuk mode Peta Satelit 3D
  - GET /api/dashboard  : API JSON terfilter (KPI + 6 grafik Plotly + narasi dinamis + tabel)
  - GET /api/geojson    : Batas administrasi 34 provinsi BAKOSURTANAL (cache 24 jam)
  - GET /api/export.csv : Unduh CSV hasil penyaringan aktif
  - GET /health         : Pemeriksaan status layanan & cache memori
"""

from __future__ import annotations

import io
import os
from datetime import datetime, timezone

from flask import Flask, Response, jsonify, render_template, request

from charts import build_dashboard_payload
from data_store import cache_stats, filter_datasets, get_filter_metadata, load_indonesia_geojson
from theme import METRIC_CATALOG, REGION_COLORS, TOKENS, css_variables, normalize_theme

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False


def _parse_filter_params() -> tuple[int, int, tuple[str, ...] | None, str, str, str]:
    meta = get_filter_metadata()
    min_y, max_y = meta["min_year"], meta["max_year"]

    try:
        year_start = int(request.args.get("year_start", min_y))
    except (TypeError, ValueError):
        year_start = min_y

    try:
        year_end = int(request.args.get("year_end", max_y))
    except (TypeError, ValueError):
        year_end = max_y

    year_start = max(min_y, min(max_y, year_start))
    year_end = max(min_y, min(max_y, year_end))
    if year_start > year_end:
        year_start, year_end = year_end, year_start

    raw_regions = request.args.get("regions", "").strip()
    if raw_regions and raw_regions != "ALL":
        valid_regions = set(meta["regions"])
        selected = tuple(r.strip() for r in raw_regions.split(",") if r.strip() in valid_regions)
        regions = selected if selected else None
    else:
        regions = None

    province = request.args.get("province", "ALL").strip()
    if province != "ALL" and province not in set(meta["provinces"]):
        province = "ALL"

    metric = request.args.get("metric", "stunting_pct").strip()
    if metric not in METRIC_CATALOG:
        metric = "stunting_pct"

    disease_category = request.args.get("disease_category", "ALL").strip()
    if disease_category != "ALL" and disease_category not in set(meta["disease_categories"]):
        disease_category = "ALL"

    return year_start, year_end, regions, province, metric, disease_category


def _render_dashboard(preview_3d: bool = False) -> str:
    meta = get_filter_metadata()
    metrics = [
        {"key": k, "label": v["label"], "short": v["short"], "benchmark": v["benchmark_label"]}
        for k, v in METRIC_CATALOG.items()
    ]
    return render_template(
        "index.html",
        meta=meta,
        metrics=metrics,
        region_colors=REGION_COLORS,
        theme_css=css_variables(),
        tokens=TOKENS,
        preview_3d=preview_3d,
    )


@app.route("/")
def index() -> str:
    return _render_dashboard(preview_3d=True)


@app.route("/2d")
def index_2d() -> str:
    return _render_dashboard(preview_3d=False)


@app.route("/preview-3d")
def preview_3d() -> str:
    return _render_dashboard(preview_3d=True)


@app.route("/api/geojson")
def api_geojson() -> Response:
    geojson = load_indonesia_geojson()
    if geojson is None:
        return jsonify({"error": "GeoJSON not available"}), 404
    resp = jsonify(geojson)
    resp.headers["Cache-Control"] = "public, max-age=86400"
    return resp


@app.route("/api/dashboard")
def api_dashboard() -> Response:
    year_start, year_end, regions, province, metric, disease_category = _parse_filter_params()
    include_geojson = request.args.get("geo_cached", "0").strip() != "1"
    theme_mode = normalize_theme(request.args.get("theme", "dark"))
    hdf, ddf = filter_datasets(
        year_start=year_start,
        year_end=year_end,
        regions=regions,
        disease_category=disease_category,
    )
    payload = build_dashboard_payload(
        hdf=hdf,
        ddf=ddf,
        metric=metric,
        focus_province=province,
        include_geojson=include_geojson,
        theme_mode=theme_mode,
    )
    payload["theme"] = theme_mode
    payload["filters"] = {
        "year_start": year_start,
        "year_end": year_end,
        "regions": list(regions) if regions else [],
        "province": province,
        "metric": metric,
        "disease_category": disease_category,
    }
    return jsonify(payload)


@app.route("/api/export.csv")
def api_export_csv() -> Response:
    year_start, year_end, regions, province, _metric, disease_category = _parse_filter_params()
    hdf, _ = filter_datasets(
        year_start=year_start,
        year_end=year_end,
        regions=regions,
        disease_category=disease_category,
    )
    if province != "ALL":
        hdf = hdf[hdf["province"] == province]

    buf = io.StringIO()
    hdf.to_csv(buf, index=False)
    filename = f"nusasehat_kesehatan_{year_start}_{year_end}.csv"
    return Response(
        buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.route("/health")
def health() -> Response:
    meta = get_filter_metadata()
    return jsonify(
        {
            "status": "ok",
            "service": "nusasehat-analytics",
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "dataset": {
                "provinces": meta["total_provinces"],
                "health_rows": meta["health_rows"],
                "disease_rows": meta["disease_rows"],
                "storage": meta["storage_engine"],
            },
            "cache": cache_stats(),
        }
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5050"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
