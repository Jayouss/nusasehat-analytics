# NusaSehat Analytics — Sistem Visualisasi Data Kesehatan Publik Indonesia (2019–2024)

**Proyek Kelompok — Mata Kuliah Visualisasi Data dan Informasi**  
**Sektor Industri:** Sektor 1 — Kesehatan (Prevalensi Stunting, BOR Rumah Sakit, Distribusi Tenaga Medis, dan Beban Penyakit 34 Provinsi)

> **Kelompok 8 & Akses Publik:**
> - **Anggota Kelompok:** Mohamad Rizal Rahmadi (`230660121114`), Muhamad Fazri Fadilah (`230660121131`), Adin Setia Mulya (`230660121143`), Dede Maulana Abdan Syakur (`230660121150`), Muslim Suryadiwangsa (`230660121163`)
> - **URL Domain Publik (Peta 3D WebGL · HTTP 200 OK):** https://nusasehat-analytics.vercel.app *(aktif tanpa login)*
> - **URL Alternatif (Peta 2D Plotly):** https://nusasehat-analytics.vercel.app/2d
> - **Repositori GitHub Publik:** https://github.com/Jayouss/nusasehat-analytics

---

## Ringkasan Proyek

**NusaSehat Analytics** adalah aplikasi web dashboard analitik interaktif berbasis **Python 3.10+ (Flask + Plotly Python)** dengan modul tema kustom (**NusaSehat Spatial Glass — White-Ink Calibrated Edition**) yang dirancang untuk menjawab empat pertanyaan analitis bisnis utama sektor kesehatan Indonesia pada periode **2019–2024** di seluruh **34 provinsi**:

1. **Q1 — Tren Temporal & Target Nasional:** Bagaimana lintasan penurunan prevalensi balita stunting dan dinamika *Bed Occupancy Rate* (BOR) rumah sakit 2019–2024 dibanding target RPJMN (14%) dan standar ideal Kemenkes (BOR 60–85%)?
2. **Q2 — Disparitas Geospasial Wilayah:** Provinsi dan kawasan mana (Sumatera, Jawa & Bali, Kalimantan, Sulawesi, Nusa Tenggara, Maluku & Papua) yang menghadapi beban stunting tertinggi serta ketimpangan kapasitas layanan kesehatan?
3. **Q3 — Distribusi Tenaga Medis & Korelasi Luaran:** Seberapa kuat korelasi rasio dokter per 1.000 penduduk (standar WHO: 1,00) terhadap prevalensi stunting, dan bagaimana komposisi dokter umum, spesialis, perawat, serta bidan antar kawasan?
4. **Q4 — Profil Beban Penyakit (PTM vs PM):** Bagaimana pola konsentrasi 6 penyakit prioritas (Hipertensi, Diabetes Melitus, ISPA, Diare Balita, TB Paru, dan DBD) lintas kawasan Indonesia?

---

## Fitur Utama & Pemenuhan Spesifikasi Teknis

| Aspek Spesifikasi | Implementasi pada NusaSehat Analytics |
|---|---|
| **Bahasa & Framework** | Python 3.10+ · Flask + Plotly Python (`app.py`, `charts.py`) + HTML/CSS/JS responsif |
| **Modul Tema Kustom** | `theme.py` — *NusaSehat Spatial Glass* Dual Mode **Gelap & Terang** (`nusasehat_taste_glass` + `nusasehat_taste_glass_light`, sumber kebenaran tunggal CSS `--ns-*`, 0 gradien, 0 font abu-abu, kontras WCAG AA/AAA, tombol ganti tema + `?theme=light`) |
| **Penyimpanan & Caching** | Dataset terstruktur **Apache Parquet** + **SQLite terindeks** (`data/nusasehat.db`) + batas resmi 34 provinsi **GeoJSON BAKOSURTANAL** (`data/indonesia_provinces.geojson`), *server-side* `@functools.lru_cache`, serta *client-side* caching `/api/geojson` (`geo_cached=1`, -82% ukuran payload) |
| **Keberagaman Visualisasi (6 Jenis)** | (1) *Full-Bleed 34-Province Choropleth Map* + proporsional populasi & skala kuantil P95, (2) *Dual-Axis Time-Series Area/Line* dengan pita target RPJMN & BOR Kemenkes, (3) *Stacked Horizontal Bar* tenaga kesehatan, (4) *Annotated Warm-Crimson Heatmap* 6 penyakit, (5) *Statistical Box Plot + Jitter Strip*, (6) *Multivariate Bubble Scatter + Regresi OLS* |
| **Kontrol Filter Interaktif (5 Filter)** | Rentang Tahun (2019–2024), Metrik Utama (5 indikator sinkron dengan kapsul KPI & dock), Kawasan Geografis (6 kawasan), Sorotan Provinsi (34 provinsi ber-`<optgroup>`, klik peta/ranking/baris tabel, `Esc` untuk tutup), Kategori Penyakit (Semua / PTM / PM), plus sinkronisasi URL query (`history.replaceState`) |
| **Data Storytelling & Aksesibilitas** | Judul dinamis berbasis temuan (*insight-driven title*) + ringkasan dinamis pada tiap grafik, tabel triase *sortable* (`aria-sort`) + unduh CSV terfilter, verifikasi Playwright Desktop (`1440px`) & Mobile (`375px`), tanpa login (`HTTP 200 OK`) |

---

## Struktur Repositori

```text
nusasehat-dashboard/
├── app.py                              # Entrypoint Flask (/, /api/geojson, /api/dashboard, /api/export.csv, /health)
├── theme.py                            # Modul Tema Kustom Plotly & CSS Tokens (NusaSehat Spatial Glass)
├── data_store.py                       # Lapisan akses SQLite/Parquet/GeoJSON + server-side LRU Cache
├── charts.py                           # Pabrik 6 visualisasi Plotly & generator narasi temuan dinamis
├── templates/
│   └── index.html                      # Antarmuka Spatial HUD Hero + Deck Analitik semantik & responsif
├── static/
│   ├── css/atlas.css                   # Stylesheet sistem desain Spatial Glass (100% var(--ns-*), 0 gradien)
│   └── js/dashboard.js                 # Pengendali filter global, cache GeoJSON, URL sync, Plotly.react & CSV
├── data/
│   ├── nusasehat.db                    # Database SQLite terindeks (provincial_health & disease_prevalence)
│   ├── indonesia_provinces.geojson     # Batas resmi 34 provinsi Indonesia (BAKOSURTANAL, winding CW tervalidasi)
│   ├── indonesia_health_2019_2024.parquet / .csv
│   └── disease_prevalence_2019_2024.parquet / .csv
├── tests/
│   └── test_app.py                     # Pengujian otomatis API, LRU cache, GeoJSON & ekspor CSV (pytest)
├── scripts/
│   ├── build_dataset.py                # Skrip ETL deterministik & validasi ringkasan statistik
│   ├── verify_and_capture.py           # Pengujian otomatis API, cache, & tangkapan Playwright desktop/mobile
│   └── generate_report.py              # Generator Laporan Teknis PDF (maks. 6 halaman)
├── report/
│   └── Laporan_Teknis_NusaSehat_Analytics.pdf
├── requirements.txt                    # Dependensi produksi Python
├── vercel.json                         # Konfigurasi deployment publik HTTPS Vercel
├── Procfile                            # Konfigurasi deployment Gunicorn (Render / Railway)
├── DESIGN.md                           # Dokumentasi sistem desain & token visual
├── PRODUCT.md                          # Dokumen konteks produk & pertanyaan analitis
└── README.md                           # Dokumentasi proyek & sitasi sumber data resmi
```

---

## Sitasi Sumber Dataset Resmi

Seluruh indikator, profil epidemiologi, dan batas administrasi pada dataset ini dikompilasi dari publikasi resmi berikut:

1. **Kementerian Kesehatan RI — Badan Kebijakan Pembangunan Kesehatan (BKPK).** (2020, 2021, 2023, 2024). *Hasil Survei Status Gizi Indonesia (SSGI) 2019, 2021, 2022* dan *Survei Kesehatan Indonesia (SKI) 2023*. Jakarta: Kementerian Kesehatan Republik Indonesia. Tersedia di: https://www.badankebijakan.kemkes.go.id
2. **Kementerian Kesehatan Republik Indonesia.** (2020–2024). *Profil Kesehatan Indonesia Tahun 2019–2023* (Data *Bed Occupancy Rate* / BOR Rumah Sakit, Rasio Tempat Tidur, Jumlah RS & Puskesmas, serta Distribusi Tenaga Kesehatan per Provinsi). Jakarta: Pusat Data dan Teknologi Informasi Kemenkes RI. Tersedia di: https://www.kemkes.go.id & https://satusehat.kemkes.go.id
3. **Badan Pusat Statistik (BPS).** (2020–2024). *Profil Statistik Kesehatan Indonesia 2019–2024* dan *Statistik Indonesia* (Angka Harapan Hidup/UHH, Proyeksi Penduduk Provinsi, Persentase Morbiditas, dan Kepemilikan Jaminan Kesehatan Nasional/JKN). Jakarta: BPS RI. Tersedia di: https://www.bps.go.id
4. **World Health Organization (WHO).** (2023). *Global Health Observatory — Density of Physicians & Hospital Beds Benchmarks* (Acuan standar minimum rasio dokter 1,00 per 1.000 penduduk dan klasifikasi ambang prevalensi stunting). Tersedia di: https://www.who.int/data/gho
5. **Badan Informasi Geospasial (BIG / BAKOSURTANAL).** *Peta Rupa Bumi Indonesia — Batas Administrasi 34 Provinsi (GeoJSON)*.

> **Catatan Metodologi:** Dataset distandardisasi pada basis historis 34 provinsi (2019–2024) agar analisis tren *time-series* konsisten lintas tahun. Tahun 2020 (ketika SSGI tertunda akibat pandemi COVID-19) diinterpolasi secara linier antara capaian 2019 dan 2021, sementara angka 2024 menggunakan proyeksi terkalibrasi berbasis laju penurunan historis pasca-SKI 2023.

---

## Menjalankan Secara Lokal

```bash
# 1. Buat virtual environment & pasang dependensi
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt

# 2. (Opsional) Bangun ulang dataset CSV, Parquet & SQLite dari skrip ETL
python scripts/build_dataset.py

# 3. Jalankan server lokal Flask
python app.py
# Buka http://127.0.0.1:5050
```

### Verifikasi Endpoint & Pengujian
- `GET /` → Antarmuka Dashboard Interaktif (`HTTP 200 OK`, tanpa login)
- `GET /health` → Status JSON layanan, jumlah baris dataset, dan statistik *LRU cache*
- `GET /api/geojson` → Batas GeoJSON 34 provinsi BAKOSURTANAL (`Cache-Control: public, max-age=86400`)
- `GET /api/dashboard` → Payload KPI, 6 grafik Plotly JSON, narasi dinamis, dan tabel provinsi (mendukung `?geo_cached=1`)
- `GET /api/export.csv` → Unduh CSV sesuai filter aktif
- `python -m pytest tests/test_app.py -v` → Pengujian otomatis seluruh endpoint & cache

---

## Panduan Deployment Domain Publik (HTTPS 200 OK)

### Opsi A — Vercel (Aktif di https://nusasehat-analytics.vercel.app)
1. Push repositori ini ke GitHub Publik.
2. Hubungkan repositori di [vercel.com/new](https://vercel.com/new) atau jalankan `npx vercel --prod --yes`.
3. Vercel otomatis memakai `vercel.json`, `requirements.txt`, `data/nusasehat.db`, dan `data/indonesia_provinces.geojson` untuk menayangkan aplikasi Flask pada domain publik HTTPS tanpa login.

### Opsi B — Render.com (`Procfile` Sudah Siap)
1. Buat **New Web Service** di [render.com](https://render.com) terhubung ke repositori GitHub Publik.
2. **Build Command:** `pip install -r requirements.txt`
3. **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4`
4. Setelah aktif, verifikasi status `HTTP 200 OK` pada `/`, `/health`, dan `/api/geojson`.
