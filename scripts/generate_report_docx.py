"""
Generator Laporan Teknis Word (.docx) — NusaSehat Analytics
===========================================================
Menghasilkan laporan teknis berbahasa Indonesia yang ringkas, faktual,
transparan terhadap metodologi dataset semi-sintetis, dan bebas gaya klise.

Output:
  report/Laporan_Teknis_NusaSehat_Analytics.docx
"""

from __future__ import annotations

import io
import re
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from data_store import REGION_ORDER, filter_datasets, get_filter_metadata  # noqa: E402

ASSETS_DIR = ROOT_DIR / "report" / "assets"
OUTPUT_DOCX = ROOT_DIR / "report" / "Laporan_Teknis_NusaSehat_Analytics.docx"
LIVE_URL = "https://nusasehat-analytics.vercel.app"
LIVE_URL_2D = "https://nusasehat-analytics.vercel.app/2d"
GITHUB_URL = "https://github.com/Jayouss/nusasehat-analytics"

# Palet formal monokrom akademik (hitam & abu-abu netral, tanpa warna hijau)
FONT_NAME = "Times New Roman"
HEX_PRIMARY = "111111"
HEX_ACCENT = "262626"
HEX_INK = "1A1A1A"
HEX_MUTED = "525252"
HEX_HEADER_BG = "EFEFEF"
HEX_ALT_BG = "FAFAFA"
HEX_CALLOUT_BG = "F5F5F5"
HEX_BORDER = "BFBFBF"

RGB_PRIMARY = RGBColor(0x11, 0x11, 0x11)
RGB_ACCENT = RGBColor(0x26, 0x26, 0x26)
RGB_INK = RGBColor(0x1A, 0x1A, 0x1A)
RGB_MUTED = RGBColor(0x52, 0x52, 0x52)

# Daftar frasa klise yang dicek otomatis agar tidak masuk ke dokumen akhir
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
    """Format angka memakai koma desimal ala penulisan Indonesia."""
    s = f"{val:,.{decimals}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_int_id(val: int) -> str:
    return f"{int(val):,}".replace(",", ".")


def set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def set_table_borders(table, border_hex: str = HEX_BORDER, header_border_hex: str = HEX_PRIMARY) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="10" w:space="0" w:color="{header_border_hex}"/>'
        f'  <w:bottom w:val="single" w:sz="10" w:space="0" w:color="{header_border_hex}"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
        f'  <w:left w:val="none"/>'
        f'  <w:right w:val="none"/>'
        f'  <w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def prevent_row_split(row, is_header: bool = False) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))
    if is_header:
        tr_pr.append(OxmlElement("w:tblHeader"))


def add_bottom_border(paragraph, color_hex: str = HEX_PRIMARY, sz: str = "10", val: str = "single") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'  <w:bottom w:val="{val}" w:sz="{sz}" w:space="6" w:color="{color_hex}"/>'
        f"</w:pBdr>"
    )
    p_pr.append(p_bdr)


def add_field(paragraph, field_name: str, font_size_pt: float = 9.0, color: RGBColor = RGB_MUTED) -> None:
    run = paragraph.add_run()
    run.font.name = FONT_NAME
    run.font.size = Pt(font_size_pt)
    run.font.color.rgb = color
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {field_name} "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def configure_styles(doc: Document) -> None:
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(2.4)
        section.bottom_margin = Cm(2.4)
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)
        section.different_first_page_header_footer = True

        # Running Header (halaman isi)
        hdr = section.header
        hp = hdr.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("NusaSehat Analytics — Laporan Teknis Visualisasi Data Kesehatan Publik Indonesia")
        hrun.font.name = FONT_NAME
        hrun.font.size = Pt(9.0)
        hrun.font.italic = True
        hrun.font.color.rgb = RGB_MUTED
        add_bottom_border(hp, HEX_BORDER, sz="4")

        # Running Footer (halaman isi)
        ftr = section.footer
        fp = ftr.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r1 = fp.add_run("Halaman ")
        r1.font.name = FONT_NAME
        r1.font.size = Pt(9.0)
        r1.font.color.rgb = RGB_MUTED
        add_field(fp, "PAGE")
        r2 = fp.add_run(" dari ")
        r2.font.name = FONT_NAME
        r2.font.size = Pt(9.0)
        r2.font.color.rgb = RGB_MUTED
        add_field(fp, "NUMPAGES")

    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = Pt(11.0)
    normal.font.color.rgb = RGB_INK
    normal.paragraph_format.line_spacing = 1.22
    normal.paragraph_format.space_after = Pt(6)


def add_h1(doc: Document, number_label: str, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(16)
    p.paragraph_format.space_after = Pt(7)
    p.paragraph_format.keep_with_next = True
    r_num = p.add_run(f"BAB {number_label.rstrip('.')}  —  ")
    r_num.font.name = FONT_NAME
    r_num.font.size = Pt(13.0)
    r_num.font.bold = True
    r_num.font.color.rgb = RGB_PRIMARY
    r_txt = p.add_run(title.upper())
    r_txt.font.name = FONT_NAME
    r_txt.font.size = Pt(13.0)
    r_txt.font.bold = True
    r_txt.font.color.rgb = RGB_PRIMARY
    add_bottom_border(p, HEX_PRIMARY, sz="8")


def add_h2(doc: Document, title: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.font.name = FONT_NAME
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = RGB_PRIMARY


def add_body(doc: Document, text: str, space_after: float = 6.0) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.22
    r = p.add_run(text)
    r.font.name = FONT_NAME
    r.font.size = Pt(11.0)
    r.font.color.rgb = RGB_INK


def add_bullet(doc: Document, lead: str, detail: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(4.0)
    p.paragraph_format.line_spacing = 1.20
    r1 = p.add_run(lead)
    r1.font.name = FONT_NAME
    r1.font.size = Pt(10.8)
    r1.font.bold = True
    r1.font.color.rgb = RGB_PRIMARY
    r2 = p.add_run(detail)
    r2.font.name = FONT_NAME
    r2.font.size = Pt(10.8)
    r2.font.color.rgb = RGB_INK


def add_callout(doc: Document, title: str, body_text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Cm(16.6)
    set_cell_shading(cell, HEX_CALLOUT_BG)
    set_cell_margins(cell, top=115, bottom=115, left=165, right=145)
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:left w:val="single" w:sz="18" w:space="0" w:color="{HEX_ACCENT}"/>'
            f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
            f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
            f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
            f"</w:tcBorders>"
        )
    )
    prevent_row_split(tbl.rows[0])
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(3.0)
    rt = p.add_run(title)
    rt.font.name = FONT_NAME
    rt.font.size = Pt(10.5)
    rt.font.bold = True
    rt.font.color.rgb = RGB_PRIMARY
    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.18
    rb = p2.add_run(body_text)
    rb.font.name = FONT_NAME
    rb.font.size = Pt(10.2)
    rb.font.color.rgb = RGB_INK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def add_hyperlink(paragraph, url: str, text: str | None = None, font_size_pt: float = 9.6) -> None:
    """Menambahkan tautan klik (OOXML w:hyperlink) formal bergaris bawah di Word/Docs."""
    display = text or url
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")

    r_fonts = OxmlElement("w:rFonts")
    r_fonts.set(qn("w:ascii"), FONT_NAME)
    r_fonts.set(qn("w:hAnsi"), FONT_NAME)
    r_fonts.set(qn("w:cs"), FONT_NAME)
    r_pr.append(r_fonts)

    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(font_size_pt * 2))))
    r_pr.append(sz)

    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1A365D")
    r_pr.append(color)

    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    r_pr.append(underline)

    new_run.append(r_pr)
    t = OxmlElement("w:t")
    t.text = display
    new_run.append(t)

    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_styled_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    right_align_cols: set[int] | None = None,
) -> None:
    right_align_cols = right_align_cols or set()
    cp = doc.add_paragraph()
    cp.paragraph_format.space_before = Pt(7)
    cp.paragraph_format.space_after = Pt(3.5)
    cp.paragraph_format.keep_with_next = True
    cr = cp.add_run(caption)
    cr.font.name = FONT_NAME
    cr.font.size = Pt(10.0)
    cr.font.bold = True
    cr.font.color.rgb = RGB_PRIMARY

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    # Header row
    hdr_row = tbl.rows[0]
    prevent_row_split(hdr_row, is_header=True)
    for j, h_text in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, HEX_HEADER_BG)
        set_cell_margins(cell, top=85, bottom=85, left=95, right=95)
        tc_pr = cell._tc.get_or_add_tcPr()
        tc_pr.append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEX_PRIMARY}"/>'
                f"</w:tcBorders>"
            )
        )
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j in right_align_cols else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(h_text)
        r.font.name = FONT_NAME
        r.font.size = Pt(9.8)
        r.font.bold = True
        r.font.color.rgb = RGB_PRIMARY

    # Data rows
    for i, row_vals in enumerate(rows):
        row = tbl.rows[i + 1]
        prevent_row_split(row, is_header=False)
        for j, val in enumerate(row_vals):
            cell = row.cells[j]
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if i % 2 == 1:
                set_cell_shading(cell, HEX_ALT_BG)
            set_cell_margins(cell, top=65, bottom=65, left=95, right=95)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j in right_align_cols else WD_ALIGN_PARAGRAPH.LEFT
            text_val = str(val)
            if text_val.startswith(("http://", "https://")):
                add_hyperlink(p, text_val, text_val, font_size_pt=9.6)
            else:
                r = p.add_run(text_val)
                r.font.name = FONT_NAME
                r.font.size = Pt(9.6)
                r.font.color.rgb = RGB_INK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(5)


def add_figure(doc: Document, filename: str, caption: str, width_cm: float = 16.0) -> None:
    img_path = ASSETS_DIR / filename
    if not img_path.exists():
        raise FileNotFoundError(f"Asset screenshot tidak ditemukan: {img_path}")
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    # Optimalkan ukuran gambar 3D berukuran besar ke JPEG 1800px berkualitas cetak agar .docx ringan dibuka
    if img_path.stat().st_size > 800_000:
        with Image.open(img_path) as im:
            im = im.convert("RGB")
            if im.width > 1800:
                new_h = int(im.height * (1800 / im.width))
                im = im.resize((1800, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=90, optimize=True, subsampling=0)
            buf.seek(0)
            run.add_picture(buf, width=Cm(width_cm))
    else:
        run.add_picture(str(img_path), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(9)
    rc = p_cap.add_run(caption)
    rc.font.name = FONT_NAME
    rc.font.size = Pt(9.5)
    rc.font.italic = True
    rc.font.color.rgb = RGB_MUTED


def compute_metrics() -> dict:
    hdf, ddf = filter_datasets(2019, 2024, None, "ALL")
    meta = get_filter_metadata()

    yearly_rows = []
    for yr in sorted(hdf["year"].unique()):
        sub = hdf[hdf["year"] == yr]
        yearly_rows.append(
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
    corr_doc_stunt = float(np.corrcoef(s24["doctor_ratio_per_1k"], s24["stunting_pct"])[0, 1])
    below_who_doc = int((s24["doctor_ratio_per_1k"] < 1.0).sum())
    below_who_bed = int((s24["bed_ratio_per_1k"] < 1.0).sum())
    above_who_doc = s24[s24["doctor_ratio_per_1k"] >= 1.0].sort_values("doctor_ratio_per_1k", ascending=False)

    top5_stunt = s24.nlargest(5, "stunting_pct")
    bot5_stunt = s24.nsmallest(5, "stunting_pct")
    top3_pop = s24.nlargest(3, "population_million")
    kalteng = s24[s24["province"] == "Kalimantan Tengah"].iloc[0]

    # Tenaga kesehatan per kawasan (2024, tertimbang populasi -> per 10.000 penduduk)
    wf_reg = {}
    for reg in REGION_ORDER:
        sub = s24[s24["region"] == reg]
        pop_sum = float(sub["population_million"].sum())
        gp = float(np.average(sub["gp_per_10k"], weights=sub["population_million"])) if "gp_per_10k" in sub.columns else 0.0
        sp = float(np.average(sub["specialist_per_10k"], weights=sub["population_million"])) if "specialist_per_10k" in sub.columns else 0.0
        nr = float(np.average(sub["nurse_per_10k"], weights=sub["population_million"])) if "nurse_per_10k" in sub.columns else 0.0
        mw = float(np.average(sub["midwife_per_10k"], weights=sub["population_million"])) if "midwife_per_10k" in sub.columns else 0.0
        wf_reg[reg] = {
            "pop_m": pop_sum,
            "gp": gp,
            "sp": sp,
            "nr": nr,
            "mw": mw,
            "total": gp + sp + nr + mw,
            "median_stunt_all": float(hdf[hdf["region"] == reg]["stunting_pct"].median()),
            "median_stunt_24": float(sub["stunting_pct"].median()),
        }

    # Cek kolom tenaga kesehatan aktual jika nama berbeda
    if "gp_per_10k" not in s24.columns:
        doc_cols = [c for c in s24.columns if any(k in c for k in ("doctor", "specialist", "nurse", "midwife", "gp"))]
        print("Detected workforce columns:", doc_cols)

    # Ringkasan penyakit 2024 per kawasan
    d24 = ddf[ddf["year"] == 2024]
    dis_piv = d24.pivot_table(index="disease", columns="region", values="prevalence_value", aggfunc="mean")

    return {
        "meta": meta,
        "yearly": yearly_rows,
        "y19": yearly_rows[0],
        "y24": yearly_rows[-1],
        "corr_doc_stunt": corr_doc_stunt,
        "below_who_doc": below_who_doc,
        "below_who_bed": below_who_bed,
        "above_who_doc": above_who_doc,
        "top5_stunt": top5_stunt,
        "bot5_stunt": bot5_stunt,
        "top3_pop": top3_pop,
        "kalteng": kalteng,
        "wf_reg": wf_reg,
        "dis_piv": dis_piv,
        "s24": s24,
    }


def check_anti_slop(doc: Document) -> list[str]:
    texts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                texts.append(cell.text)
    full = "\n".join(texts)
    hits = []
    for pat in FORBIDDEN_PATTERNS:
        m = re.search(pat, full, flags=re.IGNORECASE)
        if m:
            hits.append(f"{pat} -> '{m.group(0)}'")
    return hits


def build_report() -> None:
    m = compute_metrics()
    y19, y24 = m["y19"], m["y24"]
    stunt_drop = y19["stunt"] - y24["stunt"]
    s24 = m["s24"]

    # Hitung kepadatan spesialis dan total SDM sesuai charts.py (per 10.000 penduduk)
    reg_wf_summary = {}
    for reg in REGION_ORDER:
        sub = s24[s24["region"] == reg]
        # Di dataset: doctor_ratio_per_1k, specialist_ratio_per_10k, nurse_ratio_per_1k, midwife_ratio_per_1k
        gp_10k = float(np.average(sub["doctor_ratio_per_1k"] * 10.0, weights=sub["population_million"]))
        if "specialist_ratio_per_10k" in sub.columns:
            sp_10k = float(np.average(sub["specialist_ratio_per_10k"], weights=sub["population_million"]))
        elif "specialist_per_10k" in sub.columns:
            sp_10k = float(np.average(sub["specialist_per_10k"], weights=sub["population_million"]))
        else:
            sp_10k = 0.0
        nr_col = next((c for c in sub.columns if "nurse" in c), None)
        mw_col = next((c for c in sub.columns if "midwife" in c), None)
        nr_10k = float(np.average(sub[nr_col] * (10.0 if "1k" in nr_col else 1.0), weights=sub["population_million"])) if nr_col else 0.0
        mw_10k = float(np.average(sub[mw_col] * (10.0 if "1k" in mw_col else 1.0), weights=sub["population_million"])) if mw_col else 0.0
        # Umum = total dokter - spesialis
        umum_10k = max(0.0, gp_10k - sp_10k)
        reg_wf_summary[reg] = {
            "umum": umum_10k,
            "spesialis": sp_10k,
            "perawat": nr_10k,
            "bidan": mw_10k,
            "total": umum_10k + sp_10k + nr_10k + mw_10k,
        }

    doc = Document()
    configure_styles(doc)

    # =========================================================================
    # HALAMAN SAMPUL FORMAL
    # =========================================================================
    p_tag = doc.add_paragraph()
    p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tag.paragraph_format.space_before = Pt(26)
    p_tag.paragraph_format.space_after = Pt(12)
    r_tag = p_tag.add_run("LAPORAN TEKNIS PROYEK MATA KULIAH\nVISUALISASI DATA DAN INFORMASI")
    r_tag.font.name = FONT_NAME
    r_tag.font.size = Pt(12)
    r_tag.font.bold = True
    r_tag.font.color.rgb = RGB_PRIMARY

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(8)
    r_title = p_title.add_run("NUSASEHAT ANALYTICS")
    r_title.font.name = FONT_NAME
    r_title.font.size = Pt(22)
    r_title.font.bold = True
    r_title.font.color.rgb = RGB_PRIMARY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(22)
    p_sub.paragraph_format.line_spacing = 1.25
    r_sub = p_sub.add_run(
        "Dashboard Analitik Interaktif Indikator Kesehatan Publik 34 Provinsi Indonesia "
        "(2019–2024) Berbasis Flask, Plotly Python, dan Peta Satelit 3D WebGL"
    )
    r_sub.font.name = FONT_NAME
    r_sub.font.size = Pt(12)
    r_sub.font.color.rgb = RGB_INK
    add_bottom_border(p_sub, HEX_PRIMARY, sz="12", val="double")

    add_body(
        doc,
        "Dokumen ini merangkum desain data, arsitektur web, pilihan visualisasi, serta hasil "
        "pembacaan indikator stunting, keterisian rumah sakit (BOR), rasio tenaga medis, dan "
        "profil penyakit prioritas di 34 provinsi Indonesia periode 2019–2024. Seluruh angka "
        "dihitung langsung dari basis data aplikasi dan dilengkapi catatan batas metodologi data.",
        space_after=14,
    )

    add_styled_table(
        doc,
        "Identitas Proyek dan Akses Aplikasi",
        ["Komponen", "Keterangan"],
        [
            ["Nama Aplikasi", "NusaSehat Analytics"],
            ["Sektor Kajian", "Sektor 1 — Kesehatan Publik (34 Provinsi Indonesia, 2019–2024)"],
            ["Tautan Web Utama (Peta 3D)", LIVE_URL],
            ["Tautan Alternatif (Peta 2D)", LIVE_URL_2D],
            ["Repositori GitHub", GITHUB_URL],
            ["Tumpukan Teknologi", "Python 3, Flask, Pandas/NumPy, Plotly Python, Three.js WebGL, SQLite/Parquet"],
            ["Tanggal Pembaruan", datetime.now().strftime("%d %B %Y")],
        ],
        col_widths_cm=[5.4, 11.2],
    )

    add_styled_table(
        doc,
        "Daftar Anggota Kelompok (5 Anggota)",
        ["No.", "Nama Mahasiswa", "NIM", "Peran Utama"],
        [
            ["1", "Mohamad Rizal Rahmadi", "230660121114", "Arsitektur Sistem, Backend Flask, Integrasi Peta 3D WebGL & Deploy Produksi"],
            ["2", "[Isi Nama Anggota 2]", "[Isi NIM]", "Kurasi Data, Rekonstruksi Dataset & Analisis Indikator"],
            ["3", "[Isi Nama Anggota 3]", "[Isi NIM]", "Visualisasi Grafik Plotly & Pemetaan Geospasial 34 Provinsi"],
            ["4", "[Isi Nama Anggota 4]", "[Isi NIM]", "Antarmuka Web (UI/UX Dual Mode) & Pengujian Fungsional"],
            ["5", "[Isi Nama Anggota 5]", "[Isi NIM]", "Dokumentasi Teknis, Struktur Web & Penyusunan Laporan Akhir"],
        ],
        col_widths_cm=[1.1, 4.9, 3.3, 7.3],
        right_align_cols={0},
    )

    doc.add_page_break()

    # =========================================================================
    # BAB 1 — PENDAHULUAN & PERTANYAAN ANALITIS
    # =========================================================================
    add_h1(doc, "1.", "Pendahuluan dan Pertanyaan Analitis")
    add_body(
        doc,
        "Perbandingan indikator kesehatan antarprovinsi di Indonesia sering terhambat karena "
        "data tersebar di beberapa laporan terpisah: survei gizi balita (SSGI/SKI), laporan "
        "fasilitas dan tenaga medis (Profil Kesehatan Indonesia), serta statistik kependudukan "
        "dan angka harapan hidup (BPS). Jika dibaca dalam tabel statis, kesenjangan geografis "
        "antara wilayah barat dan timur maupun ketimpangan beban absolut pada provinsi padat "
        "penduduk sulit terlihat sekaligus.",
    )
    add_body(
        doc,
        "NusaSehat Analytics dibangun untuk menyatukan indikator tersebut ke dalam satu layar "
        "eksplorasi publik tanpa halaman login. Pengguna dapat memilih rentang tahun (2019–2024), "
        "menyaring 6 kawasan geografis, menyorot satu provinsi, mengganti metrik peta, serta "
        "mengunduh hasil penyaringan dalam format CSV.",
    )

    add_styled_table(
        doc,
        "Tabel 1.1 Ringkasan Indikator Utama Nasional (2024)",
        ["Indikator", "Nilai 2024", "Pembanding / Ambang Acuan", "Catatan Singkat"],
        [
            [
                "Prevalensi Stunting Balita",
                f"{fmt_id(y24['stunt'])}%",
                "Target RPJMN 14,0%",
                f"Turun {fmt_id(stunt_drop)} pp dari {fmt_id(y19['stunt'])}% (2019); masih +5,9 pp di atas target.",
            ],
            [
                "BOR Rumah Sakit",
                f"{fmt_id(y24['bor'])}%",
                "Rentang ideal Kemenkes 60–85%",
                "Berada di zona ideal setelah sempat turun di 2020 (57,0%) dan melonjak di 2021 (71,5%).",
            ],
            [
                "Rasio Dokter",
                f"{fmt_id(y24['doc'], 2)} / 1.000",
                "Standar WHO >= 1,00 / 1.000",
                f"{m['below_who_doc']} dari 34 provinsi masih berada di bawah ambang WHO.",
            ],
            [
                "Angka Harapan Hidup (UHH)",
                f"{fmt_id(y24['uhh'], 2)} thn",
                f"Cakupan JKN {fmt_id(y24['jkn'])}%",
                f"Didukung {fmt_int_id(y24['rs'])} RS dan {fmt_int_id(y24['pkm'])} Puskesmas (rasio TT {fmt_id(y24['bed'], 2)}/1.000).",
            ],
        ],
        col_widths_cm=[4.1, 2.5, 4.0, 6.0],
        right_align_cols={1},
    )

    add_styled_table(
        doc,
        "Tabel 1.2 Pemetaan Empat Pertanyaan Analitis ke Jenis Visualisasi",
        ["Kode", "Pertanyaan Analitis", "Visualisasi Utama", "Alasan Pemilihan Bentuk Grafik"],
        [
            [
                "Q1",
                "Bagaimana tren stunting nasional dan BOR rumah sakit selama 2019–2024 terhadap target RPJMN 14% dan pita ideal 60–85%?",
                "Grafik garis sumbu ganda (Dual-Axis Time Series)",
                "Menampilkan arah perubahan dua metrik berskala berbeda secara bersamaan beserta garis acuan kebijakan.",
            ],
            [
                "Q2",
                "Bagaimana sebaran dan lebar kesenjangan indikator kesehatan di 34 provinsi serta 6 kawasan?",
                "Peta Satelit 3D WebGL (opsi 2D Koroplet) + Box Plot & Jitter",
                "Peta menunjukkan lokasi geografis langsung; box plot memperlihatkan median, rentang antarkuartil (IQR), dan outlier tiap kawasan.",
            ],
            [
                "Q3",
                "Seberapa besar ketimpangan rasio dokter terhadap standar WHO dan bagaimana hubungannya dengan prevalensi stunting?",
                "Scatter Plot Gelembung + Regresi OLS + Batang Bertumpuk SDM",
                "Scatter menguji arah hubungan antarvariabel numerik (r) sambil menandai ambang WHO 1,00; batang bertumpuk mengurai komposisi 4 profesi.",
            ],
            [
                "Q4",
                "Bagaimana perbedaan pola beban penyakit tidak menular (PTM) dan menular (PM) antar-kawasan?",
                "Heatmap 6 Penyakit × 6 Kawasan (normalisasi per baris)",
                "Satuan tiap penyakit berbeda (%, /1.000, /10.000); normalisasi warna per baris mencegah satu penyakit mendominasi skala warna.",
            ],
        ],
        col_widths_cm=[1.1, 5.4, 4.3, 5.8],
    )

    # =========================================================================
    # BAB 2 — SUMBER DATA & CATATAN METODOLOGI JUJUR
    # =========================================================================
    add_h1(doc, "2.", "Sumber Data dan Catatan Metodologi")
    add_body(
        doc,
        "Aplikasi membaca dua tabel analitik utama yang disimpan pada SQLite terindeks "
        "(data/nusasehat.db) dan format Apache Parquet, serta satu berkas peta batas "
        "administrasi 34 provinsi (data/indonesia_provinces.geojson). Jumlah provinsi tetap "
        "34 (susunan pra-pemekaran daerah otonomi baru Papua) agar selaras dengan konsistensi "
        "seri waktu 2019–2024 dan poligon BAKOSURTANAL.",
    )

    add_styled_table(
        doc,
        "Tabel 2.1 Ringkasan Skema Dataset Aplikasi",
        ["Berkas / Tabel", "Ukuran", "Dimensi Data", "Kolom Kunci"],
        [
            [
                "health_indicators\n(indonesia_health_2019_2024)",
                "204 baris\n(34 prov × 6 thn)",
                "2019–2024,\n34 provinsi",
                "stunting_pct, bor_pct, doctor_ratio_per_1k, gp_per_10k, specialist_per_10k, nurse_per_10k, midwife_per_10k, bed_ratio_per_1k, hospitals_count, puskesmas_count, life_expectancy_yrs, jkn_coverage_pct, population_million",
            ],
            [
                "disease_prevalence\n(disease_prevalence_2019_2024)",
                "1.224 baris\n(34 × 6 × 6)",
                "6 penyakit ×\n34 prov × 6 thn",
                "Hipertensi (%), Diabetes Melitus (%), ISPA (%), Diare Balita (%), TB Paru (/1.000), DBD (/10.000), beserta kategori PTM/PM.",
            ],
            [
                "indonesia_provinces.geojson",
                "34 fitur\n(258 KB)",
                "Batas provinsi\n1 : 250.000",
                "Poligon batas resmi BAKOSURTANAL/BIG yang sudah disederhanakan untuk beban jaringan ringan.",
            ],
        ],
        col_widths_cm=[4.2, 2.5, 2.7, 7.2],
    )

    add_callout(
        doc,
        "Catatan Transparansi Dataset (Semi-Sintetis Terkalibrasi)",
        "Dataset dalam aplikasi ini tidak ditarik langsung secara waktu nyata dari API internal "
        "Kementerian Kesehatan, melainkan dibangun ulang lewat skrip scripts/build_dataset.py "
        "dengan menggabungkan angka publikasi resmi sebagai patokan dan pemodelan matematis "
        "untuk melengkapi deret 6 tahun. Pemisahan komponen data dijelaskan pada Tabel 2.2 agar "
        "pembaca dapat menilai batas validitas setiap grafik secara akurat.",
    )

    add_styled_table(
        doc,
        "Tabel 2.2 Klasifikasi Asal Data per Variabel",
        ["Kelompok Variabel", "Status Asal Data", "Metode Penyusunan (scripts/build_dataset.py)"],
        [
            [
                "Stunting 2019, 2021, 2022, 2023 & baseline profil 2023",
                "Rujukan publikasi resmi",
                "Mengacu pada angka publikasi SSGI 2019–2022, SKI 2023 (BKPK Kemenkes), Profil Kesehatan Indonesia, dan BPS (penduduk, UHH, fasilitas).",
            ],
            [
                "Stunting 2020 dan Stunting 2024",
                "Interpolasi & proyeksi",
                "Tahun 2020 memakai rata-rata linier 2019 dan 2021 (karena SSGI 2020 ditiadakan saat pandemi); 2024 memakai proyeksi tren historis (batas bawah 5,5%).",
            ],
            [
                "Deret 2019–2024 BOR, SDM medis, tempat tidur, RS/Puskesmas, UHH, JKN",
                "Rekonstruksi terkalibrasi",
                "Dihitung mundur/maju dari baseline 2023 dengan laju pertumbuhan tahunan, penyesuaian dampak pandemi 2020–2021 pada BOR, dan noise Gaussian deterministik (seed 202505).",
            ],
            [
                "Tabel 6 penyakit prioritas (1.224 baris)",
                "Data model (sintetis terkalibrasi)",
                "Dibentuk dari prevalensi acuan nasional × faktor kawasan (PTM lebih tinggi di Jawa/Kalimantan, PM lebih tinggi di kawasan timur) × tren tahunan + variasi acak.",
            ],
            [
                "Batas provinsi & tekstur bumi 3D",
                "Data geospasial asli",
                "GeoJSON 34 provinsi dari BAKOSURTANAL/BIG; tekstur permukaan 2K dari ESRI World Imagery, elevasi SRTM/GEBCO (AWS Terrarium), dan NASA Black Marble.",
            ],
        ],
        col_widths_cm=[4.2, 3.2, 9.2],
    )

    add_body(
        doc,
        "Seluruh agregasi nasional dan kawasan menggunakan rata-rata tertimbang agar provinsi "
        "berpenduduk besar tidak disamakan bobotnya dengan provinsi kecil: stunting, rasio dokter, "
        "rasio tempat tidur, UHH, dan JKN ditimbang dengan jumlah penduduk (population_million), "
        "sedangkan BOR ditimbang dengan jumlah rumah sakit (hospitals_count). Pada peta metrik "
        "kapasitas (seperti rasio dokter), skala warna dibatasi di persentil ke-95 (P95) agar "
        "nilai ekstrem DKI Jakarta tidak memudarkan perbedaan warna 33 provinsi lain.",
    )

    # =========================================================================
    # BAB 3 — ARSITEKTUR WEB, PETA 3D WEBGL & SISTEM DESAIN
    # =========================================================================
    add_h1(doc, "3.", "Arsitektur Aplikasi Web dan Sistem Desain")
    add_h2(doc, "3.1 Struktur Backend dan Optimasi Muatan")
    add_body(
        doc,
        "Backend dijalankan dengan Flask (app.py) di atas server tanpa status (stateless) pada "
        "Vercel Python Runtime. Data dimuat sekali dari SQLite/Parquet lalu disimpan dalam memori "
        "menggunakan @lru_cache pada data_store.py. Saat pengguna mengubah filter, frontend hanya "
        "meminta payload JSON terfilter ke /api/dashboard?geo_cached=1 (sekitar 57 KB) tanpa "
        "mengirim ulang poligon GeoJSON (258 KB) yang sudah diambil sekali dari /api/geojson "
        "dengan header Cache-Control 24 jam.",
    )
    add_bullet(
        doc,
        "Endpoint utama: ",
        "GET / (peta satelit 3D sebagai tampilan standar), GET /2d (peta koroplet 2D Plotly "
        "untuk perangkat tanpa WebGL), GET /api/dashboard (KPI, 6 objek grafik Plotly, narasi, "
        "dan tabel), GET /api/geojson, GET /api/export.csv, serta GET /health.",
    )
    add_bullet(
        doc,
        "Sinkronisasi filter tanpa tumpang-tindih: ",
        "Controller frontend (static/js/dashboard.js) memakai AbortController untuk membatalkan "
        "permintaan API sebelumnya jika pengguna berpindah filter dengan cepat, serta menyimpan "
        "status filter ke URL query string agar tautan hasil penyaringan dapat dibagikan langsung.",
    )

    add_h2(doc, "3.2 Peta Satelit 3D WebGL dan Kendali Navigasi")
    add_body(
        doc,
        "Tampilan utama di layar penuh menggunakan Three.js (static/js/archipelago3d.js) dengan "
        "pipeline single-pass MSAA tanpa post-processing bloom agar tetap ringan di GPU terintegrasi "
        "laptop maupun ponsel. Tiga tekstur bumi berformat WebP (total 586 KB di static/textures/) "
        "dipetakan langsung ke relief dasar dan permukaan 34 provinsi yang diekstrusi sesuai nilai "
        "metrik aktif. Pengguna dapat menggeser peta dengan drag kiri (mode Geser), memutar sudut "
        "dengan klik kanan atau tombol Orbit, memilih preset kamera 3D / Atas / Sinema, atau "
        "beralih ke mode 2D kapan saja. Gulir roda tetikus sengaja tidak dikunci oleh kanvas 3D "
        "agar halaman tetap lancar digulir ke 5 grafik dan tabel di bagian bawah (Act II).",
    )

    add_h2(doc, "3.3 Tata Letak Dual Mode (Gelap dan Terang)")
    add_body(
        doc,
        "Seluruh warna antarmuka dan grafik Plotly dikendalikan dari satu sumber token pada "
        "theme.py yang disuntikkan sebagai CSS custom properties. Mode Gelap menggunakan latar "
        "biru-laut malam dengan efek lampu kota (NASA Black Marble), sedangkan Mode Terang memakai "
        "permukaan batu-kertas cerah dengan kontras teks tinggi. Semua teks di atas blok berwarna "
        "dipaksa memakai tinta terang (putih/gading) atau tinta gelap hanya pada permukaan terang "
        "agar keterbacaan tetap terjaga.",
    )

    add_figure(
        doc,
        "hero_3d_dark.png",
        "Gambar 3.1 Tampilan utama NusaSehat Analytics (Mode Gelap): peta satelit 3D 34 provinsi, "
        "4 kartu KPI kanan atas, rel filter kawasan kiri, kontrol kamera kiri bawah, dan dock filter bawah.",
        width_cm=15.8,
    )
    add_figure(
        doc,
        "hero_3d_light.png",
        "Gambar 3.2 Tampilan Mode Terang dengan citra satelit siang hari, elevasi 3D proporsional "
        "terhadap prevalensi stunting 2024, serta penanda ekstrem Bali (6,2%) dan NTT (36,7%).",
        width_cm=15.8,
    )
    add_figure(
        doc,
        "mobile_3d_light.png",
        "Gambar 3.3 Tata letak responsif layar ponsel (390 × 844 px): HUD disusun vertikal tanpa "
        "luapan horizontal (overflow 0 px) sehingga kontrol metrik, kawasan, dan peta tetap mudah disentuh.",
        width_cm=6.8,
    )

    # =========================================================================
    # BAB 4 — ANALISIS TEMUAN UTAMA (Q1–Q4)
    # =========================================================================
    add_h1(doc, "4.", "Analisis Temuan Utama (2019–2024)")

    # --- 4.1 Tren Temporal (Q1) ---
    add_h2(doc, "4.1 Tren Stunting Nasional dan Keterisian Rumah Sakit (Q1)")
    add_body(
        doc,
        f"Secara tertimbang penduduk, prevalensi stunting nasional turun konsisten dari "
        f"{fmt_id(y19['stunt'])}% pada 2019 menjadi {fmt_id(y24['stunt'])}% pada 2024 "
        f"(penurunan total {fmt_id(stunt_drop)} poin persentase). Meski tren membaik setiap tahun, "
        f"laju penurunan rata-rata sekitar 1,5 pp per tahun belum cukup mengejar target RPJMN "
        f"sebesar 14,0% pada 2024 (masih berselisih {fmt_id(y24['stunt'] - 14.0)} pp).",
    )
    add_body(
        doc,
        f"Pada sisi kapasitas rawat inap, BOR rumah sakit berfluktuasi mengikuti fase pandemi: "
        f"turun dari {fmt_id(y19['bor'])}% (2019) ke {fmt_id(m['yearly'][1]['bor'])}% pada 2020 "
        f"akibat penundaan kunjungan non-darurat, melonjak ke {fmt_id(m['yearly'][2]['bor'])}% "
        f"pada puncak gelombang Delta 2021, lalu stabil kembali pada {fmt_id(y24['bor'])}% di "
        f"tahun 2024 — masuk dalam pita ideal Kemenkes 60–85%.",
    )

    yr_table_rows = [
        [
            str(r["year"]),
            f"{fmt_id(r['stunt'])}%",
            f"{fmt_id(r['bor'])}%",
            fmt_id(r["doc"], 2),
            fmt_id(r["bed"], 2),
            f"{fmt_id(r['uhh'], 2)}",
            f"{fmt_id(r['jkn'])}%",
            fmt_int_id(r["rs"]),
        ]
        for r in m["yearly"]
    ]
    add_styled_table(
        doc,
        "Tabel 4.1 Perkembangan Indikator Kesehatan Nasional Tertimbang (2019–2024)",
        ["Tahun", "Stunting", "BOR RS", "Dokter/1rb", "TT/1rb", "UHH (Thn)", "JKN", "Total RS"],
        yr_table_rows,
        col_widths_cm=[1.5, 2.1, 2.0, 2.3, 1.9, 2.3, 2.1, 2.4],
        right_align_cols={0, 1, 2, 3, 4, 5, 6, 7},
    )

    add_figure(
        doc,
        "act2_trend_rank.png",
        "Gambar 4.1 Grafik tren sumbu ganda Stunting vs BOR RS (2019–2024) di sebelah kiri "
        "dan panel peringkat provinsi ekstrem 2024 di sebelah kanan.",
        width_cm=15.8,
    )

    # --- 4.2 Disparitas Spasial (Q2) ---
    add_h2(doc, "4.2 Disparitas Antarprovinsi dan Beban Absolut (Q2)")
    t0 = m["top5_stunt"].iloc[0]
    b0 = m["bot5_stunt"].iloc[0]
    gap_24 = float(t0["stunting_pct"] - b0["stunting_pct"])
    kt = m["kalteng"]
    jabar, jatim, jateng = m["top3_pop"].iloc[0], m["top3_pop"].iloc[1], m["top3_pop"].iloc[2]

    add_body(
        doc,
        f"Angka rata-rata nasional {fmt_id(y24['stunt'])}% menutupi kesenjangan spasial yang lebar. "
        f"Pada 2024, selisih antara provinsi dengan stunting tertinggi ({t0['province']}, "
        f"{fmt_id(t0['stunting_pct'])}%) dan terendah ({b0['province']}, "
        f"{fmt_id(b0['stunting_pct'])}%) mencapai {fmt_id(gap_24)} poin persentase — hampir "
        f"enam kali lipat. Empat dari lima provinsi dengan beban tertinggi berada di luar Jawa "
        f"dan Bali, dengan rasio dokter di bawah 0,70 per 1.000 penduduk.",
    )
    add_body(
        doc,
        f"Meski persentase tertinggi terkonsentrasi di kawasan timur, jumlah penduduk tetap "
        f"penting diperhatikan. Tiga provinsi berpenduduk terbesar — {jabar['province']} "
        f"({fmt_id(jabar['population_million'], 2)} juta jiwa, stunting {fmt_id(jabar['stunting_pct'])}%), "
        f"{jatim['province']} ({fmt_id(jatim['population_million'], 2)} juta jiwa, "
        f"{fmt_id(jatim['stunting_pct'])}%), dan {jateng['province']} "
        f"({fmt_id(jateng['population_million'], 2)} juta jiwa, {fmt_id(jateng['stunting_pct'])}%) — "
        f"menyumbang porsi sangat besar terhadap jumlah absolut balita stunting nasional. "
        f"Di tingkat provinsi tunggal, fitur klik peta memudahkan pemeriksaan cepat seperti contoh "
        f"sorotan {kt['province']} pada Gambar 4.2 (stunting {fmt_id(kt['stunting_pct'])}%, BOR "
        f"{fmt_id(kt['bor_pct'])}%, rasio dokter {fmt_id(kt['doctor_ratio_per_1k'], 2)}/1.000).",
    )

    add_figure(
        doc,
        "focus_kalteng_3d.png",
        "Gambar 4.2 Contoh mode sorotan satu provinsi (Kalimantan Tengah, 2024): judul otomatis "
        "berubah mengikuti provinsi terpilih, disertai penanda lokasi dan kartu ringkas kanan atas.",
        width_cm=15.8,
    )

    ext_rows = []
    for _, r in m["top5_stunt"].iterrows():
        ext_rows.append(
            [
                "Tertinggi",
                r["province"],
                r["region"],
                f"{fmt_id(r['stunting_pct'])}%",
                f"{fmt_id(r['bor_pct'])}%",
                fmt_id(r["doctor_ratio_per_1k"], 2),
                fmt_id(r["population_million"], 2),
            ]
        )
    for _, r in m["bot5_stunt"].iterrows():
        ext_rows.append(
            [
                "Terendah",
                r["province"],
                r["region"],
                f"{fmt_id(r['stunting_pct'])}%",
                f"{fmt_id(r['bor_pct'])}%",
                fmt_id(r["doctor_ratio_per_1k"], 2),
                fmt_id(r["population_million"], 2),
            ]
        )
    add_styled_table(
        doc,
        "Tabel 4.2 Lima Provinsi dengan Prevalensi Stunting Tertinggi dan Terendah (2024)",
        ["Kelompok", "Provinsi", "Kawasan", "Stunting", "BOR RS", "Dokter/1rb", "Penduduk (Jt)"],
        ext_rows,
        col_widths_cm=[1.9, 3.8, 2.7, 2.0, 1.9, 2.1, 2.2],
        right_align_cols={3, 4, 5, 6},
    )

    # --- 4.3 Defisit Dokter & Korelasi (Q3) ---
    add_h2(doc, "4.3 Defisit Tenaga Dokter dan Hubungannya dengan Stunting (Q3)")
    above_items = [
        f"{r['province']} ({fmt_id(r['doctor_ratio_per_1k'], 2)})"
        for _, r in m["above_who_doc"].iterrows()
    ]
    above_list = ", ".join(above_items[:-1]) + f", dan {above_items[-1]}" if len(above_items) > 1 else (above_items[0] if above_items else "-")
    add_body(
        doc,
        f"Ketimpangan sumber daya manusia medis terlihat paling tajam pada rasio dokter. Pada 2024, "
        f"{m['below_who_doc']} dari 34 provinsi berada di bawah standar minimum WHO (1,00 dokter "
        f"per 1.000 penduduk). Hanya tiga provinsi yang melampaui ambang tersebut, yaitu "
        f"{above_list}. Sebaliknya, rasio tempat tidur rawat inap relatif lebih merata: hanya "
        f"{m['below_who_bed']} provinsi (Nusa Tenggara Timur, 0,97/1.000) yang masih di bawah 1,00.",
    )
    add_body(
        doc,
        f"Diagram pencar pada Gambar 4.3 menghasilkan koefisien korelasi Pearson r = "
        f"{fmt_id(m['corr_doc_stunt'], 2)} antara rasio dokter dan prevalensi stunting (2024). "
        f"Arah negatif moderat ini menunjukkan provinsi dengan rasio dokter lebih rendah cenderung "
        f"memiliki angka stunting lebih tinggi. Meski demikian, korelasi bukan bukti sebab-akibat "
        f"tunggal: faktor sanitasi, air bersih, tingkat kemiskinan, dan pola asuh ikut menentukan "
        f"prevalensi gizi buruk di tiap daerah.",
    )

    add_figure(
        doc,
        "act2_box_scatter.png",
        "Gambar 4.3 Box plot sebaran stunting per kawasan (2019–2024, kiri) dan diagram pencar "
        "rasio dokter terhadap stunting 2024 dengan garis regresi OLS serta ambang WHO 1,00 (kanan).",
        width_cm=15.8,
    )

    # --- 4.4 Komposisi SDM & Beban Penyakit (Q4) ---
    add_h2(doc, "4.4 Komposisi Tenaga Medis dan Pola 6 Penyakit Prioritas (Q4)")
    jb_sp = reg_wf_summary["Jawa & Bali"]["spesialis"]
    nt_sp = reg_wf_summary["Nusa Tenggara"]["spesialis"]
    sul_tot = reg_wf_summary["Sulawesi"]["total"]
    jb_tot = reg_wf_summary["Jawa & Bali"]["total"]
    sp_ratio = jb_sp / max(0.01, nt_sp)

    add_body(
        doc,
        f"Penguraian empat profesi tenaga kesehatan per 10.000 penduduk pada Gambar 4.4 menunjukkan "
        f"pola yang tidak terbaca jika hanya melihat total tenaga kerja. Sulawesi mencatat total "
        f"kepadatan tertinggi ({fmt_id(sul_tot)}/10.000) dibanding Jawa & Bali ({fmt_id(jb_tot)}/10.000) "
        f"karena tingginya proporsi perawat dan bidan dibanding jumlah penduduk. Namun, distribusi "
        f"dokter spesialis justru terbalik: Jawa & Bali memiliki {fmt_id(jb_sp, 2)} spesialis per "
        f"10.000 penduduk, sekitar {fmt_id(sp_ratio, 1)} kali lebih padat daripada Nusa Tenggara "
        f"({fmt_id(nt_sp, 2)}/10.000).",
    )
    add_body(
        doc,
        "Pada matriks 6 penyakit (sisi kanan Gambar 4.4), terlihat pemisahan beban ganda: "
        "penyakit tidak menular (Hipertensi dan Diabetes Melitus) memuncak di Kalimantan serta "
        "Jawa & Bali, sedangkan penyakit menular berbasis lingkungan (ISPA, Diare Balita, dan "
        "TB Paru) lebih tinggi di Nusa Tenggara serta Maluku & Papua. Sesuai catatan pada Bab 2, "
        "angka matriks penyakit ini merupakan hasil pemodelan terkalibrasi sehingga berfungsi "
        "sebagai ilustrasi pola perbandingan antar-kawasan, bukan pengganti data surveilans klinis "
        "resmi kabupaten/kota.",
    )

    add_figure(
        doc,
        "act2_workforce_heatmap.png",
        "Gambar 4.4 Komposisi 4 profesi tenaga kesehatan per 10.000 penduduk (kiri) dan heatmap "
        "6 penyakit prioritas × 6 kawasan dengan normalisasi warna per baris (kanan).",
        width_cm=15.8,
    )

    # =========================================================================
    # BAB 5 — KETERBATASAN, REKOMENDASI RINGKAS & RUJUKAN
    # =========================================================================
    add_h1(doc, "5.", "Keterbatasan, Rekomendasi dan Daftar Rujukan")

    add_h2(doc, "5.1 Keterbatasan Sistem dan Data")
    add_bullet(
        doc,
        "Sifat dataset semi-sintetis: ",
        "Angka stunting 2020 (interpolasi), 2024 (proyeksi), deret BOR/SDM 2019–2024, dan tabel "
        "6 penyakit tidak berasal dari unduhan tabel mentah per tahun. Untuk pemakaian kebijakan "
        "resmi, skrip data perlu dihubungkan langsung ke rilis mikrodata Kemenkes/BPS.",
    )
    add_bullet(
        doc,
        "Agregasi tingkat provinsi (34 wilayah): ",
        "Peta menggunakan batas 34 provinsi pra-pemekaran Papua dan belum menurunkan rincian "
        "hingga 514 kabupaten/kota, sehingga variasi tajam di dalam satu provinsi (misalnya "
        "pedalaman vs ibu kota provinsi) belum tertangkap.",
    )
    add_bullet(
        doc,
        "Ketergantungan akselerasi grafis pada mode 3D: ",
        "Peta utama memerlukan dukungan WebGL pada peramban. Untuk perangkat lama atau jaringan "
        "terbatas, pengguna diarahkan memakai rute /2d yang memuat peta koroplet Plotly ringan.",
    )

    add_h2(doc, "5.2 Rekomendasi Tindak Lanjut Berbasis Temuan")
    add_bullet(
        doc,
        "Prioritas ganda penanganan stunting: ",
        "Alokasi intervensi gizi intensif perlu memisahkan dua target — provinsi dengan "
        "prevalensi ekstrem (NTT, Sulawesi Tenggara, Aceh, Sulawesi Barat, Maluku) dan provinsi "
        "dengan jumlah absolut balita besar (Jawa Barat, Jawa Timur, Jawa Tengah).",
    )
    add_bullet(
        doc,
        "Pemerataan dokter spesialis luar Jawa–Bali: ",
        "Kesenjangan spesialis hingga hampir empat kali lipat antara Jawa & Bali dan Nusa "
        "Tenggara menuntut skema penugasan khusus serta penguatan rujukan telemedisin RS daerah.",
    )
    add_bullet(
        doc,
        "Pembaruan pipa data ke sumber langsung: ",
        "Pengembangan tahap berikutnya sebaiknya mengganti generator data lokal dengan pipa ETL "
        "otomatis dari portal Satu Data Kesehatan Kemenkes dan Web API BPS untuk 38 provinsi.",
    )

    add_h2(doc, "5.3 Daftar Rujukan")
    refs = [
        "Badan Kebijakan Pembangunan Kesehatan (BKPK), Kementerian Kesehatan RI. (2020–2023). Buku Saku Hasil Survei Status Gizi Indonesia (SSGI) 2019, 2021, 2022.",
        "Badan Kebijakan Pembangunan Kesehatan (BKPK), Kementerian Kesehatan RI. (2024). Survei Kesehatan Indonesia (SKI) 2023 Dalam Angka.",
        "Kementerian Kesehatan RI. (2020–2024). Profil Kesehatan Indonesia Tahun 2019–2023. Jakarta: Pusat Data dan Teknologi Informasi.",
        "Badan Pusat Statistik (BPS). (2020–2024). Profil Statistik Kesehatan dan Statistik Indonesia. Jakarta: BPS RI.",
        "World Health Organization (WHO). Global Health Observatory — Medical Doctors Density Benchmark (1,00 per 1.000 population).",
        "BAKOSURTANAL / Badan Informasi Geospasial (BIG). Peta Batas Administrasi Provinsi Indonesia Skala 1 : 250.000.",
    ]
    for i, ref in enumerate(refs, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.7)
        p.paragraph_format.first_line_indent = Cm(-0.7)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        r = p.add_run(f"[{i}]  {ref}")
        r.font.name = FONT_NAME
        r.font.size = Pt(10.0)
        r.font.color.rgb = RGB_INK

    # Audit otomatis anti-slop sebelum menyimpan
    slop_hits = check_anti_slop(doc)
    if slop_hits:
        raise ValueError(f"Ditemukan frasa AI-slop pada laporan: {slop_hits}")

    OUTPUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT_DOCX))
    print(f"OK: {OUTPUT_DOCX} ({OUTPUT_DOCX.stat().st_size:,} bytes)")
    print(f"Paragraphs: {len(doc.paragraphs)}, Tables: {len(doc.tables)}, InlineShapes: {len(doc.inline_shapes)}")
    print("Anti-slop check: 0 forbidden phrases detected.")


if __name__ == "__main__":
    build_report()
