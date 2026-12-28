# Design System: NusaSehat Spatial Glass (Dual Mode: Dark & Light)

## 1. Visual Theme & Atmosphere
A calm, high-agency spatial data instrument built around a full-bleed 34-province Indonesian choropleth canvas (`100vw × 100dvh`, BAKOSURTANAL boundaries) surrounded by flat frosted HUD lenses and a floating bottom control dock scoped strictly inside the hero stage. Supports instant **Dark Mode (default)** and **Light Mode** switching (`#theme-toggle`, `localStorage`, and `?theme=light|dark` URL parameter) across both CSS custom properties and all 6 Plotly charts. Zero decorative gradients, zero neon glows, zero gray fonts, zero dark text on colored accents, and zero pure black (`#000000`).

### Light Mode Surface & Ink Palette (`:root[data-theme="light"]`)
- **Mineral-Mist Ocean Canvas** (`#EFF5F2`) & **Cool Mineral Parchment Land** (`#DDE8E3`)
- **Pure White Surface** (`#FFFFFF`) & **Frosted White Glass** (`rgba(255, 255, 255, 0.86)` / `0.95`)
- **Zero-Gray Deep Mineral-Teal Ink Hierarchy:** `#07241E` (primary, `16.5:1`), `#0E3830` (label, `12.6:1`), `#194F44` (secondary, `9.2:1`), `#236154` (muted, `6.9:1`)
- **Deep Mineral Sage Accent** (`#1F6E5D`) paired strictly with pure white `#FFFFFF` ink (`5.9:1 WCAG AA+`)
- **Light Heatmap Scale:** Monotonic warm-umber → terracotta → deep crimson (`#594A4A` → `#73473F` → `#914138` → `#A82D32` → `#851621`) with `#FFFFFF` text on every cell (`≥ 6.8:1 WCAG AAA`)

- **Density:** 6 / 10 (Balanced spatial breathing room in hero; high-density tabular precision in below-fold analytical panels)
- **Variance:** 8 / 10 (Full-bleed spatial HUD hero paired with asymmetric two-act analytical deck below)
- **Motion:** 4 / 10 (Restrained tactile `1px` push states, subtle `120–150ms` opacity/color transitions, and graceful `prefers-reduced-motion` support)

## 2. Color Palette & Roles (Single Source of Truth: `theme.py`)
All UI surfaces use a single cool-neutral **Zinc** base with **zero gradients**, **zero gray ink**, and **one calibrated UI accent** (`#2E7D6B`):

- **Zinc-950 Canvas** (`#111215`) — Primary ocean viewport and page canvas (never `#000000`)
- **Zinc-900 Landmass** (`#1A1C21`) — Neighboring geographic landmass context
- **Solid Surface** (`#18191E`) — Below-fold analytical panels and reduced-transparency fallback
- **Frosted Charcoal Glass** (`rgba(24, 25, 30, 0.78)` + `blur(20px)`) — Scoped strictly to floating Hero HUD lenses (`≤ 9` backdrop-filter surfaces)
- **Dock Obsidian Glass** (`rgba(20, 21, 26, 0.90)` + `blur(24px)`) — Hero-scoped bottom-center control dock
- **Pure White Primary Ink** (`#FFFFFF`) — Headlines, KPI values, active controls, and text on colored accents (`WCAG AAA > 17:1` on `#18191E`)
- **Pale Mineral-Sage Label Ink** (`#F2FBF8`) — Control labels and emphasis text (`WCAG AAA`)
- **Pale Mineral-Sage Secondary Ink** (`#D6EFE8`) — Chart narratives, region labels, metadata (`WCAG AAA > 14:1`)
- **Pale Mineral-Sage Muted Ink** (`#A8D8CA`) — Axis captions, unit suffixes, secondary subtitles (`WCAG AAA ≥ 10:1` — zero gray fonts anywhere)
- **Deep Mineral Sage Accent** (`#2E7D6B`) — Singular UI accent paired strictly with pure white `#FFFFFF` ink (`4.95:1 WCAG AA`)
- **On-White Ink** (`#111215`) — Used exclusively on pure white (`#FFFFFF`) hover states (`.export-btn:hover`), never on colored surfaces

### Editorial Data Semantics & Scales
- **Stunting / Alert Crimson:** `#C94A4A` (choropleth/fill) & `#F08080` (text on dark surface)
- **Warm Clay:** `#D4865C` — Elevated moderate burden
- **Target Emerald:** `#5EC4A6` — RPJMN 14% target & WHO 1,00/1.000 attainment
- **Slate Teal:** `#5FB5CC` — Hospital BOR curve & 60–85% ideal Kemenkes occupancy band
- **Muted Ochre:** `#DFB05A` — Midwife workforce & secondary threshold markers
- **Monotonic Warm-Crimson Heatmap Scale:** `#1C2128` → `#332A2A` → `#633D31` → `#8E4537` → `#A62B32` (zero green encoding for disease burden, pure `#FFFFFF` values printed inside every cell)
- **Quantile P95 Choropleth Scaling:** Capacity metrics (`doctor_ratio_per_1k`, `bed_ratio_per_1k`, `bor_pct`, `life_expectancy_yrs`) cap `zmax` at P95 so extreme outliers (e.g. DKI Jakarta `2.40/1.000`) do not compress visual differentiation across the remaining 33 provinces

## 3. Typography Rules
- **Display & UI:** `Plus Jakarta Sans` (`700–800` headings, tight tracking `-0.026em`, zero `Inter`, zero serif headlines).
- **Body & Narratives:** `Plus Jakarta Sans` (`0.84rem`, line-height `1.58`, `max-width: 52ch` keeping rendered lines comfortably under 80 characters).
- **Tabular Telemetry & Axes:** `IBM Plex Mono` (`font-variant-numeric: tabular-nums`, functional floor `≥ 12px` in UI & Plotly charts).

## 4. Component & Spatial Principles
- **Zero-Collision Hero HUD Quadrants:**
  - Top-Left (`top: 20px; left: 24px`): Brand + Dynamic Insight Headline
  - Top-Right (`top: 20px; right: 24px`): 4 Clickable Horizontal KPI Capsules synchronized with the 5 map metrics
  - Below Top-Right KPIs (`top: 120px; right: 24px`; pins cleanly to `top: 16px` when scrolled into Act II): Province Spotlight lens (`Esc` to dismiss)
  - Left-Middle (`left: 24px; top: 52%`): Vertical 6-Region Filter Rail
  - Bottom-Right (`right: 24px; bottom: 84px`): Dynamic Narrative + `Atur Ulang (N)` & `5 Grafik & Tabel` jump
  - Bottom-Center (`position: absolute; bottom: 18px` inside `.hero-ocean-stage`): Floating Control Dock — never occludes Act II charts or table; scrolling into Act II surfaces a subtle `Peta & Filter` jump pill
- **Performance & Accessibility:**
  - `GET /api/geojson` cached with `Cache-Control: public, max-age=86400`; repeat filter requests use `geo_cached=1` (~56 KB vs 308 KB)
  - Valid WAI-ARIA landmarks, `role="group"` + `aria-pressed` on metric switcher, `<optgroup>` region grouping on province selector, `aria-sort` on sortable table headers, `<abbr>` definitions on clinical acronyms, and URL query state sync (`history.replaceState`)
  - `0` CSS gradients, `0` hard-coded hex literals in `atlas.css` and `dashboard.js`, `0` Impeccable detect warnings at both `1440×900` and `390×844`

## 5. Strictly Banned Anti-Patterns
- Zero `linear-gradient`, `radial-gradient`, or `repeating-linear-gradient` anywhere.
- Zero black/dark text on colored backgrounds (`#111215` permitted only on pure white `#FFFFFF`).
- Zero gray fonts (`#71717A`, `#9D9DA7`, `#A1A1AA`, `#B4B4BC`).
- Zero green color stops on disease burden heatmaps.
- Zero academic rubric badges (`Q1–Q4`) or chart-type pills (`Box Plot`, `Scatter + OLS`) in the live UI.
- Zero overlapping HUD lenses, stray Plotly modebars on the Hero map, or fixed docks blocking below-fold content.
