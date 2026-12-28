"""
Lapisan Akses Data & Caching — NusaSehat Analytics
==================================================
Membaca dataset terstruktur dari SQLite (`data/nusasehat.db`) dan Apache Parquet
(`data/*.parquet`) dengan mekanisme server-side in-memory cache (`functools.lru_cache`)
yang setara dengan `@st.cache_data` / `@st.cache_resource` sehingga filter interaktif
tidak membebani disk ataupun memori server pada request berulang.
"""

from __future__ import annotations

import json
import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "nusasehat.db"
GEOJSON_PATH = DATA_DIR / "indonesia_provinces.geojson"
HEALTH_PARQUET = DATA_DIR / "indonesia_health_2019_2024.parquet"
DISEASE_PARQUET = DATA_DIR / "disease_prevalence_2019_2024.parquet"
HEALTH_CSV = DATA_DIR / "indonesia_health_2019_2024.csv"
DISEASE_CSV = DATA_DIR / "disease_prevalence_2019_2024.csv"

REGION_ORDER = [
    "Sumatera",
    "Jawa & Bali",
    "Kalimantan",
    "Sulawesi",
    "Nusa Tenggara",
    "Maluku & Papua",
]


@lru_cache(maxsize=2)
def load_health_dataframe() -> pd.DataFrame:
    """Memuat tabel utama kesehatan 34 provinsi (2019-2024) dengan cache memori."""
    df = None
    if HEALTH_PARQUET.exists():
        try:
            df = pd.read_parquet(HEALTH_PARQUET)
        except ImportError:
            df = None
    if df is None and DB_PATH.exists():
        with sqlite3.connect(DB_PATH) as conn:
            df = pd.read_sql_query("SELECT * FROM provincial_health", conn)
    if df is None:
        df = pd.read_csv(HEALTH_CSV)

    df["year"] = df["year"].astype(int)
    return df


@lru_cache(maxsize=2)
def load_disease_dataframe() -> pd.DataFrame:
    """Memuat tabel prevalensi 6 penyakit prioritas (2019-2024) dengan cache memori."""
    df = None
    if DISEASE_PARQUET.exists():
        try:
            df = pd.read_parquet(DISEASE_PARQUET)
        except ImportError:
            df = None
    if df is None and DB_PATH.exists():
        with sqlite3.connect(DB_PATH) as conn:
            df = pd.read_sql_query("SELECT * FROM disease_prevalence", conn)
    if df is None:
        df = pd.read_csv(DISEASE_CSV)

    df["year"] = df["year"].astype(int)
    return df


@lru_cache(maxsize=1)
def load_indonesia_geojson() -> dict[str, Any] | None:
    """Memuat batas poligon 34 provinsi Indonesia (BAKOSURTANAL) dengan cache memori."""
    if not GEOJSON_PATH.exists():
        return None
    return json.loads(GEOJSON_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def get_filter_metadata() -> dict[str, Any]:
    """Mengambil opsi filter global (tahun, kawasan, provinsi, kategori penyakit)."""
    hdf = load_health_dataframe()
    ddf = load_disease_dataframe()
    years = sorted(hdf["year"].unique().tolist())
    provinces = sorted(hdf["province"].unique().tolist())
    regions = [r for r in REGION_ORDER if r in set(hdf["region"].unique())]
    prov_reg_df = hdf[["province", "region"]].drop_duplicates().sort_values(["region", "province"])
    provinces_by_region = {
        r: prov_reg_df.loc[prov_reg_df["region"] == r, "province"].tolist()
        for r in regions
    }
    province_region_map = dict(zip(prov_reg_df["province"], prov_reg_df["region"]))
    disease_categories = sorted(ddf["category"].unique().tolist())
    return {
        "years": years,
        "min_year": int(min(years)),
        "max_year": int(max(years)),
        "regions": regions,
        "provinces": provinces,
        "provinces_by_region": provinces_by_region,
        "province_region_map": province_region_map,
        "disease_categories": disease_categories,
        "total_provinces": len(provinces),
        "health_rows": int(len(hdf)),
        "disease_rows": int(len(ddf)),
        "storage_engine": "Apache Parquet + SQLite Indexed + LRU Memory Cache",
    }


def filter_datasets(
    year_start: int = 2019,
    year_end: int = 2024,
    regions: tuple[str, ...] | None = None,
    disease_category: str = "ALL",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Menyaring dataset kesehatan dan penyakit sesuai parameter filter aktif."""
    if year_start > year_end:
        year_start, year_end = year_end, year_start

    hdf = load_health_dataframe()
    ddf = load_disease_dataframe()

    h_mask = (hdf["year"] >= year_start) & (hdf["year"] <= year_end)
    d_mask = (ddf["year"] >= year_start) & (ddf["year"] <= year_end)

    if regions:
        region_set = set(regions)
        h_mask &= hdf["region"].isin(region_set)
        d_mask &= ddf["region"].isin(region_set)

    if disease_category and disease_category != "ALL":
        d_mask &= ddf["category"] == disease_category

    return hdf.loc[h_mask].copy(), ddf.loc[d_mask].copy()


def cache_stats() -> dict[str, Any]:
    """Statistik cache untuk pemantauan performa endpoint /health."""
    h_info = load_health_dataframe.cache_info()
    d_info = load_disease_dataframe.cache_info()
    return {
        "health_cache_hits": h_info.hits,
        "health_cache_misses": h_info.misses,
        "disease_cache_hits": d_info.hits,
        "disease_cache_misses": d_info.misses,
    }
