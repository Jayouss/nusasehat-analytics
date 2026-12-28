<div align="center">

# NusaSehat Analytics

**Dashboard Analitik Interaktif Kesehatan Publik 34 Provinsi Indonesia (2019–2024)**  
*Flask · Plotly Python · Modul Tema Kustom Dual Mode · Peta Satelit 3D WebGL (Three.js)*

[![Live Demo](https://img.shields.io/badge/Live_Demo-HTTP_200_OK-1F6E5D?style=for-the-badge)](https://nusasehat-analytics.vercel.app)
[![Mode 2D](https://img.shields.io/badge/Alternatif-Peta_2D_Plotly-264653?style=for-the-badge)](https://nusasehat-analytics.vercel.app/2d)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)
[![Three.js](https://img.shields.io/badge/Three.js-WebGL_3D-111111?style=for-the-badge&logo=threedotjs&logoColor=white)](static/js/archipelago3d.js)
[![Laporan PDF](https://img.shields.io/badge/Laporan_Teknis-PDF_6_Halaman-B9382C?style=for-the-badge)](report/Laporan_Teknis_NusaSehat_Analytics.pdf)

[Buka Aplikasi Live (3D)](https://nusasehat-analytics.vercel.app) · [Mode Ringan (2D)](https://nusasehat-analytics.vercel.app/2d) · [Laporan Teknis (PDF)](report/Laporan_Teknis_NusaSehat_Analytics.pdf) · [Dokumentasi Struktur Web](struktur.md)

<br />

<a href="https://nusasehat-analytics.vercel.app">
  <img src="report/assets/hero_3d_dark.png" alt="NusaSehat Analytics — Peta Satelit 3D Mode Gelap 34 Provinsi Indonesia" width="100%" />
</a>

*Tampilan utama Mode Gelap di `https://nusasehat-analytics.vercel.app`: peta satelit 3D 34 provinsi dengan tekstur relief SRTM/GEBCO & pendar lampu malam NASA Black Marble, 4 kartu KPI interaktif, rel filter kawasan, kontrol kamera, dan dock filter bawah.*

</div>

---

## Ringkasan Indikator Nasional (2024)

| Indikator Utama | Capaian 2024 | Ambang / Target Acuan | Ringkasan Temuan |
| --- | ---: | --- | --- |
| **Prevalensi Stunting Balita** | **19,9%** | Target RPJMN `14,0%` | Turun `7,6 pp` sejak 2019 (`27,5%`), namun masih `+5,9 pp` di atas target; kesenjangan NTT (`36,7%`) vs Bali (`6,2%`) mencapai `30,5 pp`. |
| **BOR Rumah Sakit** | **65,0%** | Ideal Kemenkes `60–85%` | Kembali ke pita ideal setelah kontraksi pandemi 2020 (`56,9%`) dan puncak 2021 (`71,5%`). |
| **Rasio Dokter** | **0,66 / 1.000** | Standar WHO `>= 1,00` | `31 dari 34 provinsi` di bawah standar WHO; korelasi negatif moderat terhadap stunting (`r = -0,42`). |
| **Angka Harapan Hidup (UHH)** | **72,47 thn** | Cakupan JKN `93,7%` | Didukung `3.230` RS dan `10.470` Puskesmas (`1,39` tempat tidur / 1.000 penduduk). |

---

## Galeri Antarmuka & Visualisasi

### 1. Mode Terang & Sorotan Satu Provinsi (Interaktif 3D)

<table>
  <tr>
    <td width="50%">
      <img src="report/assets/hero_3d_light.png" alt="Mode Terang Peta Satelit 3D" width="100%" />
      <p align="center"><sub><b>Mode Terang (<code>?theme=light</code>)</b> — citra satelit siang hari, elevasi 3D proporsional terhadap stunting, penanda ekstrem Bali & NTT.</sub></p>
    </td>
    <td width="50%">
      <img src="report/assets/focus_kalteng_3d.png" alt="Fokus Provinsi Kalimantan Tengah" width="100%" />
      <p align="center"><sub><b>Sorotan 1 Provinsi (Kalimantan Tengah)</b> — klik pulau otomatis zoom kamera, judul 1 baris, beacon lokasi, dan panel spotlight kanan atas.</sub></p>
    </td>
  </tr>
</table>

### 2. Dek Analitik 5 Grafik Plotly (Act II)

<p>
  <img src="report/assets/act2_trend_rank.png" alt="Grafik Tren Ganda Stunting dan BOR serta Peringkat Provinsi" width="100%" />
</p>
<p align="center"><sub><b>Band 1 · Tren Temporal 2019–2024 &amp; Peringkat Ekstrem</b> — Grafik garis sumbu ganda Stunting vs target RPJMN 14% dan BOR RS vs pita ideal 60–85%, berdampingan dengan daftar klik provinsi ekstrem.</sub></p>

<p>
  <img src="report/assets/act2_box_scatter.png" alt="Box Plot Sebaran Kawasan dan Scatter Plot Dokter vs Stunting" width="100%" />
</p>
<p align="center"><sub><b>Band 2 · Sebaran Kawasan &amp; Korelasi Dokter vs Stunting</b> — Box plot + jitter strip (median Nusa Tenggara 36,0% vs Jawa &amp; Bali 19,9%) dan scatter gelembung dengan regresi OLS (<code>r = -0,42</code>) serta garis standar WHO 1,00.</sub></p>

<p>
  <img src="report/assets/act2_workforce_heatmap.png" alt="Batang Bertumpuk Tenaga Kesehatan dan Heatmap 6 Penyakit" width="100%" />
</p>
<p align="center"><sub><b>Band 3 · Komposisi 4 Profesi SDM &amp; Matriks 6 Penyakit</b> — Kepadatan dokter spesialis Jawa &amp; Bali (2,08/10rb) 3,8× lipat Nusa Tenggara (0,54/10rb), serta heatmap 6 penyakit × 6 kawasan dengan normalisasi warna per baris.</sub></p>

### 3. Tata Letak Responsif Mobile (`390 × 844 px`)

<table>
  <tr>
    <td width="34%" align="center">
      <img src="report/assets/mobile_3d_light.png" alt="Tampilan Mobile Responsif NusaSehat Analytics" width="240" />
    </td>
    <td width="66%" valign="top">
      <h4>Dirancang untuk Desktop, Tablet, dan Ponsel</h4>
      <ul>
        <li><strong>Nol luapan horizontal (<code>overflow-x: 0</code>):</strong> Seluruh HUD mengambang pada desktop otomatis tersusun sebagai tumpukan kartu vertikal di layar ponsel.</li>
        <li><strong>Dual Mode Serempak:</strong> Pergantian tema Gelap/Terang dikendalikan satu sumber token di <code>theme.py</code> (CSS <code>--ns-*</code> + template Plotly) dengan inisialisasi anti-FOUC.</li>
        <li><strong>Navigasi Peta 3D Ringan:</strong> Pipeline Three.js <em>single-pass</em> MSAA + 3 tekstur WebP lokal (599 KB), mendukung drag kiri <b>Geser</b>, <b>Orbit</b>, preset <b>3D / Atas / Sinema</b>, serta tombol pindah ke <code>/2d</code> untuk perangkat tanpa WebGL.</li>
        <li><strong>5 Filter Global + Ekspor CSV:</strong> Rentang tahun (2019–2024), 5 lapisan metrik, 6 kawasan, sorotan 34 provinsi, kategori penyakit (PTM/PM), dan unduh CSV terfilter.</li>
      </ul>
    </td>
  </tr>
</table>

---

## Tiga Temuan Utama (*Key Insights*)

1. **Penurunan Stunting Belum Mengejar Target RPJMN 14% dengan Kesenjangan 30,5 pp**  
   Stunting nasional tertimbang turun dari `27,5%` (2019) ke `19,9%` (2024), namun masih `+5,9 pp` di atas target RPJMN. Disparitas tertinggi tercatat antara **Nusa Tenggara Timur (`36,7%`)** dan **Bali (`6,2%`)**, sementara beban absolut terbesar terkonsentrasi di Jawa Barat (`50,41 jt` jiwa), Jawa Timur (`41,99 jt`), dan Jawa Tengah (`37,95 jt`).
2. **Defisit Dokter Meluas (`31/34` Provinsi < WHO 1,00) Berkorelasi Negatif dengan Stunting (`r = -0,42`)**  
   Hanya **DKI Jakarta (`1,99`)**, **DI Yogyakarta (`1,45`)**, dan **Bali (`1,22`)** yang memenuhi ambang minimum WHO `1,00` dokter per 1.000 penduduk. Sebaliknya, rasio tempat tidur rawat inap relatif merata (hanya NTT `0,97/1.000` di bawah `1,00`).
3. **Ketimpangan Dokter Spesialis (`3,8×`) dan Pola Beban Ganda Penyakit Lintas Kawasan**  
   Meski total kepadatan tenaga kesehatan tertinggi di Sulawesi (`62,0/10rb` vs Jawa & Bali `45,4/10rb`), distribusi dokter spesialis terpusat di Jawa & Bali (`2,08/10rb` — `3,8×` lipat Nusa Tenggara `0,54/10rb`). Matriks 6 penyakit memperlihatkan pemisahan beban PTM (Hipertensi, Diabetes) di barat–tengah versus PM (ISPA, Diare, TB Paru) di kawasan timur.

---

## Arsitektur & Struktur Repositori

Dokumentasi rinci seluruh fungsi, shader WebGL, skema kolom, dan alur request tersedia di **[`struktur.md`](struktur.md)**.

```text
nusasehat-dashboard/
├── app.py                              # Entrypoint Flask (/, /2d, /preview-3d, /api/dashboard, /api/geojson, /api/export.csv, /health)
├── theme.py                            # Modul tema kustom Dual Mode (token CSS --ns-*, skala kuantil P95, template Plotly)
├── data_store.py                       # Akses Parquet/SQLite + GeoJSON 34 provinsi + @lru_cache
├── charts.py                           # Pabrik 4 KPI tertimbang, 6 visualisasi Plotly, narasi dinamis & tabel
├── struktur.md                         # Dokumentasi arsitektur web lengkap
├── templates/index.html                # Tata letak Act I (Peta 3D/2D + Spatial HUD) & Act II (5 Grafik + Tabel)
├── static/
│   ├── css/atlas.css                   # Stylesheet berbasis token Dual Mode & responsif
│   ├── js/dashboard.js                 # Controller filter global, URL sync, AbortController, Plotly & CSV
│   ├── js/archipelago3d.js             # Mesin Peta Satelit 3D WebGL (Three.js single-pass + 4 custom GLSL shaders)
│   └── textures/                       # 3 tekstur bumi lokal WebP (ESRI Satellite 2K, SRTM/GEBCO Relief 2K, NASA Night 1K)
├── data/
│   ├── nusasehat.db                    # Database SQLite terindeks (204 baris kesehatan + 1.224 baris penyakit)
│   ├── indonesia_provinces.geojson     # Poligon batas 34 provinsi BAKOSURTANAL/BIG (258 KB)
│   └── *.parquet / *.csv               # Salinan kolumnar & CSV dataset
├── scripts/
│   ├── build_dataset.py                # Generator dataset semi-sintetis terkalibrasi (seed 202505)
│   ├── generate_report_pdf.py          # Generator Laporan Teknis Singkat PDF (tepat 6 halaman)
│   └── generate_report_docx.py         # Generator Laporan Teknis format Word (.docx)
├── report/
│   ├── Laporan_Teknis_NusaSehat_Analytics.pdf
│   ├── Laporan_Teknis_NusaSehat_Analytics.docx
│   └── assets/                         # 7 tangkapan layar desktop & mobile
├── tests/test_app.py                   # 6 uji regresi endpoint Flask, tema, GeoJSON & ekspor CSV
├── requirements.txt                    # Dependensi produksi Python
├── vercel.json                         # Konfigurasi deployment publik Vercel Python Runtime
└── Procfile                            # Konfigurasi alternatif Gunicorn (Render / Railway)
```

---

## Sitasi Sumber Dataset Resmi & Catatan Metodologi

> **Transparansi Dataset (Semi-Sintetis Terkalibrasi):** Dataset dibangun melalui [`scripts/build_dataset.py`](scripts/build_dataset.py) dengan memadukan angka publikasi resmi sebagai patokan dan rekonstruksi matematis untuk melengkapi deret 6 tahun. Prevalensi stunting 2019, 2021–2023 dan profil dasar 2023 merujuk publikasi SSGI/SKI Kemenkes RI & BPS; jeda survei 2020 diinterpolasi linier, tahun 2024 berupa proyeksi historis (batas bawah 5,5%), deret fasilitas/BOR/SDM 2019–2024 direkonstruksi dengan seed deterministik (`202505`), dan tabel 6 penyakit (1.224 baris) dimodelkan sebagai ilustrasi perbandingan lintas kawasan. Poligon 34 provinsi dan citra/elevasi bumi 3D merupakan data geospasial asli.

1. **Kementerian Kesehatan RI — Badan Kebijakan Pembangunan Kesehatan (BKPK).** (2020–2024). *Hasil Survei Status Gizi Indonesia (SSGI) 2019, 2021, 2022* dan *Survei Kesehatan Indonesia (SKI) 2023 Dalam Angka*. Tersedia di: https://www.badankebijakan.kemkes.go.id
2. **Kementerian Kesehatan RI.** (2020–2024). *Profil Kesehatan Indonesia Tahun 2019–2023* (BOR RS, fasilitas pelayanan, rasio tempat tidur, dan distribusi tenaga medis). Tersedia di: https://www.kemkes.go.id & https://satusehat.kemkes.go.id
3. **Badan Pusat Statistik (BPS).** (2020–2024). *Profil Statistik Kesehatan Indonesia* dan *Statistik Indonesia* (penduduk, angka harapan hidup/UHH, cakupan JKN). Tersedia di: https://www.bps.go.id
4. **World Health Organization (WHO).** *Global Health Observatory — Medical Doctors Density Benchmark* (`1,00` dokter per `1.000` penduduk). Tersedia di: https://www.who.int/data/gho
5. **BAKOSURTANAL / Badan Informasi Geospasial (BIG).** *Peta Batas Administrasi 34 Provinsi Indonesia Skala 1 : 250.000*; citra dasar ESRI World Imagery, elevasi SRTM/GEBCO (AWS Terrarium), dan NASA Black Marble.

---

## Kelompok 8

| No. | Nama Mahasiswa | NIM | GitHub | Peran Utama |
| ---: | --- | --- | --- | --- |
| 1 | **Mohamad Rizal Rahmadi** | `230660121114` | [@Jayouss](https://github.com/Jayouss) | Arsitektur Sistem, Backend Flask, Integrasi Peta 3D WebGL & Deploy Produksi |
| 2 | **Muhamad Fazri Fadilah** | `230660121131` | — | Kurasi Data, Rekonstruksi Dataset & Analisis Indikator |
| 3 | **Adin Setia Mulya** | `230660121143` | — | Visualisasi Grafik Plotly & Pemetaan Geospasial 34 Provinsi |
| 4 | **Dede Maulana Abdan Syakur** | `230660121150` | [@DedeMaulanaAbdanSyakur](https://github.com/DedeMaulanaAbdanSyakur) | Antarmuka Web (UI/UX Dual Mode) & Pengujian Fungsional |
| 5 | **Muslim Suryadiwangsa** | `230660121163` | — | Dokumentasi Teknis, Struktur Web & Penyusunan Laporan Akhir |

---

## Menjalankan Secara Lokal & Pengujian

```bash
# 1. Pasang dependensi Python
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate
pip install -r requirements.txt

# 2. Jalankan server lokal Flask (port 5050)
python app.py
# Buka http://127.0.0.1:5050 (3D) atau http://127.0.0.1:5050/2d (2D)

# 3. Jalankan 6 pengujian otomatis (pytest)
python -m pytest tests/test_app.py -v
```
