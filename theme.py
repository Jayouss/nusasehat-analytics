"""
Modul Tema Kustom: NusaSehat Spatial Glass — Dual Mode (Dark & Light)
=====================================================================
Sumber kebenaran tunggal (single source of truth) untuk seluruh token visual
baik Mode Gelap (White-Ink Zinc-950) maupun Mode Terang (Mineral-Ink Alabaster):
  - Nol gradien (tanpa linear-gradient / radial-gradient / repeating-linear-gradient).
  - Nol font hitam di atas warna (teks di atas aksen memakai putih murni #FFFFFF;
    teks gelap hanya dipakai di atas permukaan putih/netral terang).
  - Nol font abu-abu di kedua mode:
      * Mode Gelap  : putih & tint sage-putih (#FFFFFF, #F2FBF8, #D6EFE8, #A8D8CA)
      * Mode Terang : tinta mineral-teal dalam (#07241E, #0E3830, #194F44, #236154)
  - Satu aksen UI tunggal Deep Mineral Sage (#2E7D6B gelap / #1F6E5D terang)
    dengan teks putih murni (#FFFFFF).
"""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import plotly.io as pio

TEMPLATE_NAME = "nusasehat_taste_glass"
LIGHT_TEMPLATE_NAME = "nusasehat_taste_glass_light"

DARK_TOKENS: dict[str, str] = {
    # Calibrated Zinc-950 Dark Neutral Base (Never Pure Black #000000)
    "canvas_bg": "#111215",
    "surface_solid": "#18191E",
    "surface_bg": "rgba(24, 25, 30, 0.78)",
    "surface_strong": "rgba(20, 21, 26, 0.90)",
    "surface_subtle": "rgba(32, 34, 40, 0.68)",
    "surface_control": "rgba(34, 36, 43, 0.84)",
    "surface_hover": "rgba(255, 255, 255, 0.10)",
    "surface_well": "rgba(17, 18, 21, 0.74)",
    "surface_btn": "rgba(39, 41, 49, 0.92)",
    "surface_row": "rgba(32, 34, 40, 0.48)",
    "surface_thead": "rgba(24, 25, 30, 0.94)",
    "water_bg": "#111215",
    "land_bg": "#1A1C21",
    "border_subtle": "#262B30",
    "border_faint": "#20242A",
    "border_strong": "#3A434B",
    "border_inset": "rgba(255, 255, 255, 0.08)",
    "shadow_elev": "rgba(8, 9, 12, 0.36)",
    # Zero-Gray White & Pale-Sage Ink Hierarchy (WCAG AAA on #18191E)
    "ink_primary": "#FFFFFF",
    "ink_label": "#F2FBF8",
    "ink_secondary": "#D6EFE8",
    "ink_muted": "#A8D8CA",
    "ink_on_accent": "#FFFFFF",
    "ink_on_white": "#111215",
    "export_hover_bg": "#FFFFFF",
    "export_hover_ink": "#111215",
    # Single Calibrated UI Accent + 4-Hue Harmonized Mineral Data Palette
    "accent": "#2E7D6B",
    "accent_soft": "rgba(46, 125, 107, 0.24)",
    "accent_border": "rgba(116, 200, 178, 0.44)",
    "accent_ink": "#A8E6D5",
    "crimson": "#C94A4A",
    "crimson_bright": "#F08080",
    "crimson_soft": "rgba(201, 74, 74, 0.22)",
    "crimson_border": "rgba(240, 128, 128, 0.44)",
    "crimson_ink": "#FFB3B3",
    "terracotta": "#C49341",
    "teal": "#5FB5CC",
    "teal_soft": "rgba(95, 181, 204, 0.20)",
    "teal_border": "rgba(142, 212, 230, 0.42)",
    "teal_ink": "#B5E6F2",
    "emerald": "#5EC4A6",
    "ochre": "#DFB05A",
    "ochre_soft": "rgba(223, 176, 90, 0.20)",
    "ochre_border": "rgba(235, 198, 130, 0.42)",
    "ochre_ink": "#F7DBA4",
    "slate_blue": "#5FB5CC",
    "plum": "#C49341",
    # Region dot colors (mapped cleanly to 4 harmonized mineral hues)
    "reg_sumatera": "#5EC4A6",
    "reg_jawa_bali": "#5FB5CC",
    "reg_kalimantan": "#3D9982",
    "reg_sulawesi": "#DFB05A",
    "reg_nusa_tenggara": "#F08080",
    "reg_maluku_papua": "#C49341",
    # Typography (Clean Geometric Sans + Tabular Mono)
    "font_sans": "'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    "font_mono": "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
}

LIGHT_TOKENS: dict[str, str] = {
    # Crisp Mineral-Mist Alabaster Light Base (Zero Muddy Gray, Zero Gradient)
    "canvas_bg": "#EFF5F2",
    "surface_solid": "#FFFFFF",
    "surface_bg": "rgba(255, 255, 255, 0.86)",
    "surface_strong": "rgba(255, 255, 255, 0.95)",
    "surface_subtle": "rgba(233, 242, 238, 0.82)",
    "surface_control": "rgba(233, 242, 238, 0.94)",
    "surface_hover": "rgba(31, 110, 93, 0.10)",
    "surface_well": "rgba(224, 236, 231, 0.88)",
    "surface_btn": "rgba(233, 242, 238, 0.96)",
    "surface_row": "rgba(239, 245, 242, 0.72)",
    "surface_thead": "rgba(233, 242, 238, 0.96)",
    "water_bg": "#EFF5F2",
    "land_bg": "#DDE8E3",
    "border_subtle": "#D5E2DC",
    "border_faint": "#E3ECE8",
    "border_strong": "#9BB5AB",
    "border_inset": "rgba(255, 255, 255, 0.88)",
    "shadow_elev": "rgba(11, 46, 39, 0.08)",
    # Zero-Gray Deep Mineral-Teal Ink Hierarchy (WCAG AAA on #FFFFFF / #EFF5F2)
    "ink_primary": "#07241E",
    "ink_label": "#0E3830",
    "ink_secondary": "#194F44",
    "ink_muted": "#236154",
    "ink_on_accent": "#FFFFFF",
    "ink_on_white": "#07241E",
    "export_hover_bg": "#1F6E5D",
    "export_hover_ink": "#FFFFFF",
    # Single Calibrated UI Accent + 4-Hue Harmonized Mineral Data Palette
    "accent": "#1F6E5D",
    "accent_soft": "rgba(31, 110, 93, 0.12)",
    "accent_border": "rgba(31, 110, 93, 0.38)",
    "accent_ink": "#145245",
    "crimson": "#B83232",
    "crimson_bright": "#B83232",
    "crimson_soft": "rgba(184, 50, 50, 0.10)",
    "crimson_border": "rgba(184, 50, 50, 0.34)",
    "crimson_ink": "#8F1F1F",
    "terracotta": "#A87114",
    "teal": "#156780",
    "teal_soft": "rgba(21, 103, 128, 0.11)",
    "teal_border": "rgba(21, 103, 128, 0.34)",
    "teal_ink": "#0E4D61",
    "emerald": "#156E56",
    "ochre": "#965F0A",
    "ochre_soft": "rgba(150, 95, 10, 0.11)",
    "ochre_border": "rgba(150, 95, 10, 0.34)",
    "ochre_ink": "#734806",
    "slate_blue": "#156780",
    "plum": "#A87114",
    # Region dot colors (mapped cleanly to 4 harmonized mineral hues)
    "reg_sumatera": "#156E56",
    "reg_jawa_bali": "#156780",
    "reg_kalimantan": "#2A7A68",
    "reg_sulawesi": "#965F0A",
    "reg_nusa_tenggara": "#B83232",
    "reg_maluku_papua": "#A87114",
    # Typography
    "font_sans": "'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    "font_mono": "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace",
}

# Backwards-compatible default export (Dark Mode)
TOKENS: dict[str, str] = DARK_TOKENS

REGION_COLORS: dict[str, str] = {
    "Sumatera": "#5EC4A6",
    "Jawa & Bali": "#5FB5CC",
    "Kalimantan": "#3D9982",
    "Sulawesi": "#DFB05A",
    "Nusa Tenggara": "#F08080",
    "Maluku & Papua": "#C49341",
}

LIGHT_REGION_COLORS: dict[str, str] = {
    "Sumatera": "#156E56",
    "Jawa & Bali": "#156780",
    "Kalimantan": "#2A7A68",
    "Sulawesi": "#965F0A",
    "Nusa Tenggara": "#B83232",
    "Maluku & Papua": "#A87114",
}

REGION_SYMBOLS: dict[str, str] = {
    "Sumatera": "circle",
    "Jawa & Bali": "diamond",
    "Kalimantan": "square",
    "Sulawesi": "triangle-up",
    "Nusa Tenggara": "star",
    "Maluku & Papua": "hexagon",
}

# Calibrated Editorial Choropleth Scales — Dark Mode
STUNTING_COLORSCALE: list[list[Any]] = [
    [0.00, "#2E7D6B"],
    [0.24, "#579C87"],
    [0.44, "#96B3A0"],
    [0.62, "#CB986E"],
    [0.82, "#C25B4E"],
    [1.00, "#9B2C32"],
]

CAPACITY_COLORSCALE: list[list[Any]] = [
    [0.00, "#232A31"],
    [0.25, "#2C4B57"],
    [0.55, "#3A7280"],
    [0.80, "#4E9F8B"],
    [1.00, "#8BC7B6"],
]

# Monotonic Warm-Slate -> Terracotta -> Crimson Heatmap (ZERO green; #FFFFFF text >= 4.6:1)
HEATMAP_COLORSCALE: list[list[Any]] = [
    [0.00, "#1C2128"],
    [0.28, "#332A2A"],
    [0.56, "#633D31"],
    [0.80, "#8E4537"],
    [1.00, "#A62B32"],
]

# Calibrated Editorial Choropleth Scales — Light Mode
LIGHT_STUNTING_COLORSCALE: list[list[Any]] = [
    [0.00, "#236F5E"],
    [0.24, "#4E9683"],
    [0.44, "#A7C4B6"],
    [0.62, "#DDA373"],
    [0.82, "#C95546"],
    [1.00, "#941F28"],
]

LIGHT_CAPACITY_COLORSCALE: list[list[Any]] = [
    [0.00, "#CDE2DC"],
    [0.25, "#8EC0B4"],
    [0.55, "#4E9787"],
    [0.80, "#257060"],
    [1.00, "#104A3F"],
]

# Monotonic Warm-Umber -> Terracotta -> Deep Crimson on Light Card (#FFFFFF text >= 6.8:1 on every stop!)
LIGHT_HEATMAP_COLORSCALE: list[list[Any]] = [
    [0.00, "#594A4A"],
    [0.28, "#73473F"],
    [0.56, "#914138"],
    [0.80, "#A82D32"],
    [1.00, "#851621"],
]

BENCHMARKS: dict[str, Any] = {
    "stunting_rpjmn_target": 14.0,
    "stunting_who_high": 20.0,
    "stunting_who_very_high": 30.0,
    "bor_ideal_min": 60.0,
    "bor_ideal_max": 85.0,
    "doctor_who_standard": 1.0,
    "bed_who_standard": 1.0,
}

METRIC_CATALOG: dict[str, dict[str, Any]] = {
    "stunting_pct": {
        "label": "Prevalensi Stunting Balita",
        "short": "Stunting",
        "unit": "%",
        "fmt": ".1f",
        "lower_is_better": True,
        "colorscale": STUNTING_COLORSCALE,
        "benchmark": 14.0,
        "benchmark_label": "Target RPJMN 14%",
    },
    "bor_pct": {
        "label": "Bed Occupancy Rate (BOR) RS",
        "short": "BOR RS",
        "unit": "%",
        "fmt": ".1f",
        "lower_is_better": False,
        "colorscale": CAPACITY_COLORSCALE,
        "benchmark": 60.0,
        "benchmark_label": "Ideal Kemenkes 60–85%",
    },
    "doctor_ratio_per_1k": {
        "label": "Rasio Dokter per 1.000 Penduduk",
        "short": "Dokter",
        "unit": "/1.000",
        "fmt": ".2f",
        "lower_is_better": False,
        "colorscale": CAPACITY_COLORSCALE,
        "benchmark": 1.0,
        "benchmark_label": "Standar WHO 1,00",
    },
    "life_expectancy_yrs": {
        "label": "Angka Harapan Hidup (UHH)",
        "short": "Harapan Hidup",
        "unit": " thn",
        "fmt": ".2f",
        "lower_is_better": False,
        "colorscale": CAPACITY_COLORSCALE,
        "benchmark": 72.0,
        "benchmark_label": "Rata-rata Nasional ~72 Thn",
    },
    "bed_ratio_per_1k": {
        "label": "Rasio Tempat Tidur per 1.000 Penduduk",
        "short": "Tempat Tidur",
        "unit": "/1.000",
        "fmt": ".2f",
        "lower_is_better": False,
        "colorscale": CAPACITY_COLORSCALE,
        "benchmark": 1.0,
        "benchmark_label": "Standar WHO 1,00",
    },
}


def normalize_theme(mode: str | None) -> str:
    return "light" if (mode or "").strip().lower() == "light" else "dark"


def get_theme_bundle(mode: str | None = "dark") -> dict[str, Any]:
    m = normalize_theme(mode)
    if m == "light":
        return {
            "mode": "light",
            "template_name": LIGHT_TEMPLATE_NAME,
            "tokens": LIGHT_TOKENS,
            "region_colors": LIGHT_REGION_COLORS,
            "stunting_colorscale": LIGHT_STUNTING_COLORSCALE,
            "capacity_colorscale": LIGHT_CAPACITY_COLORSCALE,
            "heatmap_colorscale": LIGHT_HEATMAP_COLORSCALE,
            "heatmap_text": "#FFFFFF",
            "geo_grid": "rgba(11, 56, 47, 0.08)",
            "geo_country": "rgba(11, 56, 47, 0.16)",
            "geo_coast": "rgba(11, 56, 47, 0.24)",
            "geo_eq_line": "rgba(11, 56, 47, 0.24)",
            "geo_poly_line": "#EFF5F2",
            "bubble_fill": "rgba(7, 36, 30, 0.10)",
            "bubble_line": "rgba(7, 36, 30, 0.52)",
            "focus_fill": "rgba(31, 110, 93, 0.24)",
            "focus_ring": "#07241E",
            "box_fill": "rgba(11, 56, 47, 0.06)",
            "bar_sep": "#FFFFFF",
            "bar_grid": "rgba(11, 56, 47, 0.10)",
            "bor_band": "rgba(21, 103, 128, 0.11)",
        }
    return {
        "mode": "dark",
        "template_name": TEMPLATE_NAME,
        "tokens": DARK_TOKENS,
        "region_colors": REGION_COLORS,
        "stunting_colorscale": STUNTING_COLORSCALE,
        "capacity_colorscale": CAPACITY_COLORSCALE,
        "heatmap_colorscale": HEATMAP_COLORSCALE,
        "heatmap_text": "#FFFFFF",
        "geo_grid": "rgba(244, 244, 245, 0.05)",
        "geo_country": "rgba(244, 244, 245, 0.12)",
        "geo_coast": "rgba(244, 244, 245, 0.18)",
        "geo_eq_line": "rgba(244, 244, 245, 0.16)",
        "geo_poly_line": "#111215",
        "bubble_fill": "rgba(244, 244, 245, 0.12)",
        "bubble_line": "rgba(244, 244, 245, 0.65)",
        "focus_fill": "rgba(78, 159, 139, 0.25)",
        "focus_ring": "#FFFFFF",
        "box_fill": "rgba(255, 255, 255, 0.06)",
        "bar_sep": "#18191E",
        "bar_grid": "rgba(255, 255, 255, 0.09)",
        "bor_band": "rgba(77, 143, 163, 0.12)",
    }


def _build_plotly_template(tokens: dict[str, str]) -> go.layout.Template:
    return go.layout.Template(
        layout=go.Layout(
            font=dict(
                family="Plus Jakarta Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif",
                size=12,
                color=tokens["ink_primary"],
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            colorway=[
                tokens["crimson"],
                tokens["teal"],
                tokens["slate_blue"],
                tokens["ochre"],
                tokens["emerald"],
                tokens["plum"],
            ],
            hovermode="closest",
            hoverlabel=dict(
                bgcolor=tokens["surface_solid"],
                bordercolor=tokens["border_strong"],
                font=dict(
                    family="Plus Jakarta Sans, sans-serif",
                    size=12,
                    color=tokens["ink_primary"],
                ),
                align="left",
            ),
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                showline=True,
                linecolor=tokens["border_strong"],
                linewidth=1,
                tickfont=dict(size=12, family="IBM Plex Mono, monospace", color=tokens["ink_secondary"]),
                title=dict(font=dict(size=12.5, color=tokens["ink_secondary"])),
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor=tokens["border_faint"],
                gridwidth=1,
                zeroline=False,
                showline=False,
                tickfont=dict(size=12, family="IBM Plex Mono, monospace", color=tokens["ink_secondary"]),
                title=dict(font=dict(size=12.5, color=tokens["ink_secondary"])),
            ),
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="left",
                x=0,
                bgcolor="rgba(0,0,0,0)",
                font=dict(size=12, color=tokens["ink_secondary"]),
            ),
            margin=dict(l=50, r=20, t=38, b=44),
        )
    )


def register_nusasehat_template() -> str:
    """Mendaftarkan template Plotly Mode Gelap & Mode Terang secara global."""
    pio.templates[TEMPLATE_NAME] = _build_plotly_template(DARK_TOKENS)
    pio.templates[LIGHT_TEMPLATE_NAME] = _build_plotly_template(LIGHT_TOKENS)
    pio.templates.default = TEMPLATE_NAME
    return TEMPLATE_NAME


def apply_clinical_layout(
    fig: go.Figure,
    height: int = 340,
    theme_mode: str = "dark",
    **overrides: Any,
) -> go.Figure:
    bundle = get_theme_bundle(theme_mode)
    base = dict(
        template=bundle["template_name"],
        height=height,
        autosize=True,
        dragmode=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    base.update(overrides)
    fig.update_layout(**base)
    return fig


def css_variables() -> str:
    lines = [":root {"]
    for key, val in DARK_TOKENS.items():
        css_key = key.replace("_", "-")
        lines.append(f"  --ns-{css_key}: {val};")
    lines.append("}")
    lines.append(':root[data-theme="light"] {')
    for key, val in LIGHT_TOKENS.items():
        css_key = key.replace("_", "-")
        lines.append(f"  --ns-{css_key}: {val};")
    lines.append("}")
    return "\n".join(lines)


register_nusasehat_template()
