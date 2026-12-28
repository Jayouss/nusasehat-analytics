"""
Pabrik Visualisasi & Narasi Data — NusaSehat Editorial Intelligence (Comp A)
============================================================================
Menghasilkan 6 visualisasi Plotly berbeda + judul editorial dinamis + ranking panel:
  1. True 34-Province Choropleth Map (BAKOSURTANAL GeoJSON) + Subtle Centroid Dots
  2. Synchronized Dual-Axis Time-Series (Stunting vs RPJMN 14% & BOR vs 60-85% Band)
  3. Stacked Horizontal Bar (Komposisi Tenaga Kesehatan per 10.000 Penduduk)
  4. Annotated Disease Intensity Heatmap (6 Penyakit Prioritas × 6 Kawasan)
  5. Statistical Box Plot + Jitter Strip (Sebaran & Outlier per Kawasan)
  6. Multivariate Bubble Scatter + OLS Trendline (Korelasi Dokter vs Stunting + WHO)
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.utils import PlotlyJSONEncoder

from data_store import REGION_ORDER, load_indonesia_geojson
from theme import (
    BENCHMARKS,
    METRIC_CATALOG,
    REGION_SYMBOLS,
    apply_clinical_layout,
    get_theme_bundle,
)


def _to_json_dict(fig: go.Figure) -> dict[str, Any]:
    return json.loads(json.dumps(fig, cls=PlotlyJSONEncoder))


def _weighted_mean(df: pd.DataFrame, value_col: str, weight_col: str) -> float:
    if df.empty:
        return 0.0
    weights = df[weight_col].to_numpy(dtype=float)
    vals = df[value_col].to_numpy(dtype=float)
    w_sum = float(np.sum(weights))
    if w_sum <= 0:
        return float(np.mean(vals))
    return float(np.average(vals, weights=weights))


def build_kpis(hdf: pd.DataFrame, focus_province: str = "ALL", metric: str = "stunting_pct") -> dict[str, Any]:
    """Menghitung 4 metrik ticker editorial, headline dinamis, ranking singkat, dan spotlight."""
    if hdf.empty:
        return {"empty": True, "cards": [], "headline": "", "ranking": [], "spotlight": None}

    latest_yr = int(hdf["year"].max())
    earliest_yr = int(hdf["year"].min())

    latest_df = hdf[hdf["year"] == latest_yr]
    earliest_df = hdf[hdf["year"] == earliest_yr]

    nat_stunt_latest = _weighted_mean(latest_df, "stunting_pct", "population_million")
    nat_bor_latest = _weighted_mean(latest_df, "bor_pct", "hospitals_count")
    nat_doc_latest = _weighted_mean(latest_df, "doctor_ratio_per_1k", "population_million")

    spotlight = None
    if focus_province != "ALL" and focus_province in set(latest_df["province"]):
        scope_label = focus_province
        latest_scope = latest_df[latest_df["province"] == focus_province]
        earliest_scope = earliest_df[earliest_df["province"] == focus_province]
        row = latest_scope.iloc[0]
        spotlight = {
            "province": row["province"],
            "region": row["region"],
            "year": latest_yr,
            "stunting_pct": round(float(row["stunting_pct"]), 1),
            "stunting_vs_nat": round(float(row["stunting_pct"] - nat_stunt_latest), 1),
            "bor_pct": round(float(row["bor_pct"]), 1),
            "bor_vs_nat": round(float(row["bor_pct"] - nat_bor_latest), 1),
            "doctor_ratio": round(float(row["doctor_ratio_per_1k"]), 2),
            "doc_vs_nat": round(float(row["doctor_ratio_per_1k"] - nat_doc_latest), 2),
            "hospitals": int(row["hospitals_count"]),
            "puskesmas": int(row["puskesmas_count"]),
            "uhh": round(float(row["life_expectancy_yrs"]), 2),
            "stunting_tier": row["stunting_tier"],
        }
    else:
        n_prov = int(latest_df["province"].nunique())
        scope_label = f"{n_prov} Provinsi"
        latest_scope = latest_df
        earliest_scope = earliest_df

    stunt_now = _weighted_mean(latest_scope, "stunting_pct", "population_million")
    stunt_prev = _weighted_mean(earliest_scope, "stunting_pct", "population_million")
    stunt_delta = 0.0 if abs(stunt_now - stunt_prev) < 0.05 else (stunt_now - stunt_prev)

    bor_now = _weighted_mean(latest_scope, "bor_pct", "hospitals_count")
    bor_prev = _weighted_mean(earliest_scope, "bor_pct", "hospitals_count")
    bor_delta = 0.0 if abs(bor_now - bor_prev) < 0.05 else (bor_now - bor_prev)

    doc_now = _weighted_mean(latest_scope, "doctor_ratio_per_1k", "population_million")
    bed_now = _weighted_mean(latest_scope, "bed_ratio_per_1k", "population_million")
    uhh_now = _weighted_mean(latest_scope, "life_expectancy_yrs", "population_million")
    jkn_now = _weighted_mean(latest_scope, "jkn_coverage_pct", "population_million")

    below_who = int((latest_df["doctor_ratio_per_1k"] < 1.0).sum())
    below_bed = int((latest_df["bed_ratio_per_1k"] < 1.0).sum())
    total_p = int(len(latest_df))

    # Ranking ringkas (top 4 tertinggi + 3 terendah sebagai benchmark, sejajar tinggi dengan panel tren)
    m_info = METRIC_CATALOG.get(metric, METRIC_CATALOG["stunting_pct"])
    sorted_snap = latest_df.sort_values(metric, ascending=not m_info["lower_is_better"])
    if len(sorted_snap) <= 7:
        picked = sorted_snap
    else:
        picked = pd.concat([sorted_snap.head(4), sorted_snap.tail(3)], ignore_index=True)

    max_v = max(0.01, float(latest_df[metric].max()))
    ranking = []
    for _, r in picked.iterrows():
        val = float(r[metric])
        is_good = (val <= m_info["benchmark"]) if m_info["lower_is_better"] else (val >= m_info["benchmark"])
        is_crit = (val >= 28.0) if metric == "stunting_pct" else (val < m_info["benchmark"] * 0.75)
        bar_tone = "emerald" if is_good else ("crimson" if is_crit else "terracotta")
        ranking.append(
            {
                "province": r["province"],
                "region": r["region"],
                "value": val,
                "formatted": f"{val:{m_info['fmt']}}{m_info['unit']}",
                "pct_width": round(min(100.0, (val / max_v) * 100.0), 1),
                "tone": bar_tone,
            }
        )

    fourth_card = (
        {
            "id": "bed",
            "metric_key": "bed_ratio_per_1k",
            "is_active": metric == "bed_ratio_per_1k",
            "value": f"{bed_now:.2f}",
            "label": "Tempat Tidur/1.000",
            "sub": f"({below_bed}/{total_p} < WHO 1,0)",
            "tone": "emerald" if bed_now >= 1.0 else "crimson",
        }
        if metric == "bed_ratio_per_1k"
        else {
            "id": "uhh",
            "metric_key": "life_expectancy_yrs",
            "is_active": metric == "life_expectancy_yrs",
            "value": f"{uhh_now:.2f}",
            "unit": "Thn",
            "label": "Harapan Hidup",
            "sub": f"(JKN {jkn_now:.1f}%)",
            "tone": "ink",
        }
    )

    return {
        "empty": False,
        "latest_year": latest_yr,
        "earliest_year": earliest_yr,
        "scope_label": scope_label,
        "total_hospitals": int(latest_scope["hospitals_count"].sum()),
        "total_puskesmas": int(latest_scope["puskesmas_count"].sum()),
        "total_population_mil": round(float(latest_scope["population_million"].sum()), 1),
        "spotlight": spotlight,
        "ranking": ranking,
        "ranking_metric_label": m_info["label"],
        "cards": [
            {
                "id": "stunting",
                "metric_key": "stunting_pct",
                "is_active": metric == "stunting_pct",
                "value": f"{stunt_now:.1f}%",
                "label": f"Stunting {latest_yr}",
                "sub": f"({stunt_delta:+.1f} pp sejak {earliest_yr})",
                "tone": "crimson" if stunt_now > 14.0 else "emerald",
            },
            {
                "id": "bor",
                "metric_key": "bor_pct",
                "is_active": metric == "bor_pct",
                "value": f"{bor_now:.1f}%",
                "label": "BOR RS",
                "sub": "(Ideal 60–85%)" if 60.0 <= bor_now <= 85.0 else f"({bor_delta:+.1f} pp)",
                "tone": "teal",
            },
            {
                "id": "doctor",
                "metric_key": "doctor_ratio_per_1k",
                "is_active": metric == "doctor_ratio_per_1k",
                "value": f"{doc_now:.2f}",
                "label": "Dokter/1.000",
                "sub": f"({below_who}/{total_p} < WHO)",
                "tone": "ink",
            },
            fourth_card,
        ],
    }


def build_geospatial_map(
    hdf: pd.DataFrame,
    metric: str,
    focus_province: str = "ALL",
    include_geojson: bool = True,
    theme_mode: str = "dark",
) -> dict[str, Any]:
    """Chart 1 (Hero): True 34-Province Choropleth Map (BAKOSURTANAL GeoJSON)."""
    tb = get_theme_bundle(theme_mode)
    t = tb["tokens"]
    latest_yr = int(hdf["year"].max())
    snap = hdf[hdf["year"] == latest_yr].copy()
    m_info = METRIC_CATALOG.get(metric, METRIC_CATALOG["stunting_pct"])
    geojson = load_indonesia_geojson()
    colorscale = tb["stunting_colorscale"] if metric == "stunting_pct" else tb["capacity_colorscale"]

    fig = go.Figure()

    if metric == "stunting_pct":
        zmin, zmax = 5.0, 40.0
    else:
        zmin = float(snap[metric].min())
        zmax = float(snap[metric].quantile(0.95)) if len(snap) >= 8 else float(snap[metric].max())
        if zmax - zmin < 0.05:
            zmax = zmin + 0.5
    fmt = m_info["fmt"]
    unit = m_info["unit"]

    if geojson is not None:
        choro_kwargs: dict[str, Any] = dict(
            locations=snap["province_code"],
            z=snap[metric],
            text=snap["province"],
            colorscale=colorscale,
            zmin=zmin,
            zmax=zmax,
            marker_line_color=tb["geo_poly_line"],
            marker_line_width=0.75,
            customdata=np.stack(
                [
                    snap["region"],
                    snap["stunting_pct"],
                    snap["bor_pct"],
                    snap["doctor_ratio_per_1k"],
                    snap["bed_ratio_per_1k"],
                    snap["life_expectancy_yrs"],
                    snap["population_million"],
                    snap["hospitals_count"],
                ],
                axis=-1,
            ),
            hovertemplate=(
                "<b>%{text}</b> · %{customdata[0]}<br>"
                f"<b>{m_info['short']}: %{{z:{fmt}}}{unit}</b><br>"
                "Stunting: %{customdata[1]:.1f}% · BOR RS: %{customdata[2]:.1f}%<br>"
                "Dokter: %{customdata[3]:.2f}/1.000 · Tempat Tidur: %{customdata[4]:.2f}/1.000<br>"
                "UHH: %{customdata[5]:.2f} thn · Penduduk: %{customdata[6]:.2f} jt · RS: %{customdata[7]} unit"
                "<extra></extra>"
            ),
            colorbar=dict(
                orientation="h",
                x=0.04,
                y=0.14,
                xanchor="left",
                yanchor="bottom",
                len=0.25,
                thickness=9,
                bgcolor=t["surface_strong"],
                bordercolor=t["border_subtle"],
                borderwidth=1,
                title=dict(
                    text=f"{m_info['short'].upper()} ({unit.strip()})",
                    side="top",
                    font=dict(size=12, family="IBM Plex Mono, monospace", color=t["ink_secondary"]),
                ),
                tickfont=dict(size=12, family="IBM Plex Mono, monospace", color=t["ink_primary"]),
                ticksuffix="%" if unit == "%" else "",
            ),
            showscale=True,
        )
        if include_geojson:
            choro_kwargs["geojson"] = geojson
        fig.add_trace(go.Choropleth(**choro_kwargs))

    # Garis Khatulistiwa (0°00' EQ) halus melintasi Nusantara
    fig.add_trace(
        go.Scattergeo(
            lat=[0.0, 0.0],
            lon=[90.0, 148.0],
            mode="lines",
            line=dict(color=tb["geo_eq_line"], width=1.0, dash="dot"),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scattergeo(
            lat=[0.75],
            lon=[141.2],
            mode="text",
            text=["0°00' EQ"],
            textfont=dict(size=12, family="IBM Plex Mono, monospace", color=t["ink_secondary"]),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    # Proportional centroid rings (populasi)
    sizes = np.clip(np.sqrt(snap["population_million"].to_numpy()) * 3.2, 5.0, 20.0)
    fig.add_trace(
        go.Scattergeo(
            lat=snap["latitude"],
            lon=snap["longitude"],
            mode="markers",
            text=snap["province"],
            marker=dict(
                size=sizes,
                color=tb["bubble_fill"],
                line=dict(color=tb["bubble_line"], width=0.9),
            ),
            hoverinfo="skip",
            showlegend=False,
        )
    )

    highest_row = snap.loc[snap[metric].idxmax()]
    lowest_row = snap.loc[snap[metric].idxmin()]
    fmt = m_info["fmt"]
    unit = m_info["unit"]

    # Highlight fokus provinsi — target ring presisi; label pill mengambang dirender sebagai glass callout HTML
    focus_callout: dict[str, Any] | None = None
    if focus_province != "ALL" and focus_province in set(snap["province"]):
        pf = snap[snap["province"] == focus_province]
        p_val = float(pf[metric].iloc[0])
        if m_info["lower_is_better"]:
            pin_tone = "crimson" if p_val > 20.0 else ("emerald" if p_val <= 14.0 else "accent")
        else:
            pin_tone = "emerald" if p_val >= m_info["benchmark"] else "accent"
        focus_callout = {
            "province": focus_province,
            "metric_short": m_info["short"],
            "formatted": f"{p_val:{fmt}}{unit}",
            "region": str(pf["region"].iloc[0]),
            "tone": pin_tone,
        }
        fig.add_trace(
            go.Scattergeo(
                lat=pf["latitude"],
                lon=pf["longitude"],
                mode="markers",
                name="focus_ring_outer",
                marker=dict(
                    size=24,
                    color=tb["focus_fill"],
                    line=dict(color=t["accent"], width=1.6),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scattergeo(
                lat=pf["latitude"],
                lon=pf["longitude"],
                mode="markers",
                name="focus_ring_core",
                marker=dict(
                    size=9,
                    color=t["accent"],
                    line=dict(color=tb["focus_ring"], width=2.2),
                ),
                hoverinfo="skip",
                showlegend=False,
            )
        )
    elif len(snap) >= 4:
        hi_color = t["crimson_bright"] if m_info["lower_is_better"] else t["emerald"]
        lo_color = t["emerald"] if m_info["lower_is_better"] else t["crimson_bright"]
        java_north = {"DKI Jakarta", "Banten", "Jawa Barat", "Jawa Tengah", "DI Yogyakarta", "Jawa Timur"}

        def _ocean_label_pos(row: pd.Series, side: str) -> tuple[float, float, str]:
            lat_v = float(row["latitude"])
            lon_v = float(row["longitude"])
            prov = str(row["province"])
            if prov in java_north:
                return (lat_v + 1.55, lon_v + 0.85, "top center")
            if prov == "Bali":
                return (lat_v - 1.15, lon_v - 1.35, "bottom center")
            if prov == "Nusa Tenggara Timur":
                return (lat_v - 1.15, lon_v + 0.95, "bottom center")
            return (lat_v - (0.95 if side == "hi" else 1.05), lon_v, "bottom center")

        hi_lat, hi_lon, hi_pos = _ocean_label_pos(highest_row, "hi")
        lo_lat, lo_lon, lo_pos = _ocean_label_pos(lowest_row, "lo")

        for la, lo, pos, col, row in [
            (hi_lat, hi_lon, hi_pos, hi_color, highest_row),
            (lo_lat, lo_lon, lo_pos, lo_color, lowest_row),
        ]:
            fig.add_trace(
                go.Scattergeo(
                    lat=[la],
                    lon=[lo],
                    mode="text",
                    text=[f"<b>{row['province']}</b><br>{float(row[metric]):{fmt}}{unit}"],
                    textposition=pos,
                    textfont=dict(size=12, family="IBM Plex Mono, monospace", color=col),
                    hoverinfo="skip",
                    showlegend=False,
                )
            )

    fig.update_geos(
        scope="asia",
        resolution=50,
        lataxis=dict(
            range=[-16.5, 11.8],
            showgrid=True,
            dtick=5,
            gridcolor=tb["geo_grid"],
            gridwidth=0.6,
        ),
        lonaxis=dict(
            range=[90.0, 148.0],
            showgrid=True,
            dtick=10,
            gridcolor=tb["geo_grid"],
            gridwidth=0.6,
        ),
        showcountries=True,
        countrycolor=tb["geo_country"],
        showcoastlines=True,
        coastlinecolor=tb["geo_coast"],
        showland=True,
        landcolor=t["land_bg"],
        showocean=False,
        showlakes=False,
        bgcolor="rgba(0,0,0,0)",
    )

    apply_clinical_layout(
        fig,
        height=780,
        theme_mode=theme_mode,
        margin=dict(l=0, r=0, t=0, b=0),
        showlegend=False,
    )

    def _short_prov(name: str) -> str:
        short_map = {
            "Nusa Tenggara Timur": "NTT",
            "Nusa Tenggara Barat": "NTB",
            "DKI Jakarta": "Jakarta",
            "DI Yogyakarta": "DIY",
            "Kepulauan Bangka Belitung": "Babel",
            "Kepulauan Riau": "Kepri",
            "Kalimantan Tengah": "Kalteng",
            "Kalimantan Selatan": "Kalsel",
            "Kalimantan Timur": "Kaltim",
            "Kalimantan Barat": "Kalbar",
            "Kalimantan Utara": "Kaltara",
            "Sulawesi Tenggara": "Sultra",
            "Sulawesi Selatan": "Sulsel",
            "Sulawesi Tengah": "Sulteng",
            "Sulawesi Barat": "Sulbar",
            "Sulawesi Utara": "Sulut",
            "Sumatera Utara": "Sumut",
            "Sumatera Barat": "Sumbar",
            "Sumatera Selatan": "Sumsel",
        }
        return short_map.get(str(name), str(name))

    gap_val = float(highest_row[metric] - lowest_row[metric])
    avg_val = _weighted_mean(snap, metric, "population_million")
    if focus_province != "ALL" and focus_province in set(snap["province"]):
        pf = snap[snap["province"] == focus_province].iloc[0]
        p_val = float(pf[metric])
        diff_val = p_val - avg_val
        diff_sign = "+" if diff_val >= 0 else ""
        diff_unit = " pp" if unit == "%" else unit
        avg_full = "rata-rata nasional" if len(snap) >= 34 else "rata-rata kawasan terfilter"
        ranked = snap.sort_values(metric, ascending=False).reset_index(drop=True)
        rank_pos = int(ranked.index[ranked["province"] == focus_province][0]) + 1
        full_title = f"{m_info['short']} {latest_yr}: {focus_province} {p_val:{fmt}}{unit}"
        p_label = focus_province if len(full_title) <= 34 else _short_prov(focus_province)
        title = f"{m_info['short']} {latest_yr}: {p_label} {p_val:{fmt}}{unit}"
        summary = (
            f"{focus_province} mencatat {m_info['short'].lower()} {p_val:{fmt}}{unit} pada {latest_yr} "
            f"({diff_sign}{diff_val:{fmt}}{diff_unit} dari {avg_full} {avg_val:{fmt}}{unit}; "
            f"peringkat #{rank_pos} dari {len(snap)} provinsi)."
        )
    else:
        unique_regs = list(snap["region"].dropna().unique())
        scope_lbl = "Nasional" if len(snap) >= 34 else (unique_regs[0] if len(unique_regs) == 1 else f"{len(snap)} Provinsi")
        title = f"{m_info['short']} {latest_yr}: {scope_lbl} {avg_val:{fmt}}{unit}"
        summary = (
            f"{highest_row['province']} tertinggi ({highest_row[metric]:{fmt}}{unit}) dan "
            f"{lowest_row['province']} terendah ({lowest_row[metric]:{fmt}}{unit}) pada {len(snap)} provinsi terfilter "
            f"(rentang {gap_val:{fmt}}{unit})."
        )

    return {
        "id": "geo_map",
        "question_tag": "Q2 · Koroplet 34 Provinsi",
        "chart_type": "Choropleth Map",
        "insight_title": title,
        "summary": summary,
        "focus_callout": focus_callout,
        "figure": _to_json_dict(fig),
    }


def build_trend_chart(
    hdf: pd.DataFrame,
    focus_province: str = "ALL",
    theme_mode: str = "dark",
) -> dict[str, Any]:
    """Chart 2 (Hero Top-Right): Synchronized Dual-Axis Time-Series."""
    tb = get_theme_bundle(theme_mode)
    t = tb["tokens"]
    yearly = (
        hdf.groupby("year")
        .apply(
            lambda g: pd.Series(
                {
                    "stunting": _weighted_mean(g, "stunting_pct", "population_million"),
                    "bor": _weighted_mean(g, "bor_pct", "hospitals_count"),
                }
            ),
            include_groups=False,
        )
        .reset_index()
        .sort_values("year")
    )

    fig = go.Figure()

    # Pita BOR Ideal Kemenkes 60-85% (yaxis2)
    fig.add_shape(
        type="rect",
        xref="paper",
        yref="y2",
        x0=0,
        x1=1,
        y0=60,
        y1=85,
        fillcolor=tb["bor_band"],
        line_width=0,
        layer="below",
    )

    # Garis Stunting (yaxis kiri)
    fig.add_trace(
        go.Scatter(
            x=yearly["year"],
            y=yearly["stunting"],
            name="Stunting (%)",
            mode="lines+markers+text",
            line=dict(color=t["crimson"], width=2.8),
            marker=dict(size=6.5, color=t["crimson"], line=dict(color=t["surface_solid"], width=1.4)),
            text=[
                f"{v:.1f}%" if (i == 0 or i == len(yearly) - 1) else ""
                for i, v in enumerate(yearly["stunting"])
            ],
            textposition="top center",
            textfont=dict(size=12, family="IBM Plex Mono, monospace", color=t["crimson_bright"]),
            hovertemplate="<b>%{x}</b> · Stunting: <b>%{y:.1f}%</b><extra></extra>",
            yaxis="y",
        )
    )

    # Target RPJMN 14% (yaxis kiri)
    fig.add_hline(
        y=BENCHMARKS["stunting_rpjmn_target"],
        line_dash="dash",
        line_color=t["emerald"],
        line_width=1.4,
        annotation_text="Target RPJMN 14%",
        annotation_position="bottom left",
        annotation_font=dict(size=12, family="IBM Plex Mono, monospace", color=t["emerald"]),
    )

    # Garis BOR RS (yaxis2 kanan)
    fig.add_trace(
        go.Scatter(
            x=yearly["year"],
            y=yearly["bor"],
            name="BOR RS (%)",
            mode="lines+markers",
            line=dict(color=t["teal"], width=2.6),
            marker=dict(size=6, symbol="diamond", color=t["teal"]),
            hovertemplate="<b>%{x}</b> · BOR RS: <b>%{y:.1f}%</b><extra></extra>",
            yaxis="y2",
        )
    )

    if focus_province != "ALL" and focus_province in set(hdf["province"]):
        pf = hdf[hdf["province"] == focus_province].sort_values("year")
        fig.add_trace(
            go.Scatter(
                x=pf["year"],
                y=pf["stunting_pct"],
                name=f"Stunting · {focus_province}",
                mode="lines+markers",
                line=dict(color=t["ochre"], width=2.2, dash="dot"),
                marker=dict(size=5.5, symbol="square", color=t["ochre"]),
                hovertemplate=f"<b>{focus_province} (%{{x}})</b> · Stunting: %{{y:.1f}}%<extra></extra>",
                yaxis="y",
            )
        )

    fig.add_annotation(
        xref="paper",
        yref="y2",
        x=0.99,
        y=82,
        text="60–85% BOR ideal",
        showarrow=False,
        xanchor="right",
        font=dict(size=12, family="IBM Plex Mono, monospace", color=t["teal"]),
    )

    yr_min = int(yearly["year"].min())
    yr_max = int(yearly["year"].max())
    apply_clinical_layout(
        fig,
        height=272,
        theme_mode=theme_mode,
        margin=dict(l=44, r=46, t=34, b=32),
        legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="left", x=0, font=dict(size=12)),
        xaxis=dict(dtick=1, range=[yr_min - 0.25, yr_max + 0.3], showgrid=False, linecolor=t["border_strong"]),
        yaxis=dict(
            title="",
            range=[0, max(38, float(yearly["stunting"].max()) + 6)],
            ticksuffix="%",
            tickfont=dict(size=12, family="IBM Plex Mono, monospace", color=t["crimson_bright"]),
            gridcolor=t["border_faint"],
        ),
        yaxis2=dict(
            title="",
            overlaying="y",
            side="right",
            range=[35, 95],
            ticksuffix="%",
            showgrid=False,
            tickfont=dict(size=12, family="IBM Plex Mono, monospace", color=t["teal"]),
        ),
    )

    y0, y1 = int(yearly["year"].iloc[0]), int(yearly["year"].iloc[-1])
    s0, s1 = float(yearly["stunting"].iloc[0]), float(yearly["stunting"].iloc[-1])
    b1 = float(yearly["bor"].iloc[-1])
    drop = s0 - s1

    title = f"Tren {y0}–{y1}: Stunting turun {drop:.1f} pp ke {s1:.1f}%, BOR stabil di {b1:.1f}%"
    summary = (
        f"Stunting turun dari {s0:.1f}% ({y0}) ke {s1:.1f}% ({y1}), namun belum menyentuh garis target RPJMN 14%. "
        f"Sementara itu BOR rumah sakit pulih ke {b1:.1f}% dalam pita ideal Kemenkes 60–85%."
    )

    return {
        "id": "trend_stunting_bor",
        "question_tag": "Q1 · Tren Temporal",
        "chart_type": "Dual-Axis Time-Series",
        "insight_title": title,
        "summary": summary,
        "figure": _to_json_dict(fig),
    }


def build_workforce_bar(hdf: pd.DataFrame, theme_mode: str = "dark") -> dict[str, Any]:
    """Chart 3: Stacked Horizontal Bar — Komposisi Tenaga Kesehatan per 10.000 Penduduk."""
    tb = get_theme_bundle(theme_mode)
    t = tb["tokens"]
    latest_yr = int(hdf["year"].max())
    snap = hdf[hdf["year"] == latest_yr]

    grouped = (
        snap.groupby("region")
        .apply(
            lambda g: pd.Series(
                {
                    "gp": _weighted_mean(g, "gp_per_10k", "population_million"),
                    "specialist": _weighted_mean(g, "specialist_per_10k", "population_million"),
                    "nurse": _weighted_mean(g, "nurse_per_10k", "population_million"),
                    "midwife": _weighted_mean(g, "midwife_per_10k", "population_million"),
                }
            ),
            include_groups=False,
        )
        .reset_index()
    )
    grouped["total"] = grouped["gp"] + grouped["specialist"] + grouped["nurse"] + grouped["midwife"]
    grouped = grouped.sort_values("total", ascending=True)

    fig = go.Figure()
    series_defs = [
        ("gp", "Dokter Umum", t["emerald"]),
        ("specialist", "Dokter Spesialis", t["crimson"]),
        ("nurse", "Perawat", t["teal"]),
        ("midwife", "Bidan", t["ochre"]),
    ]

    for col, label, color in series_defs:
        fig.add_trace(
            go.Bar(
                y=grouped["region"],
                x=grouped[col],
                name=label,
                orientation="h",
                marker=dict(color=color, line=dict(color=tb["bar_sep"], width=1.0)),
                hovertemplate=f"<b>%{{y}}</b><br>{label}: <b>%{{x:.1f}}</b> / 10.000 pddk<extra></extra>",
            )
        )

    fig.add_trace(
        go.Scatter(
            y=grouped["region"],
            x=grouped["total"] + 0.9,
            mode="text",
            text=[f"{v:.1f}" for v in grouped["total"]],
            textposition="middle right",
            textfont=dict(size=12, family="IBM Plex Mono, monospace", color=t["ink_primary"]),
            showlegend=False,
            hoverinfo="skip",
        )
    )

    apply_clinical_layout(
        fig,
        height=336,
        theme_mode=theme_mode,
        barmode="stack",
        margin=dict(l=108, r=42, t=40, b=42),
        xaxis=dict(
            title="Tenaga Kesehatan per 10.000 Penduduk",
            range=[0, float(grouped["total"].max()) * 1.18],
            showgrid=True,
            gridcolor=tb["bar_grid"],
        ),
        yaxis=dict(showgrid=False),
    )

    top_reg = grouped.iloc[-1]
    bot_reg = grouped.iloc[0]
    spec_top = grouped.loc[grouped["specialist"].idxmax()]
    spec_bot = grouped.loc[grouped["specialist"].idxmin()]
    spec_ratio = float(spec_top["specialist"] / max(0.01, spec_bot["specialist"]))

    title = (
        f"Kepadatan SDM medis {top_reg['region']} ({top_reg['total']:.1f}/10rb) melampaui "
        f"{bot_reg['region']} ({bot_reg['total']:.1f}/10rb)"
    )
    summary = (
        f"Pada {latest_yr}, perawat dan bidan menjadi tulang punggung layanan di semua kawasan, "
        f"namun kepadatan dokter spesialis terpusat di {spec_top['region']} ({spec_top['specialist']:.2f}/10rb) — "
        f"{spec_ratio:.1f}× lebih tinggi dibandingkan {spec_bot['region']} ({spec_bot['specialist']:.2f}/10rb)."
    )

    return {
        "id": "workforce_bar",
        "question_tag": "Q3 · Tenaga Medis",
        "chart_type": "Stacked Bar",
        "insight_title": title,
        "summary": summary,
        "figure": _to_json_dict(fig),
    }


def build_disease_heatmap(ddf: pd.DataFrame, theme_mode: str = "dark") -> dict[str, Any]:
    """Chart 4: Annotated Intensity Heatmap — 6 Penyakit Prioritas × 6 Kawasan."""
    tb = get_theme_bundle(theme_mode)
    t = tb["tokens"]
    if ddf.empty:
        return {
            "id": "disease_heatmap",
            "question_tag": "Q4 · Beban Penyakit",
            "chart_type": "Heatmap",
            "insight_title": "Tidak ada data penyakit untuk kombinasi filter aktif",
            "summary": "Sesuaikan filter kawasan atau kategori penyakit untuk menampilkan matriks prevalensi.",
            "figure": _to_json_dict(go.Figure()),
        }

    pivot = ddf.pivot_table(
        index="disease",
        columns="region",
        values="prevalence_value",
        aggfunc="mean",
    )
    ordered_cols = [r for r in REGION_ORDER if r in pivot.columns]
    pivot = pivot[ordered_cols]

    row_means = pivot.mean(axis=1).sort_values(ascending=True)
    pivot = pivot.loc[row_means.index]

    row_min = pivot.min(axis=1)
    row_span = (pivot.max(axis=1) - row_min).replace(0, 1.0)
    z_norm = pivot.sub(row_min, axis=0).div(row_span, axis=0) * 100.0

    unit_map = ddf.groupby("disease")["unit"].first().to_dict()
    cat_map = ddf.groupby("disease")["category"].first().to_dict()

    def _short_unit(raw_u: str) -> str:
        u = (raw_u or "").strip()
        if "%" in u:
            return "%"
        if "100.000" in u or "100rb" in u:
            return "/100rb"
        if "10.000" in u or "10rb" in u:
            return "/10rb"
        if "1.000" in u:
            return "/1.000"
        return u

    def _short_disease(name: str) -> str:
        return "TB Paru" if name == "TB Paru (TBC)" else name

    def _wrap_region(r: str) -> str:
        return r.replace(" & ", " &<br>").replace("Nusa ", "Nusa<br>")

    y_labels = [f"{_short_disease(dis)} ({_short_unit(unit_map.get(dis, ''))})" for dis in pivot.index]
    x_labels = [_wrap_region(r) for r in ordered_cols]

    text_matrix = [[f"{val:.1f}" for val in row] for row in pivot.to_numpy()]
    custom_hover = [
        [
            [pivot.loc[dis, reg], unit_map.get(dis, ""), cat_map.get(dis, ""), reg]
            for reg in ordered_cols
        ]
        for dis in pivot.index
    ]

    fig = go.Figure(
        data=go.Heatmap(
            z=z_norm.to_numpy(),
            x=x_labels,
            y=y_labels,
            text=text_matrix,
            texttemplate="%{text}",
            textfont=dict(size=12, family="IBM Plex Mono, monospace", color=tb["heatmap_text"]),
            customdata=custom_hover,
            colorscale=tb["heatmap_colorscale"],
            zmin=0,
            zmax=100,
            xgap=4,
            ygap=4,
            colorbar=dict(
                title=dict(text="Indeks<br>Relatif", font=dict(size=12, color=t["ink_secondary"])),
                thickness=10,
                tickvals=[0, 50, 100],
                ticktext=["Rendah", "Sedang", "Puncak"],
                tickfont=dict(size=12, family="IBM Plex Mono, monospace", color=t["ink_secondary"]),
            ),
            hovertemplate=(
                "<b>%{y}</b> · %{customdata[3]}<br>"
                "Kategori: %{customdata[2]}<br>"
                "Prevalensi Rata-rata: <b>%{customdata[0]:.2f}</b> (%{customdata[1]})"
                "<extra></extra>"
            ),
        )
    )

    apply_clinical_layout(
        fig,
        height=336,
        theme_mode=theme_mode,
        margin=dict(l=156, r=14, t=14, b=48),
        xaxis=dict(side="bottom", showgrid=False, tickangle=0),
        yaxis=dict(showgrid=False, automargin=True),
    )

    top_disease = row_means.index[-1]
    peak_region = pivot.loc[top_disease].idxmax()
    peak_val = float(pivot.loc[top_disease, peak_region])
    top_unit = _short_unit(unit_map.get(top_disease, ""))
    low_region = pivot.loc[top_disease].idxmin()
    low_val = float(pivot.loc[top_disease, low_region])

    title = f"Beban penyakit: {top_disease} memuncak di {peak_region} ({peak_val:.1f} {top_unit})"
    summary = (
        f"Warna dinormalisasi per baris (0–100) dengan nilai aktual tercetak langsung pada sel. "
        f"Pada cakupan aktif ({len(ordered_cols)} kawasan), {top_disease} tertinggi di {peak_region} ({peak_val:.1f} {top_unit}) "
        f"dan terendah di {low_region} ({low_val:.1f} {top_unit})."
    )

    return {
        "id": "disease_heatmap",
        "question_tag": "Q4 · Beban Penyakit",
        "chart_type": "Annotated Heatmap",
        "insight_title": title,
        "summary": summary,
        "figure": _to_json_dict(fig),
    }


def build_distribution_boxplot(
    hdf: pd.DataFrame,
    metric: str,
    theme_mode: str = "dark",
) -> dict[str, Any]:
    """Chart 5: Statistical Box Plot + Jitter Strip — Sebaran & Outlier per Kawasan."""
    tb = get_theme_bundle(theme_mode)
    t = tb["tokens"]
    reg_colors = tb["region_colors"]
    m_info = METRIC_CATALOG.get(metric, METRIC_CATALOG["stunting_pct"])
    regions_present = [r for r in REGION_ORDER if r in set(hdf["region"].unique())]

    medians = hdf.groupby("region")[metric].median()
    regions_sorted = sorted(regions_present, key=lambda r: medians.get(r, 0.0), reverse=True)

    fig = go.Figure()
    for reg in regions_sorted:
        sub = hdf[hdf["region"] == reg]
        color = reg_colors.get(reg, t["teal"])
        short_reg = reg.replace(" & ", " &<br>").replace("Nusa ", "Nusa<br>")
        fig.add_trace(
            go.Box(
                y=sub[metric],
                name=short_reg,
                marker=dict(color=color, size=4.8, opacity=0.84),
                line=dict(color=color, width=1.9),
                fillcolor=tb["box_fill"],
                boxpoints="all",
                jitter=0.32,
                pointpos=0,
                text=sub["province"] + " (" + sub["year"].astype(str) + ")",
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    f"{m_info['short']}: <b>%{{y:{m_info['fmt']}}}{m_info['unit']}</b>"
                    "<extra></extra>"
                ),
            )
        )

    if metric == "stunting_pct":
        fig.add_hline(
            y=BENCHMARKS["stunting_rpjmn_target"],
            line_dash="dash",
            line_color=t["emerald"],
            line_width=1.5,
            annotation_text=" Target RPJMN 14% ",
            annotation_position="bottom left",
            annotation_font=dict(size=12, family="IBM Plex Mono, monospace", color=t["emerald"]),
            annotation_bgcolor=t["surface_solid"],
        )
    elif metric == "bor_pct":
        fig.add_hrect(
            y0=BENCHMARKS["bor_ideal_min"],
            y1=BENCHMARKS["bor_ideal_max"],
            fillcolor=tb["bor_band"],
            line_width=0,
            annotation_text=" Ideal Kemenkes 60–85% ",
            annotation_position="top left",
            annotation_font=dict(size=12, family="IBM Plex Mono, monospace", color=t["teal"]),
            annotation_bgcolor=t["surface_solid"],
        )
    elif metric == "doctor_ratio_per_1k":
        fig.add_hline(
            y=BENCHMARKS["doctor_who_standard"],
            line_dash="dash",
            line_color=t["emerald"],
            line_width=1.5,
            annotation_text=" Standar WHO 1,00 ",
            annotation_position="top right",
            annotation_font=dict(size=12, family="IBM Plex Mono, monospace", color=t["emerald"]),
            annotation_bgcolor=t["surface_solid"],
        )

    apply_clinical_layout(
        fig,
        height=340,
        theme_mode=theme_mode,
        showlegend=False,
        margin=dict(l=50, r=16, t=18, b=48),
        xaxis=dict(tickangle=0),
        yaxis=dict(title=m_info["label"]),
    )

    top_r = regions_sorted[0]
    bot_r = regions_sorted[-1]
    fmt = m_info["fmt"]
    unit = m_info["unit"]
    top_med = float(medians[top_r])
    bot_med = float(medians[bot_r])
    iqr_top = float(
        hdf[hdf["region"] == top_r][metric].quantile(0.75)
        - hdf[hdf["region"] == top_r][metric].quantile(0.25)
    )

    title = (
        f"Sebaran {m_info['short']}: median {top_r} ({top_med:{fmt}}{unit}) vs "
        f"{bot_r} ({bot_med:{fmt}}{unit})"
    )
    summary = (
        f"Box plot beserta titik observasi menyingkap lebar dispersi intra-kawasan maupun antar-kawasan. "
        f"Kawasan {top_r} mencatat median {top_med:{fmt}}{unit} (IQR {iqr_top:{fmt}}{unit}), menegaskan perlunya penargetan provinsi outlier."
    )

    return {
        "id": "distribution_box",
        "question_tag": "Q2 · Distribusi Kawasan",
        "chart_type": "Box Plot",
        "insight_title": title,
        "summary": summary,
        "figure": _to_json_dict(fig),
    }


def build_correlation_scatter(
    hdf: pd.DataFrame,
    focus_province: str = "ALL",
    theme_mode: str = "dark",
) -> dict[str, Any]:
    """Chart 6: Multivariate Bubble Scatter + OLS Trendline (Doctor Ratio vs Stunting)."""
    tb = get_theme_bundle(theme_mode)
    t = tb["tokens"]
    reg_colors = tb["region_colors"]
    latest_yr = int(hdf["year"].max())
    snap = hdf[hdf["year"] == latest_yr].copy()

    fig = go.Figure()

    for reg in [r for r in REGION_ORDER if r in set(snap["region"].unique())]:
        sub = snap[snap["region"] == reg]
        fig.add_trace(
            go.Scatter(
                x=sub["doctor_ratio_per_1k"],
                y=sub["stunting_pct"],
                mode="markers",
                name=reg,
                text=sub["province"],
                customdata=np.stack(
                    [sub["hospitals_count"], sub["bor_pct"], sub["life_expectancy_yrs"]],
                    axis=-1,
                ),
                marker=dict(
                    size=np.clip(np.sqrt(sub["hospitals_count"].to_numpy()) * 1.45, 8.0, 25.0),
                    color=reg_colors.get(reg, t["teal"]),
                    symbol=REGION_SYMBOLS.get(reg, "circle"),
                    opacity=0.88,
                    line=dict(color=t["surface_solid"], width=1.2),
                ),
                hovertemplate=(
                    "<b>%{text}</b> · " + reg + "<br>"
                    "Rasio Dokter: <b>%{x:.2f}</b> / 1.000 pddk<br>"
                    "Stunting: <b>%{y:.1f}%</b><br>"
                    "RS: %{customdata[0]} · BOR: %{customdata[1]:.1f}% · UHH: %{customdata[2]:.2f} thn"
                    "<extra></extra>"
                ),
            )
        )

    r_val = 0.0
    if len(snap) >= 3 and snap["doctor_ratio_per_1k"].nunique() > 1:
        x_arr = snap["doctor_ratio_per_1k"].to_numpy(dtype=float)
        y_arr = snap["stunting_pct"].to_numpy(dtype=float)
        r_val = float(np.corrcoef(x_arr, y_arr)[0, 1])
        slope, intercept = np.polyfit(x_arr, y_arr, 1)
        x_line = np.linspace(float(x_arr.min()), float(x_arr.max()), 40)
        y_line = slope * x_line + intercept

        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name=f"OLS (r = {r_val:.2f})",
                line=dict(color=t["ink_primary"], width=1.8, dash="dash"),
                hoverinfo="skip",
            )
        )

    fig.add_vline(
        x=BENCHMARKS["doctor_who_standard"],
        line_dash="dot",
        line_color=t["emerald"],
        line_width=1.5,
        annotation_text=" Standar WHO 1,00 ",
        annotation_position="top right",
        annotation_xshift=6,
        annotation_font=dict(size=12, family="IBM Plex Mono, monospace", color=t["emerald"]),
        annotation_bgcolor=t["surface_solid"],
    )
    fig.add_hline(
        y=BENCHMARKS["stunting_rpjmn_target"],
        line_dash="dot",
        line_color=t["ochre"],
        line_width=1.3,
        annotation_text=" RPJMN 14% ",
        annotation_position="bottom left",
        annotation_yshift=-4,
        annotation_font=dict(size=12, family="IBM Plex Mono, monospace", color=t["ochre"]),
        annotation_bgcolor=t["surface_solid"],
    )

    if focus_province != "ALL" and focus_province in set(snap["province"]):
        pf = snap[snap["province"] == focus_province].iloc[0]
        fig.add_annotation(
            x=pf["doctor_ratio_per_1k"],
            y=pf["stunting_pct"],
            text=f"  {focus_province}",
            showarrow=True,
            arrowhead=2,
            arrowsize=0.9,
            arrowcolor=t["accent"],
            font=dict(size=12, family="Plus Jakarta Sans, sans-serif", color=t["ink_primary"]),
            bgcolor=t["surface_solid"],
            bordercolor=t["accent"],
            borderwidth=1,
        )

    apply_clinical_layout(
        fig,
        height=340,
        theme_mode=theme_mode,
        margin=dict(l=50, r=18, t=54, b=48),
        legend=dict(itemsizing="constant"),
        xaxis=dict(title="Rasio Dokter per 1.000 Penduduk"),
        yaxis=dict(title="Prevalensi Stunting (%)"),
    )

    below_who = int((snap["doctor_ratio_per_1k"] < 1.0).sum())
    total_prov = int(len(snap))
    strength = "kuat" if abs(r_val) >= 0.6 else ("moderat" if abs(r_val) >= 0.35 else "lemah")

    risk_df = snap.sort_values(["stunting_pct", "doctor_ratio_per_1k"], ascending=[False, True]).head(3)
    risk_names = ", ".join(risk_df["province"].tolist())

    title = (
        f"Korelasi negatif {strength} (r = {r_val:.2f}): {below_who} dari {total_prov} provinsi ({latest_yr}) "
        f"di bawah standar WHO 1,00 dokter"
    )
    summary = (
        f"Ukuran gelembung menandai jumlah RS, bentuk dan warna menandai kawasan. "
        f"Pada cakupan aktif ({total_prov} provinsi), beban stunting tertinggi dengan dokter terbatas tercatat di {risk_names}."
    )

    return {
        "id": "correlation_scatter",
        "question_tag": "Q3 · Korelasi SDM",
        "chart_type": "Scatter + OLS",
        "insight_title": title,
        "summary": summary,
        "stats": {
            "pearson_r": round(r_val, 3),
            "below_who_count": below_who,
            "total_provinces": total_prov,
        },
        "figure": _to_json_dict(fig),
    }


def build_provincial_table(hdf: pd.DataFrame) -> list[dict[str, Any]]:
    """Menyusun data tabel ledger aksesibel & sortable untuk tahun terbaru terfilter."""
    if hdf.empty:
        return []
    latest_yr = int(hdf["year"].max())
    snap = hdf[hdf["year"] == latest_yr].sort_values("stunting_pct", ascending=False)
    rows = []
    for _, r in snap.iterrows():
        rows.append(
            {
                "province_code": r["province_code"],
                "province": r["province"],
                "region": r["region"],
                "year": int(r["year"]),
                "population_million": round(float(r["population_million"]), 2),
                "stunting_pct": round(float(r["stunting_pct"]), 1),
                "stunting_tier": r["stunting_tier"],
                "bor_pct": round(float(r["bor_pct"]), 1),
                "bor_status": r["bor_status"],
                "doctor_ratio_per_1k": round(float(r["doctor_ratio_per_1k"]), 2),
                "bed_ratio_per_1k": round(float(r["bed_ratio_per_1k"]), 2),
                "hospitals_count": int(r["hospitals_count"]),
                "puskesmas_count": int(r["puskesmas_count"]),
                "life_expectancy_yrs": round(float(r["life_expectancy_yrs"]), 2),
                "jkn_coverage_pct": round(float(r["jkn_coverage_pct"]), 1),
            }
        )
    return rows


def build_dashboard_payload(
    hdf: pd.DataFrame,
    ddf: pd.DataFrame,
    metric: str = "stunting_pct",
    focus_province: str = "ALL",
    include_geojson: bool = True,
    theme_mode: str = "dark",
) -> dict[str, Any]:
    """Menyusun paket payload JSON lengkap untuk seluruh antarmuka."""
    if hdf.empty:
        return {
            "empty": True,
            "message": "Tidak ada data provinsi yang sesuai dengan kombinasi filter saat ini.",
            "kpis": {"empty": True, "cards": [], "headline_html": "", "ranking": [], "spotlight": None},
            "charts": {},
            "table": [],
        }

    if metric not in METRIC_CATALOG:
        metric = "stunting_pct"

    return {
        "empty": False,
        "active_metric": metric,
        "active_metric_meta": {
            "label": METRIC_CATALOG[metric]["label"],
            "short": METRIC_CATALOG[metric]["short"],
            "unit": METRIC_CATALOG[metric]["unit"],
            "benchmark_label": METRIC_CATALOG[metric]["benchmark_label"],
        },
        "kpis": build_kpis(hdf, focus_province=focus_province, metric=metric),
        "charts": {
            "trend": build_trend_chart(hdf, focus_province=focus_province, theme_mode=theme_mode),
            "geo": build_geospatial_map(
                hdf,
                metric=metric,
                focus_province=focus_province,
                include_geojson=include_geojson,
                theme_mode=theme_mode,
            ),
            "workforce": build_workforce_bar(hdf, theme_mode=theme_mode),
            "disease": build_disease_heatmap(ddf, theme_mode=theme_mode),
            "distribution": build_distribution_boxplot(hdf, metric=metric, theme_mode=theme_mode),
            "correlation": build_correlation_scatter(hdf, focus_province=focus_province, theme_mode=theme_mode),
        },
        "table": build_provincial_table(hdf),
    }
