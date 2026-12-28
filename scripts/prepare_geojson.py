"""
Normalizes data/indonesia_provinces.geojson (34 BAKOSURTANAL provinces) so each
feature has `id` = ISO `province_code` (ID-AC .. ID-PA) matching nusasehat.db,
and rounds coordinates to 3 decimals to keep payload fast and crisp.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
GJ_PATH = ROOT_DIR / "data" / "indonesia_provinces.geojson"

# Standard BPS 2-digit province codes -> our ISO province_code
BPS_TO_ISO = {
    11: "ID-AC", 12: "ID-SU", 13: "ID-SB", 14: "ID-RI", 15: "ID-JA",
    16: "ID-SS", 17: "ID-BE", 18: "ID-LA", 19: "ID-BB", 21: "ID-KR",
    31: "ID-JK", 32: "ID-JB", 33: "ID-JT", 34: "ID-YO", 35: "ID-JI", 36: "ID-BT",
    51: "ID-BA", 52: "ID-NB", 53: "ID-NT",
    61: "ID-KB", 62: "ID-KT", 63: "ID-KS", 64: "ID-KI", 65: "ID-KU",
    71: "ID-SA", 72: "ID-ST", 73: "ID-SN", 74: "ID-SG", 75: "ID-GO", 76: "ID-SR",
    81: "ID-MA", 82: "ID-MU", 91: "ID-PA", 92: "ID-PB", 94: "ID-PA",
}

NAME_FALLBACK = {
    "DI. ACEH": "ID-AC", "ACEH": "ID-AC",
    "SUMATERA UTARA": "ID-SU", "SUMATERA BARAT": "ID-SB", "RIAU": "ID-RI",
    "JAMBI": "ID-JA", "SUMATERA SELATAN": "ID-SS", "BENGKULU": "ID-BE",
    "LAMPUNG": "ID-LA", "BANGKA BELITUNG": "ID-BB", "KEPULAUAN RIAU": "ID-KR",
    "DKI JAKARTA": "ID-JK", "JAWA BARAT": "ID-JB", "JAWA TENGAH": "ID-JT",
    "DAERAH ISTIMEWA YOGYAKARTA": "ID-YO", "DI YOGYAKARTA": "ID-YO",
    "JAWA TIMUR": "ID-JI", "PROBANTEN": "ID-BT", "BANTEN": "ID-BT",
    "BALI": "ID-BA", "NUSATENGGARA BARAT": "ID-NB", "NUSA TENGGARA BARAT": "ID-NB",
    "NUSA TENGGARA TIMUR": "ID-NT", "NUSATENGGARA TIMUR": "ID-NT",
    "KALIMANTAN BARAT": "ID-KB", "KALIMANTAN TENGAH": "ID-KT",
    "KALIMANTAN SELATAN": "ID-KS", "KALIMANTAN TIMUR": "ID-KI", "KALIMANTAN UTARA": "ID-KU",
    "SULAWESI UTARA": "ID-SA", "SULAWESI TENGAH": "ID-ST", "SULAWESI SELATAN": "ID-SN",
    "SULAWESI TENGGARA": "ID-SG", "GORONTALO": "ID-GO", "SULAWESI BARAT": "ID-SR",
    "MALUKU": "ID-MA", "MALUKU UTARA": "ID-MU",
    "IRIAN JAYA BARAT": "ID-PB", "PAPUA BARAT": "ID-PB",
    "IRIAN JAYA TIMUR": "ID-PA", "IRIAN JAYA TENGAH": "ID-PA", "PAPUA": "ID-PA",
}


def ring_signed_area(ring: list[list[float]]) -> float:
    """Shoelace signed area in lon/lat: >0 = CCW, <0 = CW."""
    area = 0.0
    n = len(ring)
    for i in range(n - 1):
        x1, y1 = ring[i]
        x2, y2 = ring[i + 1]
        area += (x1 * y2 - x2 * y1)
    return 0.5 * area


def fix_polygon_winding(poly_coords: list) -> list:
    """Plotly/D3 geo expects exterior ring CLOCKWISE (area < 0) and holes CCW (area > 0)."""
    fixed = []
    for idx, ring in enumerate(poly_coords):
        if len(ring) < 4:
            fixed.append(ring)
            continue
        area = ring_signed_area(ring)
        if idx == 0:
            # Exterior ring must be CW (area < 0) for D3 spherical fill
            fixed.append(list(reversed(ring)) if area > 0 else ring)
        else:
            # Hole must be CCW (area > 0)
            fixed.append(list(reversed(ring)) if area < 0 else ring)
    return fixed


def fix_geometry_winding(geom: dict) -> dict:
    if geom["type"] == "Polygon":
        geom["coordinates"] = fix_polygon_winding(geom["coordinates"])
    elif geom["type"] == "MultiPolygon":
        geom["coordinates"] = [fix_polygon_winding(p) for p in geom["coordinates"]]
    return geom


def round_coords(obj):
    if isinstance(obj, list):
        if len(obj) == 2 and isinstance(obj[0], (int, float)) and isinstance(obj[1], (int, float)):
            return [round(float(obj[0]), 3), round(float(obj[1]), 3)]
        return [round_coords(x) for x in obj]
    return obj


def main() -> None:
    gj = json.loads(GJ_PATH.read_text(encoding="utf-8"))
    mapped = []
    seen = set()
    for feat in gj["features"]:
        props = feat.get("properties", {})
        kode = props.get("kode")
        name = str(props.get("Propinsi", "")).strip().upper()
        iso = None
        if kode is not None:
            try:
                iso = BPS_TO_ISO.get(int(kode))
            except (TypeError, ValueError):
                iso = None
        if iso is None:
            iso = NAME_FALLBACK.get(name)
        print(f"kode={kode!s:>4} | {name:<30} -> {iso}")
        if iso:
            feat["id"] = iso
            feat["properties"] = {"province_code": iso, "raw_name": name}
            feat["geometry"]["coordinates"] = round_coords(feat["geometry"]["coordinates"])
            mapped.append(feat)
            seen.add(iso)

    expected = set(BPS_TO_ISO.values())
    missing = expected - seen
    print(f"\nMapped {len(mapped)} features, unique ISO codes: {len(seen)}/34, missing: {sorted(missing)}")

    # Merge any duplicate ISO polygons into MultiPolygon so each province_code is unique
    by_iso: dict[str, dict] = {}
    for feat in mapped:
        iso = feat["id"]
        geom = feat["geometry"]
        if iso not in by_iso:
            by_iso[iso] = feat
        else:
            existing = by_iso[iso]["geometry"]
            polys_a = existing["coordinates"] if existing["type"] == "MultiPolygon" else [existing["coordinates"]]
            polys_b = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
            by_iso[iso]["geometry"] = {"type": "MultiPolygon", "coordinates": polys_a + polys_b}

    for feat in by_iso.values():
        feat["geometry"] = fix_geometry_winding(feat["geometry"])

    out = {"type": "FeatureCollection", "features": list(by_iso.values())}
    GJ_PATH.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"Saved normalized GeoJSON: {GJ_PATH.stat().st_size / 1024:.1f} KB ({len(out['features'])} unique provinces)")


if __name__ == "__main__":
    main()
