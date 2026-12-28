"""
Generator Laporan Teknis Singkat PDF (Maks. 6 Halaman) — NusaSehat Analytics
=============================================================================
Menghasilkan laporan formal akademik monokrom (PDF <= 6 halaman) via Chromium
headless dari metrik basis data aktual:
  - Tanpa tabel "Identitas Proyek"; langsung judul, tautan klik aktif (Domain
    Publik HTTP 200 OK & GitHub Publik), dan daftar 5 Anggota Kelompok 8.
  - Memuat: (1) Arsitektur Sistem & Transparansi Data, (2) Panduan Desain Tema
    Kustom (theme.py & atlas.css), serta (3) 3 Temuan Utama (Key Insights),
    keterbatasan, dan sitasi sumber dataset resmi.

Output:
  report/Laporan_Teknis_NusaSehat_Analytics.pdf
"""

from __future__ import annotations

import base64
import html
import io
import re
import sys
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from data_store import REGION_ORDER, filter_datasets  # noqa: E402

ASSETS_DIR = ROOT_DIR / "report" / "assets"
OUTPUT_PDF = ROOT_DIR / "report" / "Laporan_Teknis_NusaSehat_Analytics.pdf"
LIVE_URL = "https://nusasehat-analytics.vercel.app"
LIVE_URL_2D = "https://nusasehat-analytics.vercel.app/2d"
GITHUB_URL = "https://github.com/Jayouss/nusasehat-analytics"

MEMBERS = [
    ("1", "Mohamad Rizal Rahmadi", "230660121114", "Arsitektur Sistem, Backend Flask, Integrasi Peta 3D WebGL & Deploy Produksi"),
    ("2", "Muhamad Fazri Fadilah", "230660121131", "Kurasi Data, Rekonstruksi Dataset & Analisis Indikator"),
    ("3", "Adin Setia Mulya", "230660121143", "Visualisasi Grafik Plotly & Pemetaan Geospasial 34 Provinsi"),
    ("4", "Dede Maulana Abdan Syakur", "230660121150", "Antarmuka Web (UI/UX Dual Mode) & Pengujian Fungsional"),
    ("5", "Muslim Suryadiwangsa", "230660121163", "Dokumentasi Teknis, Struktur Web & Penyusunan Laporan Akhir"),
]

FORBIDDEN_PATTERNS = [
    r"\bkomprehensif\b",
    r"\bholistik\b",
    r"\bmumpuni\b",
    r"\brevolusioner\b",
    r"\btransformasional\b",
    r"\bseamless\b",
    r"\bsinergi\b",
    r"\bmenghadirkan\b",
    r"\bmengusung\b",
    r"\bbukan sekadar\b",
    r"\btidak hanya\b.{0,50}\btetapi juga\b",
    r"\bmenjadi bukti nyata\b",
    r"\bdi era digital\b",
    r"\bberkelas dunia\b",
    r"\bgame[- ]?changer\b",
    r"\bsolusi mutakhir\b",
]


def fmt_id(val: float, decimals: int = 1) -> str:
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_int_id(val: int) -> str:
    return f"{int(val):,}".replace(",", ".")


def img_data_uri(filename: str, max_w: int = 1280, quality: int = 80) -> str:
    p = ASSETS_DIR / filename
    if not p.exists():
        raise FileNotFoundError(f"Missing screenshot: {p}")
    with Image.open(p) as im:
        im = im.convert("RGB")
        if im.width > max_w:
            im = im.resize((max_w, int(im.height * (max_w / im.width))), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/jpeg;base64,{b64}"


def compute_metrics() -> dict:
    hdf, _ = filter_datasets(2019, 2024, None, "ALL")
    yearly = []
    for yr in sorted(hdf["year"].unique()):
        sub = hdf[hdf["year"] == yr]
        yearly.append(
            {
                "year": int(yr),
                "stunt": float(np.average(sub["stunting_pct"], weights=sub["population_million"])),
                "bor": float(np.average(sub["bor_pct"], weights=sub["hospitals_count"])),
                "doc": float(np.average(sub["doctor_ratio_per_1k"], weights=sub["population_million"])),
                "bed": float(np.average(sub["bed_ratio_per_1k"], weights=sub["population_million"])),
                "uhh": float(np.average(sub["life_expectancy_yrs"], weights=sub["population_million"])),
                "jkn": float(np.average(sub["jkn_coverage_pct"], weights=sub["population_million"])),
                "rs": int(sub["hospitals_count"].sum()),
                "pkm": int(sub["puskesmas_count"].sum()),
            }
        )
    s24 = hdf[hdf["year"] == 2024].copy()
    reg_wf = {}
    for reg in REGION_ORDER:
        sub = s24[s24["region"] == reg]
        gp = float(np.average(sub["gp_per_10k"], weights=sub["population_million"]))
        sp = float(np.average(sub["specialist_per_10k"], weights=sub["population_million"]))
        nr = float(np.average(sub["nurse_per_10k"], weights=sub["population_million"]))
        mw = float(np.average(sub["midwife_per_10k"], weights=sub["population_million"]))
        reg_wf[reg] = {"gp": gp, "sp": sp, "nr": nr, "mw": mw, "total": gp + sp + nr + mw}
    return {
        "yearly": yearly,
        "y19": yearly[0],
        "y24": yearly[-1],
        "corr": float(np.corrcoef(s24["doctor_ratio_per_1k"], s24["stunting_pct"])[0, 1]),
        "below_who_doc": int((s24["doctor_ratio_per_1k"] < 1.0).sum()),
        "below_who_bed": int((s24["bed_ratio_per_1k"] < 1.0).sum()),
        "above_who_doc": s24[s24["doctor_ratio_per_1k"] >= 1.0].sort_values("doctor_ratio_per_1k", ascending=False),
        "top_stunt": s24.nlargest(3, "stunting_pct"),
        "bot_stunt": s24.nsmallest(3, "stunting_pct"),
        "top_pop": s24.nlargest(3, "population_million"),
        "reg_wf": reg_wf,
    }


def build_html(m: dict) -> str:
    y19, y24 = m["y19"], m["y24"]
    stunt_drop = y19["stunt"] - y24["stunt"]
    t0 = m["top_stunt"].iloc[0]
    b0 = m["bot_stunt"].iloc[0]
    gap_24 = float(t0["stunting_pct"] - b0["stunting_pct"])
    jabar, jatim, jateng = m["top_pop"].iloc[0], m["top_pop"].iloc[1], m["top_pop"].iloc[2]

    above_items = [
        f"{r['province']} ({fmt_id(r['doctor_ratio_per_1k'], 2)})"
        for _, r in m["above_who_doc"].iterrows()
    ]
    above_str = ", ".join(above_items[:-1]) + f", dan {above_items[-1]}"

    jb_sp = m["reg_wf"]["Jawa & Bali"]["sp"]
    nt_sp = m["reg_wf"]["Nusa Tenggara"]["sp"]
    sul_tot = m["reg_wf"]["Sulawesi"]["total"]
    jb_tot = m["reg_wf"]["Jawa & Bali"]["total"]
    sp_ratio = jb_sp / max(0.01, nt_sp)

    member_rows = "\n".join(
        f"<tr><td class='num'>{no}</td><td>{html.escape(nama)}</td><td class='mono'>{nim}</td><td>{html.escape(peran)}</td></tr>"
        for no, nama, nim, peran in MEMBERS
    )
    yearly_rows = "\n".join(
        f"<tr><td class='num'>{r['year']}</td><td class='num'>{fmt_id(r['stunt'])}%</td>"
        f"<td class='num'>{fmt_id(r['bor'])}%</td><td class='num'>{fmt_id(r['doc'], 2)}</td>"
        f"<td class='num'>{fmt_id(r['bed'], 2)}</td><td class='num'>{fmt_id(r['uhh'], 2)}</td>"
        f"<td class='num'>{fmt_id(r['jkn'])}%</td><td class='num'>{fmt_int_id(r['rs'])}</td></tr>"
        for r in m["yearly"]
    )

    img_light = img_data_uri("hero_3d_light.png", max_w=1200, quality=76)
    img_dark = img_data_uri("hero_3d_dark.png", max_w=960, quality=74)
    img_focus = img_data_uri("focus_kalteng_3d.png", max_w=960, quality=74)
    img_trend = img_data_uri("act2_trend_rank.png", max_w=1280, quality=82)
    img_box = img_data_uri("act2_box_scatter.png", max_w=1280, quality=82)
    img_wf = img_data_uri("act2_workforce_heatmap.png", max_w=1280, quality=82)

    doc_html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<title>Laporan Teknis Singkat — NusaSehat Analytics (Kelompok 8)</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 18mm 18mm 18mm 18mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Times New Roman", Times, serif;
    font-size: 10pt;
    line-height: 1.38;
    color: #1A1A1A;
    margin: 0;
    padding: 0;
    background: #FFFFFF;
  }}
  .page-break {{ page-break-before: always; break-before: page; }}

  /* Header Halaman 1 */
  .doc-header {{
    text-align: center;
    padding-bottom: 8px;
    border-bottom: 2.5px double #111111;
    margin-bottom: 10px;
  }}
  .doc-header p {{ text-align: center; }}
  .doc-kicker {{
    font-size: 10pt;
    font-weight: 700;
    letter-spacing: 0.4px;
    color: #111111;
    margin: 0 0 4px 0;
  }}
  .doc-title {{
    font-size: 18pt;
    font-weight: 700;
    color: #111111;
    margin: 0 0 4px 0;
  }}
  .doc-subtitle {{
    font-size: 10.5pt;
    color: #262626;
    margin: 0;
  }}

  .links-bar {{
    text-align: center;
    font-size: 9.4pt;
    line-height: 1.5;
    margin: 8px 0 12px 0;
    padding: 7px 10px;
    background: #F6F6F6;
    border: 1px solid #CCCCCC;
  }}
  .links-bar a {{
    color: #1A365D;
    text-decoration: underline;
  }}
  .links-bar strong {{ color: #111111; }}

  h1 {{
    font-size: 11.5pt;
    font-weight: 700;
    text-transform: uppercase;
    color: #111111;
    border-bottom: 1px solid #111111;
    padding-bottom: 3px;
    margin: 12px 0 6px 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  h1.top-section {{ margin-top: 0; }}
  h2 {{
    font-size: 10.3pt;
    font-weight: 700;
    color: #111111;
    margin: 9px 0 4px 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  p {{
    margin: 0 0 6px 0;
    text-align: justify;
  }}
  ul {{
    margin: 3px 0 7px 0;
    padding-left: 18px;
  }}
  li {{
    margin-bottom: 4px;
    text-align: justify;
  }}

  /* Tabel Booktabs Formal Monokrom */
  .tbl-cap {{
    font-size: 9.3pt;
    font-weight: 700;
    color: #111111;
    margin: 7px 0 3px 0;
    page-break-after: avoid;
    break-after: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin-bottom: 8px;
    font-size: 8.9pt;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  thead th {{
    background: #EFEFEF;
    color: #111111;
    font-weight: 700;
    text-align: left;
    padding: 5px 7px;
    border-top: 1.5px solid #111111;
    border-bottom: 1.2px solid #111111;
  }}
  tbody td {{
    padding: 4.5px 7px;
    border-bottom: 0.6px solid #CFCFCF;
    vertical-align: top;
  }}
  tbody tr:nth-child(even) {{ background: #FAFAFA; }}
  tbody tr:last-child td {{ border-bottom: 1.5px solid #111111; }}
  .num {{ text-align: right; white-space: nowrap; }}
  .mono {{ font-variant-numeric: tabular-nums; white-space: nowrap; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.6pt;
    background: #F2F2F2;
    padding: 0 2px;
  }}

  .callout {{
    background: #F5F5F5;
    border: 0.8px solid #CCCCCC;
    border-left: 3px solid #262626;
    padding: 7px 10px;
    margin: 7px 0 8px 0;
    font-size: 9.2pt;
    line-height: 1.34;
    text-align: justify;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  .callout-title {{
    font-weight: 700;
    color: #111111;
    margin-bottom: 2px;
    display: block;
  }}

  figure {{
    margin: 6px 0 8px 0;
    text-align: center;
    page-break-inside: avoid;
    break-inside: avoid;
  }}
  figure img {{
    max-width: 100%;
    height: auto;
    border: 0.6px solid #D0D0D0;
    display: block;
    margin: 0 auto;
  }}
  figcaption {{
    font-size: 8.6pt;
    font-style: italic;
    color: #525252;
    margin-top: 3px;
    line-height: 1.28;
  }}
  .fig-grid {{
    display: flex;
    gap: 8px;
    justify-content: space-between;
  }}
  .fig-grid img {{
    width: 49.2%;
    margin: 0;
  }}
  .kpi-strip {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 7px;
    margin: 7px 0 9px 0;
  }}
  .kpi-box {{
    border: 0.8px solid #BFBFBF;
    border-top: 2px solid #111111;
    padding: 6px 8px;
    background: #FAFAFA;
  }}
  .kpi-val {{
    font-size: 13pt;
    font-weight: 700;
    color: #111111;
    line-height: 1.15;
  }}
  .kpi-lbl {{
    font-size: 8.4pt;
    font-weight: 700;
    color: #262626;
    margin-top: 2px;
  }}
  .kpi-sub {{
    font-size: 8pt;
    color: #525252;
    margin-top: 1px;
  }}
  .refs {{
    margin: 4px 0 0 0;
    padding-left: 0;
    list-style: none;
    font-size: 9pt;
    line-height: 1.34;
  }}
  .refs li {{
    padding-left: 22px;
    text-indent: -22px;
    margin-bottom: 3.5px;
    text-align: left;
  }}
</style>
</head>
<body>

<!-- ==================== HALAMAN 1 ==================== -->
<div class="doc-header">
  <p class="doc-kicker">LAPORAN TEKNIS SINGKAT · VISUALISASI DATA DAN INFORMASI · KELOMPOK 8</p>
  <p class="doc-title">NUSASEHAT ANALYTICS</p>
  <p class="doc-subtitle">Dashboard Analitik Interaktif Kesehatan Publik 34 Provinsi Indonesia (2019–2024)<br/>Berbasis Flask, Plotly Python, Modul Tema Kustom, dan Peta Satelit 3D WebGL</p>
</div>

<div class="links-bar">
  <strong>Domain Publik (HTTP 200 OK, tanpa login):</strong>
  <a href="{LIVE_URL}">{LIVE_URL}</a> &nbsp;·&nbsp;
  <strong>Alternatif 2D:</strong> <a href="{LIVE_URL_2D}">/2d</a><br/>
  <strong>Repositori GitHub Publik:</strong>
  <a href="{GITHUB_URL}">{GITHUB_URL}</a>
</div>

<p class="tbl-cap">Daftar Anggota Kelompok 8</p>
<table>
  <thead>
    <tr><th style="width:6%" class="num">No.</th><th style="width:27%">Nama Mahasiswa</th><th style="width:17%">NIM</th><th style="width:50%">Peran Utama</th></tr>
  </thead>
  <tbody>
    {member_rows}
  </tbody>
</table>

<p>
  <strong>Ringkasan Aplikasi.</strong> NusaSehat Analytics menghimpun indikator kesehatan publik 34 provinsi Indonesia periode 2019–2024 ke dalam satu dashboard web terbuka tanpa login: prevalensi stunting balita, <em>Bed Occupancy Rate</em> (BOR) rumah sakit, rasio dokter dan tenaga kesehatan, rasio tempat tidur, angka harapan hidup (UHH), cakupan JKN, serta profil 6 penyakit prioritas. Seluruh angka nasional dan kawasan dihitung dengan rata-rata tertimbang populasi (serta bobot jumlah RS untuk BOR), dilengkapi 5 filter global, 6 jenis grafik interaktif, tabel 34 provinsi yang dapat diurutkan, dan ekspor CSV sesuai filter aktif.
</p>

<div class="kpi-strip">
  <div class="kpi-box">
    <div class="kpi-val">{fmt_id(y24['stunt'])}%</div>
    <div class="kpi-lbl">Stunting Nasional 2024</div>
    <div class="kpi-sub">−{fmt_id(stunt_drop)} pp sejak 2019 · RPJMN 14%</div>
  </div>
  <div class="kpi-box">
    <div class="kpi-val">{fmt_id(y24['bor'])}%</div>
    <div class="kpi-lbl">BOR Rumah Sakit</div>
    <div class="kpi-sub">Rentang ideal 60–85%</div>
  </div>
  <div class="kpi-box">
    <div class="kpi-val">{fmt_id(y24['doc'], 2)}</div>
    <div class="kpi-lbl">Dokter / 1.000 Pddk</div>
    <div class="kpi-sub">{m['below_who_doc']}/34 prov. &lt; WHO 1,00</div>
  </div>
  <div class="kpi-box">
    <div class="kpi-val">{fmt_id(y24['uhh'], 2)} thn</div>
    <div class="kpi-lbl">Harapan Hidup (UHH)</div>
    <div class="kpi-sub">JKN {fmt_id(y24['jkn'])}% · {fmt_int_id(y24['rs'])} RS</div>
  </div>
</div>

<div class="callout">
  <span class="callout-title">Catatan Transparansi &amp; Metodologi Dataset (Semi-Sintetis Terkalibrasi)</span>
  Dataset disusun melalui <code>scripts/build_dataset.py</code> dan tidak ditarik langsung dari API internal Kemenkes. Prevalensi stunting 2019, 2021–2023, serta profil dasar 2023 mengacu pada publikasi SSGI/SKI Kemenkes RI dan BPS; tahun 2020 diinterpolasi linier (karena SSGI 2020 tidak dilaksanakan) dan tahun 2024 merupakan proyeksi tren historis (batas bawah 5,5%). Deret BOR, tenaga medis, dan fasilitas 2019–2024 direkonstruksi dengan <em>seed</em> deterministik (<code>202505</code>), sedangkan tabel 6 penyakit (1.224 baris) dimodelkan sebagai ilustrasi perbandingan antarkawasan. Batas 34 provinsi (BAKOSURTANAL/BIG) serta citra dan elevasi bumi 3D (ESRI, SRTM/GEBCO, NASA Black Marble) merupakan data geospasial asli.
</div>

<!-- ==================== HALAMAN 2 ==================== -->
<div class="page-break"></div>
<h1 class="top-section">1. Arsitektur Sistem dan Alur Data</h1>
<p>
  Sisi server dijalankan menggunakan <strong>Flask</strong> (<code>app.py</code>) pada Vercel Python Runtime yang bersifat <em>stateless</em>. Data disimpan dalam basis data SQLite terindeks (<code>data/nusasehat.db</code>: 204 baris indikator kesehatan dan 1.224 baris penyakit) serta format Apache Parquet, lalu disimpan sementara di memori server memakai <code>@lru_cache</code> pada <code>data_store.py</code>. Untuk mempercepat pemuatan, batas wilayah hanya diunduh sekali melalui <code>/api/geojson</code> (258 KB, cache 24 jam) sehingga setiap perubahan filter ke <code>/api/dashboard?geo_cached=1</code> hanya mengirim sekitar 57 KB JSON.
</p>

<p class="tbl-cap">Tabel 1. Struktur Kode Sumber dan Tugas Tiap Modul</p>
<table>
  <thead>
    <tr><th style="width:19%">Berkas / Modul</th><th style="width:16%">Peran</th><th style="width:65%">Tanggung Jawab Teknis</th></tr>
  </thead>
  <tbody>
    <tr><td><code>app.py</code></td><td>Router Backend</td><td>Menangani 7 endpoint publik: <code>/</code> (peta 3D), <code>/2d</code> (peta 2D), <code>/preview-3d</code>, <code>/api/dashboard</code>, <code>/api/geojson</code>, <code>/api/export.csv</code>, dan <code>/health</code>.</td></tr>
    <tr><td><code>data_store.py</code></td><td>Akses Data</td><td>Membaca Parquet/SQLite, menyimpan cache hasil filter via <code>@lru_cache(maxsize=256)</code>, menyediakan metadata 6 kawasan &amp; 34 provinsi, serta GeoJSON.</td></tr>
    <tr><td><code>charts.py</code></td><td>Visualisasi</td><td>Menyusun 4 KPI tertimbang dan 6 grafik Plotly: Peta Koroplet, Grafik Tren Ganda, Box Plot + Jitter, Scatter OLS, Batang Bertumpuk SDM, dan Heatmap.</td></tr>
    <tr><td><code>theme.py</code></td><td>Tema Kustom</td><td>Mengelola terpusat token Mode Gelap &amp; Terang, katalog 5 metrik, skala warna persentil P95, template Plotly, dan variabel CSS.</td></tr>
    <tr><td><code>dashboard.js</code></td><td>Kontrol Antarmuka</td><td>Mengatur 5 filter global (metrik, tahun, kawasan, provinsi, kategori penyakit), sinkronisasi URL, pembatalan permintaan lama (<code>AbortController</code>), tabel, dan CSV.</td></tr>
    <tr><td><code>archipelago3d.js</code></td><td>Peta 3D WebGL</td><td>Merender peta satelit 3D memakai Three.js <em>single-pass</em> MSAA dan 3 tekstur WebP lokal (599 KB), dengan kontrol Geser/Orbit/Sinema/Atas tanpa mengunci scroll halaman.</td></tr>
  </tbody>
</table>

<p>
  Tata letak halaman dibagi menjadi dua bagian utama: bagian atas menampilkan peta satelit 3D penuh layar bersama panel filter di tepinya, sedangkan bagian bawah memuat 5 grafik Plotly, daftar provinsi ekstrem, dan tabel 34 provinsi. Pengguna pada perangkat tanpa dukungan WebGL dapat berpindah langsung ke rute <code>/2d</code> yang menampilkan peta koroplet 2D Plotly.
</p>

<figure>
  <img src="{img_light}" style="width:94%;" alt="Tampilan Utama Mode Terang 3D" />
  <figcaption>Gambar 1. Antarmuka utama NusaSehat Analytics (Mode Terang) di https://nusasehat-analytics.vercel.app: peta satelit 3D 34 provinsi, 4 kartu KPI interaktif, filter kawasan di kiri, kontrol kamera di kiri bawah, dan bilah filter di bawah.</figcaption>
</figure>

<!-- ==================== HALAMAN 3 ==================== -->
<div class="page-break"></div>
<h1 class="top-section">2. Panduan Desain Tema Kustom (theme.py &amp; atlas.css)</h1>
<p>
  Tema kustom <strong>NusaSehat</strong> dikelola secara terpusat pada <code>theme.py</code>. Fungsi <code>css_variables()</code> menyuntikkan seluruh variabel CSS <code>--ns-*</code> ke <code>templates/index.html</code> (untuk Mode Gelap <code>:root</code> dan Mode Terang <code>html[data-theme="light"]</code>), sementara <code>apply_clinical_layout()</code> menerapkan palet dan tipografi yang sama ke semua grafik Plotly. Skrip pembaca preferensi tema dijalankan sebelum CSS dimuat agar tidak terjadi perubahan warna mendadak saat halaman dibuka (<em>anti-FOUC</em>).
</p>

<p class="tbl-cap">Tabel 2. Panduan Token, Skala Warna, dan Aturan Keterbacaan Tema Kustom</p>
<table>
  <thead>
    <tr><th style="width:17%">Aspek Desain</th><th style="width:24%">Mode Gelap (Default)</th><th style="width:24%">Mode Terang (?theme=light)</th><th style="width:35%">Alasan Penerapan</th></tr>
  </thead>
  <tbody>
    <tr><td><strong>Warna Latar &amp; Kartu</strong></td><td>Biru gelap (<code>#0A131A</code>) dan panel kaca (<code>#0F1B24</code>)</td><td>Abu-abu sangat muda (<code>#F4F8F6</code>) dan kartu putih (<code>#FFFFFF</code>)</td><td>Tidak menggunakan gradien CSS dekoratif agar batas pulau, elevasi 3D, dan garis grafik tetap jelas.</td></tr>
    <tr><td><strong>Kontras Teks</strong></td><td>Teks putih/gading (<code>#F4F8FA</code>) pada latar gelap</td><td>Teks gelap (<code>#0F2420</code>) pada latar terang</td><td>Tidak memakai teks hitam pada blok berwarna; angka pada sel heatmap selalu berwarna putih (<code>#FFFFFF</code>).</td></tr>
    <tr><td><strong>Skala Warna Metrik</strong></td><td>Teal (<code>#1F6E5D</code>) → Oker → Merah Tua (<code>#B9382C</code>)</td><td>Teal (<code>#1F6E5D</code>) → Terakota → Merah Tua (<code>#B9382C</code>)</td><td>Stunting rendah berwarna teal, tinggi berwarna merah. Metrik kapasitas dibatasi persentil P95 agar outlier DKI Jakarta tidak membuat warna 33 provinsi lain tampak terlalu seragam.</td></tr>
    <tr><td><strong>Tipografi</strong></td><td>Plus Jakarta Sans (antarmuka) &amp; IBM Plex Mono (angka)</td><td>Plus Jakarta Sans (antarmuka) &amp; IBM Plex Mono (angka)</td><td>Angka monospace tabular menjaga deretan digit tetap sejajar pada kartu KPI, tooltip, dan tabel 34 provinsi.</td></tr>
    <tr><td><strong>Tata Letak Responsif</strong></td><td>Desktop 1440px, Tablet 960px, Ponsel 390px</td><td>Desktop 1440px, Tablet 960px, Ponsel 390px</td><td>Panel kontrol di tepi peta otomatis tersusun ke bawah pada layar ponsel tanpa perlu geser horizontal.</td></tr>
  </tbody>
</table>

<figure>
  <div class="fig-grid">
    <img src="{img_dark}" alt="Mode Gelap 3D" />
    <img src="{img_focus}" alt="Mode Fokus Provinsi" />
  </div>
  <figcaption>Gambar 2. Kiri: Mode Gelap dengan tampilan lampu kota malam hari (NASA Black Marble) serta penanda ekstrem Bali (6,2%) dan NTT (36,7%). Kanan: Mode sorotan satu provinsi (Kalimantan Tengah, 21,8%) dengan judul satu baris dan kartu ringkasan provinsi di kanan atas.</figcaption>
</figure>

<p>
  Untuk menjaga keterbacaan lintas grafik, tiap kawasan dibedakan dengan kombinasi warna sekaligus bentuk simbol pada diagram pencar (lingkaran untuk Sumatera, belah ketupat untuk Jawa &amp; Bali, persegi untuk Kalimantan, segitiga untuk Sulawesi, bintang untuk Nusa Tenggara, dan heksagon untuk Maluku &amp; Papua). Dengan demikian, kelompok kawasan tetap mudah dikenali meskipun dokumen dicetak hitam-putih atau dibaca pengguna dengan keterbatasan penglihatan warna.
</p>

<!-- ==================== HALAMAN 4 ==================== -->
<div class="page-break"></div>
<h1 class="top-section">3. Tiga Temuan Utama (Key Insights) dari Visualisasi</h1>

<h2>Temuan Utama 1 — Penurunan Stunting Belum Mengejar Target RPJMN 14% dengan Kesenjangan 30,5 pp</h2>
<p>
  Berdasarkan rata-rata tertimbang penduduk, prevalensi stunting nasional turun konsisten dari <strong>{fmt_id(y19['stunt'])}%</strong> (2019) menjadi <strong>{fmt_id(y24['stunt'])}%</strong> (2024), atau berkurang <strong>{fmt_id(stunt_drop)} pp</strong> (sekitar 1,5 pp per tahun). Laju penurunan tersebut belum cukup mengejar target RPJMN 14,0% pada 2024 (masih <strong>{fmt_id(y24['stunt'] - 14.0)} pp</strong> di atas target). Sementara itu, BOR rumah sakit kembali pulih ke <strong>{fmt_id(y24['bor'])}%</strong> — berada dalam rentang ideal Kemenkes 60–85% — setelah sempat turun pada 2020 ({fmt_id(m['yearly'][1]['bor'])}%) dan melonjak saat puncak pandemi 2021 ({fmt_id(m['yearly'][2]['bor'])}%).
</p>
<p>
  Rata-rata nasional tersebut menutupi kesenjangan antarprovinsi yang lebar: selisih antara provinsi tertinggi (<strong>{t0['province']}, {fmt_id(t0['stunting_pct'])}%</strong>) dan terendah (<strong>{b0['province']}, {fmt_id(b0['stunting_pct'])}%</strong>) mencapai <strong>{fmt_id(gap_24)} pp</strong> (hampir enam kali lipat). Pada saat yang sama, jumlah absolut balita stunting terbesar tetap berada di tiga provinsi berpenduduk paling padat: <strong>{jabar['province']}</strong> ({fmt_id(jabar['population_million'], 2)} juta jiwa; stunting {fmt_id(jabar['stunting_pct'])}%), <strong>{jatim['province']}</strong> ({fmt_id(jatim['population_million'], 2)} juta; {fmt_id(jatim['stunting_pct'])}%), dan <strong>{jateng['province']}</strong> ({fmt_id(jateng['population_million'], 2)} juta; {fmt_id(jateng['stunting_pct'])}%).
</p>

<p class="tbl-cap">Tabel 3. Perkembangan Indikator Kesehatan Nasional Tertimbang (2019–2024)</p>
<table>
  <thead>
    <tr><th class="num">Tahun</th><th class="num">Stunting</th><th class="num">BOR RS</th><th class="num">Dokter/1rb</th><th class="num">TT/1rb</th><th class="num">UHH (Thn)</th><th class="num">JKN</th><th class="num">Total RS</th></tr>
  </thead>
  <tbody>
    {yearly_rows}
  </tbody>
</table>

<figure>
  <img src="{img_trend}" style="width:98%;" alt="Tren Stunting dan BOR serta Peringkat Provinsi Ekstrem" />
  <figcaption>Gambar 3. Grafik tren ganda Stunting (%) terhadap target RPJMN 14% dan BOR RS (%) terhadap rentang ideal Kemenkes 60–85% (kiri), berdampingan dengan daftar peringkat provinsi ekstrem 2024 (kanan).</figcaption>
</figure>

<!-- ==================== HALAMAN 5 ==================== -->
<div class="page-break"></div>
<h2 style="margin-top:0;">Temuan Utama 2 — Defisit Dokter Meluas ({m['below_who_doc']}/34 Provinsi &lt; WHO 1,00) Berkorelasi Negatif dengan Stunting</h2>
<p>
  Ketimpangan tenaga kesehatan paling tajam terlihat pada rasio dokter per 1.000 penduduk. Pada 2024, <strong>{m['below_who_doc']} dari 34 provinsi</strong> masih berada di bawah standar minimum WHO (1,00 dokter per 1.000 penduduk). Hanya tiga provinsi yang melampaui ambang tersebut, yaitu <strong>{above_str}</strong>. Sebaliknya, rasio tempat tidur rawat inap relatif lebih merata karena hanya <strong>{m['below_who_bed']} provinsi</strong> (Nusa Tenggara Timur, 0,97/1.000) yang berada di bawah 1,00.
</p>
<p>
  Diagram pencar pada Gambar 4 menghasilkan koefisien korelasi Pearson <strong>r = {fmt_id(m['corr'], 2)}</strong> antara rasio dokter dan prevalensi stunting (2024). Arah negatif moderat ini menunjukkan kecenderungan stunting lebih tinggi pada provinsi yang kekurangan dokter. Meski begitu, korelasi statistik tidak otomatis membuktikan hubungan sebab-akibat tunggal karena faktor sanitasi, air bersih, kemiskinan, dan pola asuh juga berperan besar.
</p>

<figure>
  <img src="{img_box}" style="width:98%;" alt="Box Plot Kawasan dan Scatter Plot Dokter vs Stunting" />
  <figcaption>Gambar 4. Box plot sebaran stunting antarkawasan 2019–2024 (kiri) memperlihatkan median Nusa Tenggara (36,0%) jauh di atas Jawa &amp; Bali (19,9%), serta diagram pencar rasio dokter vs stunting 2024 dengan garis regresi OLS dan ambang WHO 1,00 (kanan).</figcaption>
</figure>

<h2>Temuan Utama 3 — Ketimpangan Dokter Spesialis ({fmt_id(sp_ratio, 1)}×) dan Perbedaan Pola Penyakit Antarkawasan</h2>
<p>
  Rincian 4 jenis tenaga kesehatan per 10.000 penduduk pada Gambar 5 menunjukkan bahwa kepadatan total tertinggi justru berada di <strong>Sulawesi ({fmt_id(sul_tot)}/10.000)</strong> dibanding Jawa &amp; Bali ({fmt_id(jb_tot)}/10.000) karena besarnya jumlah perawat dan bidan dibanding populasi. Sebaliknya, sebaran <strong>dokter spesialis</strong> timpang tajam: Jawa &amp; Bali memiliki <strong>{fmt_id(jb_sp, 2)} spesialis per 10.000 penduduk</strong>, sekitar <strong>{fmt_id(sp_ratio, 1)} kali lipat</strong> Nusa Tenggara ({fmt_id(nt_sp, 2)}/10.000).
</p>

<figure>
  <img src="{img_wf}" style="width:98%;" alt="Komposisi Tenaga Kesehatan dan Heatmap 6 Penyakit" />
  <figcaption>Gambar 5. Komposisi 4 jenis tenaga kesehatan per 10.000 penduduk (kiri) dan heatmap 6 penyakit prioritas × 6 kawasan dengan normalisasi warna per baris serta nilai aktual tercetak pada tiap sel (kanan).</figcaption>
</figure>

<!-- ==================== HALAMAN 6 ==================== -->
<div class="page-break"></div>
<p style="margin-top:0;">
  Pada sisi kanan Gambar 5, matriks 6 penyakit (dinormalisasi per baris agar perbedaan satuan <code>%</code>, <code>/1.000</code>, dan <code>/10.000</code> tetap sebanding) memperlihatkan pola beban ganda antarkawasan: penyakit tidak menular (Hipertensi hingga 35,0% di Kalimantan dan Diabetes Melitus 13,6% di Jawa &amp; Bali) lebih menonjol di wilayah barat dan tengah, sedangkan penyakit menular berbasis lingkungan (ISPA, Diare Balita, dan TB Paru) lebih tinggi di Nusa Tenggara serta Maluku &amp; Papua. Sesuai catatan metodologi pada Halaman 1, tabel 6 penyakit ini merupakan hasil pemodelan terkalibrasi sehingga berfungsi sebagai ilustrasi perbandingan antarkawasan, bukan pengganti data surveilans klinis resmi.
</p>

<h1>4. Keterbatasan, Rekomendasi, dan Sitasi Sumber Dataset</h1>
<ul>
  <li><strong>Keterbatasan Sistem &amp; Data:</strong> Sebagian deret tahunan (stunting 2020/2024, rekonstruksi BOR/SDM 2019–2024, dan matriks 6 penyakit) bersifat semi-sintetis terkalibrasi; data masih diagregasi pada 34 provinsi pra-pemekaran Papua (belum mencakup 514 kabupaten/kota); dan tampilan utama 3D memerlukan dukungan WebGL (tersedia rute <code>/2d</code> untuk perangkat tanpa WebGL).</li>
  <li><strong>Prioritas Ganda Penanganan Stunting:</strong> Program intervensi gizi perlu menyasar dua kelompok sekaligus — provinsi dengan prevalensi tinggi (NTT 36,7%, Sulawesi Tenggara 29,7%, Aceh 28,5%, Sulawesi Barat 28,4%) untuk menekan disparitas, serta provinsi padat penduduk (Jawa Barat, Jawa Timur, Jawa Tengah) untuk menurunkan jumlah absolut balita stunting.</li>
  <li><strong>Pemerataan Dokter Spesialis &amp; Integrasi Data Langsung:</strong> Kesenjangan dokter spesialis sebesar 3,8× antara Jawa–Bali dan Nusa Tenggara memerlukan skema penugasan khusus disertai insentif serta penguatan rujukan telemedisin RS daerah. Pada tahap pengembangan lanjut, skrip generator lokal sebaiknya diganti dengan alur integrasi data (ETL) langsung dari portal Satu Data Kesehatan Kemenkes dan Web API BPS untuk 38 provinsi.</li>
</ul>

<h2>Sitasi Sumber Dataset Resmi</h2>
<ul class="refs">
  <li>[1] Badan Kebijakan Pembangunan Kesehatan (BKPK), Kementerian Kesehatan RI. (2020–2023). <em>Buku Saku Hasil Survei Status Gizi Indonesia (SSGI) 2019, 2021, dan 2022</em>. Jakarta: Kemenkes RI.</li>
  <li>[2] Badan Kebijakan Pembangunan Kesehatan (BKPK), Kementerian Kesehatan RI. (2024). <em>Survei Kesehatan Indonesia (SKI) 2023 Dalam Angka</em>. Jakarta: Kemenkes RI.</li>
  <li>[3] Kementerian Kesehatan RI. (2020–2024). <em>Profil Kesehatan Indonesia Tahun 2019–2023</em> (BOR RS, fasilitas pelayanan, dan rasio SDM kesehatan). Jakarta: Pusat Data dan Teknologi Informasi.</li>
  <li>[4] Badan Pusat Statistik (BPS). (2020–2024). <em>Profil Statistik Kesehatan</em> dan <em>Statistik Indonesia</em> (jumlah penduduk, angka harapan hidup, cakupan JKN). Jakarta: BPS RI.</li>
  <li>[5] World Health Organization (WHO). <em>Global Health Observatory — Medical Doctors Density Benchmark</em> (standar minimum 1,00 dokter per 1.000 penduduk).</li>
  <li>[6] BAKOSURTANAL / Badan Informasi Geospasial (BIG). <em>Peta Batas Administrasi 34 Provinsi Indonesia Skala 1 : 250.000</em>; serta citra dasar ESRI World Imagery, elevasi SRTM/GEBCO (AWS Terrarium), dan NASA Black Marble.</li>
</ul>

</body>
</html>
"""
    return doc_html


def main() -> None:
    metrics = compute_metrics()
    doc_html = build_html(metrics)

    plain_text = re.sub(r"<[^>]+>", " ", doc_html)
    hits = [f"{pat} -> '{m.group(0)}'" for pat in FORBIDDEN_PATTERNS if (m := re.search(pat, plain_text, re.IGNORECASE))]
    if hits:
        raise ValueError(f"Ditemukan frasa AI-slop pada laporan PDF: {hits}")

    header_tpl = (
        '<div style="width:100%;font-family:\'Times New Roman\',serif;font-size:8pt;'
        'font-style:italic;color:#525252;text-align:right;padding:0 18mm 3px 18mm;'
        'border-bottom:0.5px solid #CCCCCC;margin:0 0 0 0;">'
        'NusaSehat Analytics — Laporan Teknis Singkat (Kelompok 8)</div>'
    )
    footer_tpl = (
        '<div style="width:100%;font-family:\'Times New Roman\',serif;font-size:8pt;'
        'color:#525252;text-align:right;padding:3px 18mm 0 18mm;">'
        'Halaman <span class="pageNumber"></span> dari <span class="totalPages"></span></div>'
    )

    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True, channel="chrome")
        except Exception:
            browser = p.chromium.launch(headless=True, channel="msedge")
        page = browser.new_page()
        page.set_content(doc_html, wait_until="load")
        page.pdf(
            path=str(OUTPUT_PDF),
            format="A4",
            print_background=True,
            display_header_footer=True,
            header_template=header_tpl,
            footer_template=footer_tpl,
            margin={"top": "18mm", "bottom": "18mm", "left": "18mm", "right": "18mm"},
        )
        browser.close()

    # Optimasi struktur PDF agar ukuran file selalu aman di bawah batas 1 MB LMS
    tmp_pdf = OUTPUT_PDF.with_suffix(".tmp.pdf")
    raw_doc = pymupdf.open(OUTPUT_PDF)
    raw_doc.save(tmp_pdf, garbage=4, deflate=True, clean=True)
    raw_doc.close()
    tmp_pdf.replace(OUTPUT_PDF)

    # Verifikasi halaman <= 6, ukuran < 1 MB, dan tautan klik PDF aktif
    pdf_doc = pymupdf.open(OUTPUT_PDF)
    page_count = len(pdf_doc)
    links = []
    preview_dir = Path(r"C:\Users\jayoy\.gemini\antigravity\brain\d69627f7-ab5d-412e-9e9d-0e2cf4a3584c\scratch\pdf_pages")
    preview_dir.mkdir(parents=True, exist_ok=True)
    for old in preview_dir.glob("*.png"):
        old.unlink()
    for i, pg in enumerate(pdf_doc):
        pg_links = [l.get("uri") for l in pg.get_links() if l.get("uri")]
        links.extend(pg_links)
        pg.get_pixmap(dpi=120).save(preview_dir / f"page_{i+1}.png")
        print(f"  Page {i+1}: chars={len(pg.get_text().strip())}, links={pg_links}")
    pdf_doc.close()

    size_bytes = OUTPUT_PDF.stat().st_size
    print(f"OK PDF: {OUTPUT_PDF} ({size_bytes:,} bytes / {size_bytes/1024:.1f} KB) | Pages={page_count} | Links={len(links)}")
    norm_links = {u.rstrip("/") for u in links}
    assert page_count <= 6, f"PDF melebihi batas 6 halaman: {page_count} halaman!"
    assert size_bytes < 1_000_000, f"PDF masih >= 1 MB ({size_bytes:,} bytes)!"
    assert LIVE_URL in norm_links and LIVE_URL_2D in norm_links and GITHUB_URL in norm_links, (
        f"Tautan klik tidak lengkap: {links}"
    )
    print("Anti-slop check: 0 forbidden phrases detected. Page count & clickable links VERIFIED!")


if __name__ == "__main__":
    main()
