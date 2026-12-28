<div align="center">

# NusaSehat Analytics

**Dashboard interaktif indikator kesehatan 34 provinsi Indonesia (2019–2024)**  
Flask · Plotly · Three.js WebGL · Dark & Light Mode

[![Live Demo](https://img.shields.io/badge/Live_App-200_OK-1F6E5D?style=for-the-badge)](https://nusasehat-analytics.vercel.app)
[![Mode 2D](https://img.shields.io/badge/Versi_Ringan-Peta_2D-264653?style=for-the-badge)](https://nusasehat-analytics.vercel.app/2d)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)
[![Three.js](https://img.shields.io/badge/Three.js-WebGL_3D-111111?style=for-the-badge&logo=threedotjs&logoColor=white)](static/js/archipelago3d.js)
[![Laporan PDF](https://img.shields.io/badge/Laporan-PDF_6_Hal-B9382C?style=for-the-badge)](report/Laporan_Teknis_NusaSehat_Analytics.pdf)

[Buka Web Live (3D)](https://nusasehat-analytics.vercel.app) · [Mode 2D](https://nusasehat-analytics.vercel.app/2d) · [Laporan PDF (6 Halaman)](report/Laporan_Teknis_NusaSehat_Analytics.pdf) · [Struktur Lengkap Web](struktur.md)

<br />

<a href="https://nusasehat-analytics.vercel.app">
  <img src="report/assets/hero_3d_dark.png" alt="NusaSehat Analytics — Peta Satelit 3D Mode Gelap" width="100%" />
</a>

*Tampilan utama Mode Gelap di `https://nusasehat-analytics.vercel.app` — peta satelit 3D 34 provinsi dengan relief pegunungan/palung laut dan lampu malam kota, 4 kartu KPI, filter kawasan, kontrol kamera, dan dock filter di bawah.*

</div>

---

## Tentang Proyek

**NusaSehat Analytics** adalah web dashboard publik (tanpa login) untuk melihat dan membandingkan data kesehatan 34 provinsi di Indonesia dari tahun **2019 sampai 2024**. Indikator yang bisa dieksplorasi mencakup prevalensi stunting balita, keterisian tempat tidur RS (BOR), rasio dokter dan tenaga medis, angka harapan hidup (UHH), cakupan JKN, sampai peta perbandingan 6 penyakit prioritas.

Semua grafik terhubung ke 5 filter global (metrik, rentang tahun, kawasan, fokus provinsi, dan kategori penyakit) serta bisa diunduh ke CSV sesuai filter yang sedang aktif.

| Indikator (2024) | Angka Nasional | Acuan | Gambaran Singkat |
| --- | ---: | --- | --- |
| **Stunting Balita** | **19,9%** | Target RPJMN `14,0%` | Turun `7,6 pp` dari `27,5%` (2019), tapi masih `+5,9 pp` di atas target. Jarak NTT (`36,7%`) ke Bali (`6,2%`) mencapai `30,5 pp`. |
| **BOR Rumah Sakit** | **65,0%** | Ideal Kemenkes `60–85%` | Kembali ke zona ideal setelah sempat turun di 2020 (`56,9%`) dan melonjak saat pandemi 2021 (`71,5%`). |
| **Rasio Dokter** | **0,66 / 1.000** | Standar WHO `>= 1,00` | `31 dari 34 provinsi` masih di bawah ambang WHO; korelasi negatif terhadap stunting (`r = -0,42`). |
| **Harapan Hidup (UHH)** | **72,47 thn** | Cakupan JKN `93,7%` | Tercatat `3.230` RS dan `10.470` Puskesmas (`1,39` tempat tidur per 1.000 penduduk). |

---

## Tampilan Aplikasi

### Peta Satelit 3D — Light Mode & Fokus Provinsi

<table>
  <tr>
    <td width="50%">
      <img src="report/assets/hero_3d_light.png" alt="Peta Satelit 3D Mode Terang" width="100%" />
      <p align="center"><sub><b>Light Mode (<code>?theme=light</code>)</b> — citra satelit siang dengan tinggi daratan mengikuti angka stunting, plus pin langsung ke provinsi ekstrem (Bali &amp; NTT).</sub></p>
    </td>
    <td width="50%">
      <img src="report/assets/focus_kalteng_3d.png" alt="Fokus Provinsi Kalimantan Tengah" width="100%" />
      <p align="center"><sub><b>Klik Provinsi (contoh: Kalimantan Tengah)</b> — kamera otomatis zoom ke pulau terpilih, judul langsung ikut berubah, dan detail ringkas muncul di kanan atas.</sub></p>
    </td>
  </tr>
</table>

### 5 Grafik Analitik & Tabel Provinsi

<p>
  <img src="report/assets/act2_trend_rank.png" alt="Tren Stunting & BOR serta Peringkat Provinsi" width="100%" />
</p>
<p align="center"><sub><b>Tren 2019–2024 &amp; Provinsi Ekstrem</b> — Grafik garis ganda untuk Stunting (vs target RPJMN 14%) dan BOR RS (vs rentang ideal 60–85%), plus daftar provinsi tertinggi &amp; terendah yang bisa diklik.</sub></p>

<p>
  <img src="report/assets/act2_box_scatter.png" alt="Box Plot Kawasan dan Scatter Dokter vs Stunting" width="100%" />
</p>
<p align="center"><sub><b>Sebaran per Kawasan &amp; Korelasi Dokter</b> — Box plot memperlihatkan sebaran dan outlier tiap kawasan; scatter plot menguji hubungan rasio dokter dengan stunting (<code>r = -0,42</code>) beserta garis standar WHO 1,00.</sub></p>

<p>
  <img src="report/assets/act2_workforce_heatmap.png" alt="Tenaga Kesehatan dan Heatmap 6 Penyakit" width="100%" />
</p>
<p align="center"><sub><b>Komposisi Tenaga Medis &amp; Matriks 6 Penyakit</b> — Rincian dokter umum, spesialis, perawat, dan bidan per 10.000 penduduk, serta heatmap 6 penyakit prioritas yang warnanya dinormalisasi per baris agar beda satuan tetap adil dibaca.</sub></p>

### Tampilan Mobile (`390 × 844 px`)

<table>
  <tr>
    <td width="34%" align="center">
      <img src="report/assets/mobile_3d_light.png" alt="Tampilan Mobile NusaSehat Analytics" width="240" />
    </td>
    <td width="66%" valign="top">
      <h4>Fitur &amp; Navigasi Utama</h4>
      <ul>
        <li><strong>Responsive di desktop sampai HP:</strong> Di layar kecil, semua panel kontrol otomatis tersusun rapi ke bawah tanpa bikin halaman geser ke samping.</li>
        <li><strong>Dark &amp; Light Mode sinkron:</strong> Warna UI, peta 3D, sampai 5 grafik Plotly diatur dari satu file token (<code>theme.py</code>) sehingga berubah serempak saat tema diganti.</li>
        <li><strong>Kontrol peta 3D yang gampang dipakai:</strong> Drag kiri untuk <b>Geser</b> peta, klik kanan atau tombol <b>Orbit</b> untuk putar sudut, preset kamera <b>3D / Atas / Sinema</b>, plus tombol pindah ke <code>/2d</code> kalau dibuka di perangkat tanpa WebGL.</li>
        <li><strong>Ringan &amp; cepat:</strong> Batas GeoJSON 34 provinsi hanya diunduh sekali (cache 24 jam) dan tekstur satelit bumi dikompres lokal ke WebP (total 599 KB).</li>
      </ul>
    </td>
  </tr>
</table>

---

## 3 Temuan Utama (*Key Insights*)

1. **Stunting turun tiap tahun, tapi belum mengejar target RPJMN 14% dan ketimpangannya lebar**  
   Angka nasional turun dari `27,5%` (2019) ke `19,9%` (2024), masih `+5,9 pp` di atas target 2024. Persentase tertinggi ada di **NTT (`36,7%`)** berbanding **Bali (`6,2%`)** — selisih `30,5 pp`. Di sisi lain, jumlah kasus absolut terbesar tetap berada di provinsi padat penduduk seperti Jawa Barat (`50,41 jt` jiwa), Jawa Timur (`41,99 jt`), dan Jawa Tengah (`37,95 jt`).
2. **31 dari 34 provinsi kekurangan dokter dibanding standar WHO (`1,00 / 1.000`)**  
   Cuma **DKI Jakarta (`1,99`)**, **DI Yogyakarta (`1,45`)**, dan **Bali (`1,22`)** yang melewati ambang minimum WHO. Scatter plot menunjukkan korelasi negatif moderat (`r = -0,42`): daerah dengan dokter lebih sedikit cenderung punya angka stunting lebih tinggi.
3. **Dokter spesialis terpusat di Jawa & Bali (`3,8×` Nusa Tenggara) dan pola penyakit berbeda antar kawasan**  
   Total tenaga kesehatan per 10.000 penduduk justru paling tinggi di Sulawesi (`62,0`) dibanding Jawa & Bali (`45,4`) karena banyaknya perawat dan bidan. Tapi khusus dokter spesialis, Jawa & Bali (`2,08/10rb`) hampir 4 kali lebih padat daripada Nusa Tenggara (`0,54/10rb`). Sementara pada matriks penyakit, PTM (Hipertensi, Diabetes) lebih tinggi di Kalimantan & Jawa–Bali, sedangkan penyakit menular (ISPA, Diare, TB Paru) lebih tinggi di wilayah timur.

---

## Struktur Proyek

Detail lengkap tiap file, endpoint API, shader WebGL, dan skema tabel ada di **[`struktur.md`](struktur.md)**.

```text
nusasehat-dashboard/
├── app.py                              # Server Flask & 7 endpoint (/, /2d, /api/dashboard, /api/geojson, /api/export.csv, /health)
├── theme.py                            # Token tema Dark/Light, skala warna P95, dan layout template Plotly
├── data_store.py                       # Loader Parquet/SQLite + GeoJSON 34 provinsi + cache memori (@lru_cache)
├── charts.py                           # Builder 4 KPI, 6 grafik Plotly, ringkasan dinamis, dan tabel provinsi
├── struktur.md                         # Dokumentasi arsitektur web lengkap
├── templates/index.html                # Layout halaman utama (peta penuh layar + bagian grafik & tabel)
├── static/
│   ├── css/atlas.css                   # Styling responsif berbasis CSS variables dari theme.py
│   ├── js/dashboard.js                 # Pengatur state filter, URL sync, fetch API, Plotly, dan ekspor CSV
│   ├── js/archipelago3d.js             # Peta satelit 3D WebGL (Three.js + 4 custom GLSL shader)
│   └── textures/                       # 3 tekstur WebP lokal (satelit 2K, relief SRTM/GEBCO 2K, lampu malam 1K)
├── data/
│   ├── nusasehat.db                    # Database SQLite terindeks (dipakai saat runtime di Vercel)
│   ├── indonesia_provinces.geojson     # Poligon batas 34 provinsi BAKOSURTANAL/BIG (258 KB)
│   └── *.parquet / *.csv               # Salinan data dalam format Parquet dan CSV
├── scripts/
│   ├── build_dataset.py                # Skrip penyusun dataset semi-sintetis terkalibrasi (seed 202505)
│   ├── generate_report_pdf.py          # Generator laporan teknis PDF (6 halaman)
│   └── generate_report_docx.py         # Generator laporan teknis Word (.docx)
├── report/
│   ├── Laporan_Teknis_NusaSehat_Analytics.pdf
│   ├── Laporan_Teknis_NusaSehat_Analytics.docx
│   └── assets/                         # 7 screenshot desktop & mobile
├── tests/test_app.py                   # 6 unit test endpoint Flask, tema, GeoJSON, dan ekspor CSV
├── requirements.txt                    # Dependensi Python
├── vercel.json                         # Konfigurasi deploy Vercel
└── Procfile                            # Konfigurasi alternatif Gunicorn (Render / Railway)
```

---

## Sumber Dataset Resmi & Catatan Metodologi

> **Catatan Data:** Dataset di repo ini bersifat **semi-sintetis terkalibrasi** (dibangun lewat [`scripts/build_dataset.py`](scripts/build_dataset.py)), bukan tarikan API langsung dari server Kemenkes. Angka stunting 2019, 2021–2023 dan profil dasar 2023 mengacu ke publikasi resmi SSGI/SKI Kemenkes & BPS; tahun 2020 diinterpolasi linier (karena SSGI 2020 ditiadakan saat pandemi), tahun 2024 berupa proyeksi tren historis, deret BOR/SDM/fasilitas 2019–2024 direkonstruksi dengan `seed=202505`, dan tabel 6 penyakit dimodelkan sebagai ilustrasi perbandingan antar kawasan. Batas 34 provinsi dan citra/elevasi bumi 3D merupakan data geospasial asli.

1. **Kementerian Kesehatan RI — BKPK.** (2020–2024). *Hasil Survei Status Gizi Indonesia (SSGI) 2019, 2021, 2022* dan *Survei Kesehatan Indonesia (SKI) 2023 Dalam Angka*. https://www.badankebijakan.kemkes.go.id
2. **Kementerian Kesehatan RI.** (2020–2024). *Profil Kesehatan Indonesia Tahun 2019–2023* (BOR RS, jumlah RS/Puskesmas, tempat tidur, dan tenaga kesehatan). https://www.kemkes.go.id · https://satusehat.kemkes.go.id
3. **Badan Pusat Statistik (BPS).** (2020–2024). *Profil Statistik Kesehatan Indonesia* dan *Statistik Indonesia* (penduduk, UHH, dan kepesertaan JKN). https://www.bps.go.id
4. **World Health Organization (WHO).** *Global Health Observatory — Medical Doctors Density Benchmark* (`1,00` dokter per `1.000` penduduk). https://www.who.int/data/gho
5. **BAKOSURTANAL / BIG.** *Peta Batas Administrasi 34 Provinsi Indonesia Skala 1 : 250.000*; citra bumi dari ESRI World Imagery, elevasi SRTM/GEBCO (AWS Terrarium), dan NASA Black Marble.

---

## Kelompok 8

| No. | Nama Mahasiswa | NIM | GitHub | Peran |
| ---: | --- | --- | --- | --- |
| 1 | **Mohamad Rizal Rahmadi** | `230660121114` | [@Jayouss](https://github.com/Jayouss) | Arsitektur Sistem, Backend Flask, Integrasi Peta 3D WebGL & Deploy Produksi |
| 2 | **Muhamad Fazri Fadilah** | `230660121131` | — | Kurasi Data, Rekonstruksi Dataset & Analisis Indikator |
| 3 | **Adin Setia Mulya** | `230660121143` | — | Visualisasi Grafik Plotly & Pemetaan Geospasial 34 Provinsi |
| 4 | **Dede Maulana Abdan Syakur** | `230660121150` | [@DedeMaulanaAbdanSyakur](https://github.com/DedeMaulanaAbdanSyakur) | Antarmuka Web (UI/UX Dual Mode) & Pengujian Fungsional |
| 5 | **Muslim Suryadiwangsa** | `230660121163` | — | Dokumentasi Teknis, Struktur Web & Penyusunan Laporan Akhir |

---

## Cara Menjalankan di Lokal

```bash
# 1. Buat virtualenv & install library
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS / Linux:      source .venv/bin/activate
pip install -r requirements.txt

# 2. Jalankan server Flask
python app.py
# Buka http://127.0.0.1:5050 (3D) atau http://127.0.0.1:5050/2d (2D)

# 3. Jalankan unit test
python -m pytest tests/test_app.py -v
```
