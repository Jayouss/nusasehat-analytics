# Struktur Web — NusaSehat Analytics

Dokumentasi lengkap seluruh struktur direktori, arsitektur backend, arsitektur frontend, mesin peta 3D WebGL, skema data, pengujian, dan konfigurasi deploy **NusaSehat Analytics**.

- **URL Produksi Utama (Peta 3D WebGL):** https://nusasehat-analytics.vercel.app
- **URL Mode Ringan (Peta 2D Plotly):** https://nusasehat-analytics.vercel.app/2d
- **Repositori GitHub:** https://github.com/Jayouss/nusasehat-analytics
- **Tumpukan Utama:** Python 3, Flask, Pandas, NumPy, Plotly Python, Three.js (`0.170.0`), SQLite + Apache Parquet, BAKOSURTANAL GeoJSON, Vercel Python Runtime.

---

## 1. Pohon Direktori Proyek

```text
nusasehat-dashboard/
├── app.py                              # Entry point Flask, routing halaman & REST API
├── data_store.py                       # Lapisan akses data (Parquet/SQLite) + @lru_cache + GeoJSON
├── charts.py                           # Pabrik KPI, 6 visualisasi Plotly, narasi & tabel 34 provinsi
├── theme.py                            # Token desain Dual Mode (Gelap & Terang), skala warna & template Plotly
├── struktur.md                         # Dokumentasi struktur web ini
├── README.md                           # Panduan ringkas proyek & cara menjalankan lokal
├── PRODUCT.md                          # Ringkasan tujuan produk & cakupan fitur
├── DESIGN.md                           # Pedoman sistem visual & aturan kontras
├── requirements.txt                    # Dependensi runtime Python (Flask, gunicorn, pandas, numpy, plotly)
├── vercel.json                         # Konfigurasi build & routing Vercel (@vercel/python)
├── Procfile                            # Perintah server produksi Gunicorn (alternatif PaaS)
├── .gitignore                          # Pengecualian berkas lokal/cache/zip dari Git
├── .vercelignore                       # Pengecualian berkas non-runtime agar bundle Vercel tetap ramping
│
├── templates/
│   └── index.html                      # Template Jinja2 tunggal (Act I Spatial HUD + Act II Analytics Deck)
│
├── static/
│   ├── css/
│   │   └── atlas.css                   # Stylesheet tunggal berbasis token CSS, Dual Mode & responsif
│   ├── js/
│   │   ├── dashboard.js                # Controller state, URL sync, fetch API, Plotly, tabel & jembatan 3D
│   │   └── archipelago3d.js            # Engine Three.js WebGL single-pass (peta satelit 3D 34 provinsi)
│   └── textures/
│       ├── indo_satellite.webp         # Citra satelit 2K ESRI World Imagery + batimetri (224 KB)
│       ├── indo_relief.webp            # Normal map tangen + elevasi SRTM/GEBCO 2K (357 KB)
│       └── indo_night.webp             # Tekstur lampu kota malam NASA Black Marble 1K (18 KB)
│
├── data/
│   ├── nusasehat.db                    # Basis data SQLite terindeks (runtime utama di Vercel, 266 KB)
│   ├── indonesia_provinces.geojson     # Poligon batas 34 provinsi BAKOSURTANAL/BIG (258 KB)
│   ├── indonesia_health_2019_2024.parquet   # Dataset indikator kesehatan format kolumnar (26 KB)
│   ├── indonesia_health_2019_2024.csv       # Salinan CSV indikator kesehatan (204 baris)
│   ├── disease_prevalence_2019_2024.parquet # Dataset 6 penyakit format kolumnar (11 KB)
│   └── disease_prevalence_2019_2024.csv     # Salinan CSV 6 penyakit prioritas (1.224 baris)
│
├── scripts/
│   ├── build_dataset.py                # Generator dataset semi-sintetis terkalibrasi (Parquet + CSV + SQLite)
│   ├── prepare_geojson.py              # Pembersihan & penyederhanaan poligon GeoJSON 34 provinsi
│   ├── generate_report_docx.py         # Generator laporan teknis Word (.docx) + audit anti-klise otomatis
│   └── verify_and_capture.py           # Skrip verifikasi antarmuka & tangkapan layar otomatis
│
├── report/
│   ├── Laporan_Teknis_NusaSehat_Analytics.docx  # Laporan teknis akhir format Microsoft Word
│   └── assets/                         # 7 tangkapan layar terbaru (3D Dark/Light, Fokus, 3 Band Act II, Mobile)
│
├── design-system/
│   └── nusasehat-analytics/
│       └── MASTER.md                   # Catatan acuan token sistem desain
│
└── tests/
    └── test_app.py                     # 6 pengujian regresi endpoint Flask, tema, GeoJSON & ekspor CSV
```

---

## 2. Arsitektur Backend (Python / Flask)

### 2.1 `app.py` — Router HTTP & REST API

`app.py` menginisialisasi instance `Flask` (`JSON_SORT_KEYS = False`) dan mengekspos 7 endpoint publik tanpa autentikasi:

| Method & Route | Fungsi Handler | Fungsi & Respon |
| --- | --- | --- |
| `GET /` | `index()` | Merender `templates/index.html` dengan `preview_3d=True` (Peta Satelit 3D WebGL sebagai tampilan utama). |
| `GET /2d` | `index_2d()` | Merender `templates/index.html` dengan `preview_3d=False` (Peta Koroplet 2D Plotly ringan tanpa WebGL). |
| `GET /preview-3d` | `preview_3d()` | Alias untuk tampilan 3D (`preview_3d=True`) agar tautan lama tetap berjalan. |
| `GET /api/dashboard` | `api_dashboard()` | Mengembalikan JSON terfilter berisi `kpis`, 6 objek grafik Plotly (`charts`), narasi dinamis, `table` (maks. 34 baris), `theme`, dan `filters`. |
| `GET /api/geojson` | `api_geojson()` | Mengembalikan `data/indonesia_provinces.geojson` dengan header `Cache-Control: public, max-age=86400`. |
| `GET /api/export.csv` | `api_export_csv()` | Mengalirkan file CSV (`nusasehat_kesehatan_{awal}_{akhir}.csv`) sesuai filter aktif termasuk provinsi sorotan. |
| `GET /health` | `health()` | Pemeriksaan status layanan (`status: "ok"`), jumlah baris dataset, tipe storage, dan statistik hit/miss `@lru_cache`. |

**Parameter Query yang Divalidasi `_parse_filter_params()`:**
- `year_start` & `year_end` (`int`, dikunci pada `2019..2024`, otomatis ditukar jika terbalik).
- `regions` (daftar kawasan dipisah koma atau `ALL`; divalidasi terhadap 6 kawasan resmi).
- `province` (nama provinsi valid atau `ALL`).
- `metric` (`stunting_pct`, `bor_pct`, `doctor_ratio_per_1k`, `life_expectancy_yrs`, `bed_ratio_per_1k`).
- `disease_category` (`ALL`, `Penyakit Tidak Menular (PTM)`, `Penyakit Menular (PM)`).
- `geo_cached` (`1` meniadakan penyematan GeoJSON di payload `/api/dashboard`, memangkas ukuran payload dari ~315 KB menjadi ~57 KB).
- `theme` (`dark` atau `light`, dinormalisasi lewat `normalize_theme()`).

---

### 2.2 `data_store.py` — Penyimpanan Data & Cache Memori

| Fungsi | Peran |
| --- | --- |
| `load_health_dataframe()` | Memuat tabel `health_indicators` (`204` baris) dari Parquet jika `pyarrow` tersedia, atau otomatis jatuh ke SQLite `data/nusasehat.db` (mode produksi Vercel). Di-cache permanen lewat `@lru_cache(maxsize=1)`. |
| `load_disease_dataframe()` | Memuat tabel `disease_prevalence` (`1.224` baris) dengan fallback Parquet → SQLite yang sama dan `@lru_cache(maxsize=1)`. |
| `load_indonesia_geojson()` | Membaca `data/indonesia_provinces.geojson` sekali ke memori (`@lru_cache(maxsize=1)`). |
| `get_filter_metadata()` | Menyediakan daftar tahun, 6 kawasan (`REGION_ORDER`), 34 provinsi terkelompok per kawasan (`provinces_by_region`), peta `province_region_map`, dan kategori penyakit. |
| `filter_datasets(...)` | Menyaring kedua dataframe berdasarkan rentang tahun, kawasan, dan kategori penyakit; hasil disimpan pada `@lru_cache(maxsize=256)`. |
| `cache_stats()` | Mengembalikan metrik `hits`, `misses`, dan `currsize` dari `filter_datasets` untuk endpoint `/health`. |

---

### 2.3 `charts.py` — Pabrik KPI, 6 Visualisasi Plotly & Narasi Dinamis

Seluruh angka agregasi dihitung lewat `_weighted_mean()` (stunting, dokter, tempat tidur, UHH, JKN ditimbang populasi; BOR ditimbang jumlah RS).

| Fungsi Builder | Keluaran & Logika Analitik |
| --- | --- |
| `build_kpis()` | Menghasilkan 4 kartu KPI teratas (kartu ke-4 dinamis berganti antara `Harapan Hidup` dan `Tempat Tidur/1.000`), panel `ranking` (4 ekstrem atas + 3 pembanding bawah), dan objek `spotlight` saat 1 provinsi dipilih. |
| `build_geospatial_map()` | Membangun peta koroplet 34 provinsi (untuk mode `/2d`) + lingkaran centroid proporsional penduduk, judul satu baris tanpa `vs` (`Stunting 2024: Nasional 19.9%` atau `Stunting 2024: Kalteng 21.8%`), skala warna P95 untuk metrik kapasitas, serta koordinat `focus_callout`. |
| `build_trend_chart()` | Grafik garis sumbu ganda 2019–2024: Stunting (%) terhadap garis target RPJMN 14% dan BOR RS (%) terhadap pita ideal Kemenkes 60–85%. |
| `build_distribution_boxplot()` | Box plot + titik jitter seluruh observasi antar 6 kawasan untuk membaca median, rentang antarkuartil (IQR), dan outlier. |
| `build_correlation_scatter()` | Diagram pencar gelembung (ukuran = jumlah RS, bentuk/warna = kawasan) rasio dokter vs stunting + garis regresi OLS (`np.polyfit`), koefisien Pearson `r`, serta garis ambang WHO `1,00` dokter/1.000. |
| `build_workforce_bar()` | Grafik batang bertumpuk horizontal 4 profesi (Dokter Umum, Dokter Spesialis, Perawat, Bidan per 10.000 penduduk) per kawasan. |
| `build_disease_heatmap()` | Matriks 6 penyakit × 6 kawasan dengan normalisasi warna per baris (0–100) agar perbedaan satuan (`%`, `/1.000`, `/10.000`) tetap sebanding, serta angka aktual tercetak langsung pada sel. |
| `build_provincial_table()` | Menyusun daftar baris tabel 34 provinsi untuk tahun terbaru terfilter. |
| `build_dashboard_payload()` | Menggabungkan seluruh hasil di atas menjadi satu kamus JSON siap kirim. |

---

### 2.4 `theme.py` — Sistem Token Dual Mode & Katalog Metrik

- **`DARK_TOKENS` & `LIGHT_TOKENS`**: Mendefinisikan warna permukaan (`surface`, `surface_strong`, `surface_well`), border, tinta (`ink_primary`, `ink_secondary`, `ink_muted`, `ink_on_accent`), aksen mineral teal (`#1F6E5D` / `#47B59B`), serta warna semantik (`crimson`, `terracotta`, `emerald`, `cerulean`).
- **`METRIC_CATALOG`**: Metadata 5 metrik utama (label, short label, satuan, format angka, arah kebaikan `lower_is_better`, dan ambang `benchmark`).
- **`css_variables()`**: Menghasilkan blok `<style>` berisi variabel CSS `:root` (mode gelap) dan `html[data-theme="light"]` (mode terang) langsung ke `templates/index.html`.
- **`apply_clinical_layout()`**: Menyeragamkan font (`Plus Jakarta Sans` & `IBM Plex Mono`), gridline, margin, dan gaya hoverlabel pada seluruh figur Plotly sesuai tema aktif.

---

## 3. Arsitektur Frontend

### 3.1 `templates/index.html` — Tata Letak Dua Babak

1. **Inisialisasi Anti-FOUC (`<head>`):** Skrip sinkron membaca parameter `?theme=` atau `localStorage("ns_theme")` dan menyetel `document.documentElement.dataset.theme` sebelum CSS dimuat agar tidak terjadi kedipan tema.
2. **Muatan 3D Kondisional (`{% if preview_3d %}`):** Hanya menyisipkan `<script type="importmap">` (Three.js `0.170.0` via jsDelivr), `window.NUSASEHAT_3D_PREVIEW = true`, dan modul `static/js/archipelago3d.js` saat membuka `/` atau `/preview-3d`. Pada `/2d`, modul 3D tidak dimuat sama sekali.
3. **Act I — Panggung Peta Penuh Layar (`#section-geospatial`, `100vw × 100dvh`):**
   - Kanvas peta penuh layar (`#chart-geo`) yang diisi WebGL 3D (di `/`) atau Plotly Choropleth (di `/2d`).
   - **HUD 1 (Kiri Atas):** Identitas merek, switch tema Gelap/Terang, judul dinamis 1 baris (`#title-geo`), dan telemetri jumlah RS/Puskesmas.
   - **HUD 2 (Kanan Atas):** 4 kartu KPI interaktif (`#kpi-grid`) yang dapat diklik untuk langsung mengganti lapisan metrik peta, diikuti panel `#spotlight-bar` saat provinsi disorot.
   - **HUD 3 (Tepi Kiri):** Rel filter 6 kawasan (`#region-chips`).
   - **HUD Kiri Bawah (Khusus Mode 3D):** Legenda elevasi + bar kontrol kamera (`3D`, `Atas`, `Sinema`, `Geser`, `Orbit`, `+`, `−`, dan tautan `2D` ke `/2d`).
   - **HUD 4 (Kanan Bawah):** Ringkasan singkat metrik, tombol `Peta 3D` (khusus `/2d`), `Atur Ulang`, dan tombol lompat `5 Grafik & Tabel`.
   - **Bottom Glass Dock:** Switcher 5 metrik (dengan indikator pil meluncur `#metric-pill-bg`), pemilih rentang tahun (`#year-start`–`#year-end`), dropdown 34 provinsi terkelompok kawasan (`#province-select`), dan tombol unduh `CSV`.
4. **Act II — Dek Analitik (`#analytics-deck`):**
   - **Band 1:** Tren Sumbu Ganda Stunting & BOR + Panel Peringkat Provinsi Ekstrem (klik baris untuk menyorot provinsi).
   - **Band 2:** Box Plot Sebaran Kawasan + Scatter Plot Korelasi Dokter vs Stunting.
   - **Band 3:** Batang Bertumpuk 4 Profesi SDM + Heatmap 6 Penyakit (dengan filter inline kategori PTM/PM `#disease-cat-select`).
   - **Band 4:** Tabel 34 Provinsi dengan pencarian cepat (`#table-search`) dan pengurutan tiap kolom (`data-sort`).
   - **Footer:** Sitasi sumber resmi dan ringkasan transparan metodologi serta glosarium istilah (`BOR`, `UHH`, `RPJMN`, `pp`, `PTM/PM`).

---

### 3.2 `static/css/atlas.css` — Aturan Styling & Responsivitas

- **Berbasis Token Penuh:** Seluruh warna merujuk `var(--ns-*)` dari `theme.py` tanpa gradien CSS dekoratif.
- **Keterbacaan & Kontras:** Teks di atas elemen berlatar gelap/berwarna selalu memakai warna terang (`#FFFFFF` / `var(--ns-ink-on-accent)`); tinta gelap hanya digunakan pada permukaan terang.
- **Responsif 3 Breakpoint:** Desktop penuh (`>1200px`), tablet (`<=1200px` / `<=960px`), dan ponsel (`<=680px` — HUD mengambang beralih menjadi tumpukan kartu vertikal bebas horizontal overflow).
- **Aksesibilitas:** Menyertakan `.skip-link`, fokus keyboard terlihat (`:focus-visible`), `aria-live="polite"`, dan penyesuaian `@media (prefers-reduced-motion: reduce)`.

---

### 3.3 `static/js/dashboard.js` — Controller Interaksi Klien

- Mengelola objek `state` pusat (`year_start`, `year_end`, `regions`, `province`, `metric`, `disease_category`, `theme`, `tableRows`, `sortKey`, `sortDir`, `searchQuery`).
- **Sinkronisasi URL (`syncUrl` & `readStateFromUrl`):** Setiap perubahan filter memperbarui query string tanpa memuat ulang halaman.
- **Manajemen Jaringan:** Memuat `/api/geojson` sekali (`ensureGeoJson()`), lalu memanggil `/api/dashboard?...&geo_cached=1` dengan `AbortController` agar respon lama tidak menimpa filter terbaru.
- **Jembatan 2D & 3D:** Saat `IS_3D_PREVIEW === true`, grafik `geo` dialihkan ke `sync3DMap()` (`window.NusaSehat3D.update(...)`), sedangkan 5 grafik Act II dirender lewat `Plotly.react()`.
- **Interaksi Silang:** Klik provinsi pada peta 3D/2D, daftar ranking, atau baris tabel memanggil `toggleProvinceFocus()` yang menyinkronkan dropdown provinsi, kartu KPI, spotlight, dan zoom kamera 3D.

---

### 3.4 `static/js/archipelago3d.js` — Engine Peta Satelit 3D WebGL

Kelas `Archipelago3D` diekspos ke `window.NusaSehat3D` dan memancarkan event `nusasehat3d:ready`:

- **Pipeline Render:** `WebGLRenderer` single-pass dengan native MSAA (`antialias: true`), `ACESFilmicToneMapping`, dan `SRGBColorSpace` tanpa pass bloom/post-processing agar laju frame stabil di GPU terintegrasi.
- **Aset Tekstur Lokal (`static/textures/`, total 599 KB):**
  - `indo_satellite.webp` (`2048×1024`): citra daratan & batimetri laut Indonesia.
  - `indo_relief.webp` (`2048×1024`): peta normal tangen + elevasi SRTM/GEBCO untuk pencahayaan gunung dan palung laut.
  - `indo_night.webp` (`1024×512`): pendar lampu kota pada Mode Gelap.
- **Geometri 34 Provinsi:** Poligon GeoJSON diproyeksikan ke bidang dunia (`projectLonLat`) dan diekstrusi dengan `THREE.ExtrudeGeometry`. Tinggi ekstrusi dan warna permukaan diinterpolasi halus (`lerp`) mengikuti metrik aktif, disertai garis batas tepi atas (`LineSegments`).
- **4 Shader GLSL Kustom:** Sky dome atmosfer, permukaan bumi satelit bergelombang halus (`earthMat`), permukaan atas provinsi yang memadukan citra satelit + warna koroplet + relief + lampu malam (`topMat`), serta dinding samping ekstrusi (`sideMat`).
- **Kontrol Kamera & Navigasi:**
  - Drag kiri default = **Geser (`pan`)** 1:1 mengikuti arah pandang kamera (`azimuth`), dibatasi ke wilayah kepulauan Indonesia.
  - Klik kanan drag / `Shift+drag` / tombol **Orbit** = memutar sudut `azimuth` dan `polar` 3D.
  - Preset sudut: `3D` (isometrik), `Atas` (top-down), `Sinema` (tur kamera 4 titik otomatis), tombol `+`/`−`, tombol panah keyboard, dan klik ganda lautan untuk reset.
  - Roda tetikus dibiarkan bebas menggulir halaman ke Act II tanpa dibajak kanvas 3D.
- **Penanda Interaktif:** Raycasting pointer untuk tooltip melayang (`#map3d-tooltip`) dan klik fokus provinsi; penanda ekstrem (`NTT` & `Bali` pada mode ringkasan) serta sonar beacon + pin fokus (`#map-focus-pin`) saat 1 provinsi dipilih — tanpa garis busur yang mengganggu pandangan.

---

## 4. Alur Data & Siklus Permintaan

```mermaid
flowchart LR
    U["Browser Pengguna"] -->|"GET / (3D) atau GET /2d"| F["Flask (app.py)"]
    F -->|"Render Jinja2 + CSS Tokens"| U
    U -->|"GET /api/geojson (1x, cache 24j)"| F
    U -->|"GET /api/dashboard?geo_cached=1"| F
    F --> D["data_store.py (@lru_cache)"]
    D -->|"Parquet / SQLite nusasehat.db"| D
    D --> C["charts.py (KPI + 6 Figur Plotly)"]
    C -->|"JSON ~57 KB"| U
    U -->|"Act I: Peta 3D"| T["archipelago3d.js (Three.js + WebP)"]
    U -->|"Act II: 5 Grafik & Tabel"| P["dashboard.js (Plotly.js + DOM)"]
```

---

## 5. Skema Data & Skrip Pendukung

### 5.1 Skema Tabel `health_indicators` (`204` baris = 34 provinsi × 6 tahun)

`province_code`, `province`, `region`, `year`, `latitude`, `longitude`, `population_million`, `stunting_pct`, `stunting_tier`, `bor_pct`, `bor_status`, `bed_ratio_per_1k`, `doctor_ratio_per_1k`, `gp_per_10k`, `specialist_per_10k`, `nurse_per_10k`, `midwife_per_10k`, `hospitals_count`, `puskesmas_count`, `life_expectancy_yrs`, `jkn_coverage_pct`, `data_provenance`.

### 5.2 Skema Tabel `disease_prevalence` (`1.224` baris = 34 provinsi × 6 tahun × 6 penyakit)

`province_code`, `province`, `region`, `year`, `disease`, `category`, `prevalence_value`, `unit`.

### 5.3 Peran Skrip pada `scripts/`

| Skrip | Tugas |
| --- | --- |
| `scripts/build_dataset.py` | Membangun ulang CSV, Parquet, dan `data/nusasehat.db` dari baseline publikasi SSGI/SKI/BPS + interpolasi 2020 + proyeksi 2024 + model 6 penyakit (`seed=202505`). |
| `scripts/prepare_geojson.py` | Memproses batas 34 provinsi BAKOSURTANAL ke `data/indonesia_provinces.geojson`. |
| `scripts/generate_report_docx.py` | Menghasilkan `report/Laporan_Teknis_NusaSehat_Analytics.docx` langsung dari angka basis data + tangkapan layar terbaru, lengkap dengan pemeriksaan otomatis anti-klise. |
| `scripts/verify_and_capture.py` | Menjalankan verifikasi halaman lewat Playwright dan menangkap cuplikan layar antarmuka. |

---

## 6. Pengujian & Konfigurasi Deploy

### 6.1 Pengujian (`tests/test_app.py`)

Enam pengujian otomatis dijalankan lewat `pytest tests/test_app.py -q`:
1. `test_public_homepage_http_200`: memverifikasi `GET /` (memuat `archipelago3d.js`), `GET /2d` (tanpa 3D), dan `GET /preview-3d`.
2. `test_health_endpoint_and_cache`: memastikan status `ok`, 34 provinsi, 204 baris kesehatan, dan 1.224 baris penyakit.
3. `test_dashboard_api_default_and_filtered`: memeriksa 4 KPI, 6 grafik, 34 baris default, dan penyaringan kawasan (`Sumatera` = 10 provinsi).
4. `test_export_csv`: memastikan unduhan CSV tahun 2024 menghasilkan 35 baris (1 header + 34 provinsi).
5. `test_geojson_endpoint_and_cached_dashboard`: memeriksa header cache 24 jam, 34 fitur GeoJSON, dan `geo_cached=1`.
6. `test_light_mode_theme_payload`: memastikan payload Mode Terang menerapkan warna peta terang (`#DDE8E3`) dan teks putih (`#FFFFFF`) pada sel heatmap.

### 6.2 Konfigurasi Deploy Vercel (`vercel.json` & `.vercelignore`)

- **`vercel.json`**: mengarahkan seluruh rute (`/(.*)`) ke fungsi Python serverless `app.py` memakai `@vercel/python`.
- **`.vercelignore`**: mengecualikan `report/`, `design-system/`, `tests/`, `scripts/`, `data/*.parquet`, `data/*.csv`, dokumentasi markdown, `.zip`, dan cache lokal sehingga Vercel hanya mengunggah kode aplikasi, template, aset statis (CSS, JS, 3 tekstur WebP), `data/nusasehat.db`, dan `data/indonesia_provinces.geojson`.

### 6.3 Perintah Operasional Ringkas

```bash
# 1. Jalankan secara lokal (port 5050)
pip install -r requirements.txt
python app.py

# 2. Jalankan pengujian otomatis
pytest tests/test_app.py -q

# 3. Bangun ulang laporan Word (.docx)
python scripts/generate_report_docx.py

# 4. Deploy ulang ke produksi Vercel
npx vercel --prod --yes
```
