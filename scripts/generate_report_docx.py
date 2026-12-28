"""
Generator Laporan Teknis Singkat (Maks. 6 Halaman) — NusaSehat Analytics
========================================================================
Menghasilkan laporan formal akademik monokrom (Word .docx) yang sesuai rubrik:
  - Tanpa tabel "Identitas Proyek" yang memakan tempat; langsung judul, tautan
    klik (Domain Publik HTTP 200 OK & GitHub Publik), dan 5 Anggota Kelompok 8.
  - Memuat: (1) Arsitektur Sistem & Transparansi Data, (2) Panduan Desain Tema
    Kustom (theme.py & atlas.css), serta (3) 3 Temuan Utama (Key Insights)
    dilengkapi keterbatasan dan sitasi sumber dataset resmi.
  - Terancang padat agar terkonversi menjadi PDF <= 6 halaman.

Output:
  report/Laporan_Teknis_NusaSehat_Analytics.docx
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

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
RGB_INK = RGBColor(0x1A, 0x1A, 0x1A)
RGB_MUTED = RGBColor(0x52, 0x52, 0x52)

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


def set_cell_shading(cell, fill_hex: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def set_cell_margins(cell, top: int = 55, bottom: int = 55, left: int = 85, right: int = 85) -> None:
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
    tbl_pr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="single" w:sz="10" w:space="0" w:color="{header_border_hex}"/>'
            f'  <w:bottom w:val="single" w:sz="10" w:space="0" w:color="{header_border_hex}"/>'
            f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_hex}"/>'
            f'  <w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            f"</w:tblBorders>"
        )
    )


def prevent_row_split(row, is_header: bool = False) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:cantSplit"))
    if is_header:
        tr_pr.append(OxmlElement("w:tblHeader"))


def add_bottom_border(paragraph, color_hex: str = HEX_PRIMARY, sz: str = "8", val: str = "single") -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_pr.append(
        parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'  <w:bottom w:val="{val}" w:sz="{sz}" w:space="4" w:color="{color_hex}"/>'
            f"</w:pBdr>"
        )
    )


def add_field(paragraph, field_name: str, font_size_pt: float = 8.5, color: RGBColor = RGB_MUTED) -> None:
    run = paragraph.add_run()
    run.font.name = FONT_NAME
    run.font.size = Pt(font_size_pt)
    run.font.color.rgb = color
    for tag, attr in (("fldChar", ("fldCharType", "begin")), ("instrText", None), ("fldChar", ("fldCharType", "separate")), ("fldChar", ("fldCharType", "end"))):
        el = OxmlElement(f"w:{tag}")
        if attr:
            el.set(qn(f"w:{attr[0]}"), attr[1])
        else:
            el.set(qn("xml:space"), "preserve")
            el.text = f" {field_name} "
        run._r.append(el)


def add_hyperlink(paragraph, url: str, text: str | None = None, font_size_pt: float = 9.8) -> None:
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


def configure_styles(doc: Document) -> None:
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.top_margin = Cm(1.75)
        section.bottom_margin = Cm(1.75)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.0)
        section.header_distance = Cm(0.95)
        section.footer_distance = Cm(0.95)
        section.different_first_page_header_footer = True

        # Running Header (halaman 2–6)
        hp = section.header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run("NusaSehat Analytics — Laporan Teknis Singkat (Kelompok 8)")
        hrun.font.name = FONT_NAME
        hrun.font.size = Pt(8.5)
        hrun.font.italic = True
        hrun.font.color.rgb = RGB_MUTED
        add_bottom_border(hp, HEX_BORDER, sz="4")

        # Running Footer (halaman 2–6)
        fp = section.footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        for txt in ("Halaman ",):
            r = fp.add_run(txt)
            r.font.name = FONT_NAME
            r.font.size = Pt(8.5)
            r.font.color.rgb = RGB_MUTED
        add_field(fp, "PAGE")
        r2 = fp.add_run(" dari ")
        r2.font.name = FONT_NAME
        r2.font.size = Pt(8.5)
        r2.font.color.rgb = RGB_MUTED
        add_field(fp, "NUMPAGES")

    normal = doc.styles["Normal"]
    normal.font.name = FONT_NAME
    normal.font.size = Pt(10.0)
    normal.font.color.rgb = RGB_INK
    normal.paragraph_format.line_spacing = 1.14
    normal.paragraph_format.space_after = Pt(4)


def add_h1(doc: Document, num: str, title: str, space_before: float = 9.0) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(4.5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"{num}.  {title.upper()}")
    r.font.name = FONT_NAME
    r.font.size = Pt(11.5)
    r.font.bold = True
    r.font.color.rgb = RGB_PRIMARY
    add_bottom_border(p, HEX_PRIMARY, sz="6")


def add_h2(doc: Document, title: str, space_before: float = 6.5) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.font.name = FONT_NAME
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = RGB_PRIMARY


def add_body(doc: Document, text: str, space_after: float = 4.0) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.14
    r = p.add_run(text)
    r.font.name = FONT_NAME
    r.font.size = Pt(10.0)
    r.font.color.rgb = RGB_INK


def add_bullet(doc: Document, lead: str, detail: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.line_spacing = 1.13
    r1 = p.add_run(lead)
    r1.font.name = FONT_NAME
    r1.font.size = Pt(9.8)
    r1.font.bold = True
    r1.font.color.rgb = RGB_PRIMARY
    r2 = p.add_run(detail)
    r2.font.name = FONT_NAME
    r2.font.size = Pt(9.8)
    r2.font.color.rgb = RGB_INK


def add_callout(doc: Document, title: str, body_text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    cell = tbl.cell(0, 0)
    cell.width = Cm(17.0)
    set_cell_shading(cell, HEX_CALLOUT_BG)
    set_cell_margins(cell, top=75, bottom=75, left=130, right=115)
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_pr.append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:left w:val="single" w:sz="16" w:space="0" w:color="{HEX_ACCENT}"/>'
            f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
            f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
            f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
            f"</w:tcBorders>"
        )
    )
    prevent_row_split(tbl.rows[0])
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2.0)
    rt = p.add_run(title)
    rt.font.name = FONT_NAME
    rt.font.size = Pt(9.6)
    rt.font.bold = True
    rt.font.color.rgb = RGB_PRIMARY
    p2 = cell.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.line_spacing = 1.12
    rb = p2.add_run(body_text)
    rb.font.name = FONT_NAME
    rb.font.size = Pt(9.3)
    rb.font.color.rgb = RGB_INK
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)


def add_styled_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float],
    right_align_cols: set[int] | None = None,
    font_pt: float = 8.9,
) -> None:
    right_align_cols = right_align_cols or set()
    cp = doc.add_paragraph()
    cp.paragraph_format.space_before = Pt(4.5)
    cp.paragraph_format.space_after = Pt(2.5)
    cp.paragraph_format.keep_with_next = True
    cr = cp.add_run(caption)
    cr.font.name = FONT_NAME
    cr.font.size = Pt(9.3)
    cr.font.bold = True
    cr.font.color.rgb = RGB_PRIMARY

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    prevent_row_split(hdr_row, is_header=True)
    for j, h_text in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.width = Cm(col_widths_cm[j])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, HEX_HEADER_BG)
        set_cell_margins(cell, top=55, bottom=55, left=75, right=75)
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
        r.font.size = Pt(font_pt + 0.2)
        r.font.bold = True
        r.font.color.rgb = RGB_PRIMARY

    for i, row_vals in enumerate(rows):
        row = tbl.rows[i + 1]
        prevent_row_split(row, is_header=False)
        for j, val in enumerate(row_vals):
            cell = row.cells[j]
            cell.width = Cm(col_widths_cm[j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if i % 2 == 1:
                set_cell_shading(cell, HEX_ALT_BG)
            set_cell_margins(cell, top=48, bottom=48, left=75, right=75)
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.10
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j in right_align_cols else WD_ALIGN_PARAGRAPH.LEFT
            text_val = str(val)
            if text_val.startswith(("http://", "https://")):
                add_hyperlink(p, text_val, text_val, font_size_pt=font_pt)
            else:
                r = p.add_run(text_val)
                r.font.name = FONT_NAME
                r.font.size = Pt(font_pt)
                r.font.color.rgb = RGB_INK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(3)


def _prepare_image_stream(filename: str, max_w: int = 1600):
    img_path = ASSETS_DIR / filename
    if not img_path.exists():
        raise FileNotFoundError(f"Asset screenshot tidak ditemukan: {img_path}")
    if img_path.stat().st_size > 700_000:
        with Image.open(img_path) as im:
            im = im.convert("RGB")
            if im.width > max_w:
                new_h = int(im.height * (max_w / im.width))
                im = im.resize((max_w, new_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=89, optimize=True, subsampling=0)
            buf.seek(0)
            return buf
    return str(img_path)


def add_figure(doc: Document, filename: str, caption: str, width_cm: float = 15.0) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(3.5)
    p_img.paragraph_format.space_after = Pt(2.0)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(_prepare_image_stream(filename), width=Cm(width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(5.0)
    rc = p_cap.add_run(caption)
    rc.font.name = FONT_NAME
    rc.font.size = Pt(8.6)
    rc.font.italic = True
    rc.font.color.rgb = RGB_MUTED


def add_side_by_side_figures(
    doc: Document,
    file_left: str,
    file_right: str,
    caption: str,
    each_width_cm: float = 8.15,
) -> None:
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="none"/><w:bottom w:val="none"/><w:left w:val="none"/>'
            f'  <w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            f"</w:tblBorders>"
        )
    )
    prevent_row_split(tbl.rows[0])
    for idx, fn in enumerate((file_left, file_right)):
        cell = tbl.rows[0].cells[idx]
        cell.width = Cm(8.5)
        set_cell_margins(cell, top=20, bottom=20, left=35, right=35)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(_prepare_image_stream(fn, max_w=1350), width=Cm(each_width_cm))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(2.0)
    p_cap.paragraph_format.space_after = Pt(5.0)
    rc = p_cap.add_run(caption)
    rc.font.name = FONT_NAME
    rc.font.size = Pt(8.6)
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
    top3_stunt = s24.nlargest(3, "stunting_pct")
    bot3_stunt = s24.nsmallest(3, "stunting_pct")
    top3_pop = s24.nlargest(3, "population_million")

    reg_wf = {}
    for reg in REGION_ORDER:
        sub = s24[s24["region"] == reg]
        gp = float(np.average(sub["gp_per_10k"], weights=sub["population_million"]))
        sp = float(np.average(sub["specialist_per_10k"], weights=sub["population_million"]))
        nr = float(np.average(sub["nurse_per_10k"], weights=sub["population_million"]))
        mw = float(np.average(sub["midwife_per_10k"], weights=sub["population_million"]))
        reg_wf[reg] = {"gp": gp, "sp": sp, "nr": nr, "mw": mw, "total": gp + sp + nr + mw}

    return {
        "meta": meta,
        "yearly": yearly_rows,
        "y19": yearly_rows[0],
        "y24": yearly_rows[-1],
        "corr_doc_stunt": corr_doc_stunt,
        "below_who_doc": below_who_doc,
        "below_who_bed": below_who_bed,
        "above_who_doc": above_who_doc,
        "top3_stunt": top3_stunt,
        "bot3_stunt": bot3_stunt,
        "top3_pop": top3_pop,
        "reg_wf": reg_wf,
    }


def check_anti_slop(doc: Document) -> list[str]:
    texts = [p.text for p in doc.paragraphs]
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                texts.append(cell.text)
    full = "\n".join(texts)
    return [f"{pat} -> '{m.group(0)}'" for pat in FORBIDDEN_PATTERNS if (m := re.search(pat, full, re.IGNORECASE))]


def build_report() -> None:
    m = compute_metrics()
    y19, y24 = m["y19"], m["y24"]
    stunt_drop = y19["stunt"] - y24["stunt"]

    doc = Document()
    configure_styles(doc)

    # =========================================================================
    # HALAMAN 1 — KEPALA LAPORAN, TAUTAN PUBLIK, ANGGOTA KELOMPOK 8 & RINGKASAN
    # =========================================================================
    p_tag = doc.add_paragraph()
    p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tag.paragraph_format.space_before = Pt(4)
    p_tag.paragraph_format.space_after = Pt(4)
    r_tag = p_tag.add_run("LAPORAN TEKNIS SINGKAT · VISUALISASI DATA DAN INFORMASI · KELOMPOK 8")
    r_tag.font.name = FONT_NAME
    r_tag.font.size = Pt(10.5)
    r_tag.font.bold = True
    r_tag.font.color.rgb = RGB_PRIMARY

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(3)
    r_title = p_title.add_run("NUSASEHAT ANALYTICS")
    r_title.font.name = FONT_NAME
    r_title.font.size = Pt(18.5)
    r_title.font.bold = True
    r_title.font.color.rgb = RGB_PRIMARY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(8)
    r_sub = p_sub.add_run(
        "Dashboard Analitik Interaktif Kesehatan Publik 34 Provinsi Indonesia (2019–2024)\n"
        "Berbasis Flask, Plotly Python, Modul Tema Kustom, dan Peta Satelit 3D WebGL"
    )
    r_sub.font.name = FONT_NAME
    r_sub.font.size = Pt(10.5)
    r_sub.font.color.rgb = RGB_INK
    add_bottom_border(p_sub, HEX_PRIMARY, sz="12", val="double")

    # Tautan Publik Aktif (Langsung Klik, Tanpa Tabel Identitas Panjang)
    p_links = doc.add_paragraph()
    p_links.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_links.paragraph_format.space_before = Pt(4)
    p_links.paragraph_format.space_after = Pt(8)
    p_links.paragraph_format.line_spacing = 1.25

    def _add_label(p, txt: str):
        r = p.add_run(txt)
        r.font.name = FONT_NAME
        r.font.size = Pt(9.6)
        r.font.bold = True
        r.font.color.rgb = RGB_PRIMARY

    def _add_plain(p, txt: str):
        r = p.add_run(txt)
        r.font.name = FONT_NAME
        r.font.size = Pt(9.6)
        r.font.color.rgb = RGB_INK

    _add_label(p_links, "Domain Publik (HTTP 200 OK, tanpa login): ")
    add_hyperlink(p_links, LIVE_URL, LIVE_URL, font_size_pt=9.6)
    _add_plain(p_links, "  ·  Alternatif 2D: ")
    add_hyperlink(p_links, LIVE_URL_2D, "/2d", font_size_pt=9.6)
    _add_plain(p_links, "\n")
    _add_label(p_links, "Repositori GitHub Publik: ")
    add_hyperlink(p_links, GITHUB_URL, GITHUB_URL, font_size_pt=9.6)

    # Daftar 5 Anggota Kelompok 8 — seluruh 5 baris rapi di Halaman 1
    add_styled_table(
        doc,
        "Daftar Anggota Kelompok 8",
        ["No.", "Nama Mahasiswa", "NIM", "Peran Utama"],
        [list(row) for row in MEMBERS],
        col_widths_cm=[1.0, 4.7, 3.1, 8.2],
        right_align_cols={0},
        font_pt=9.0,
    )

    add_body(
        doc,
        "NusaSehat Analytics menghimpun indikator kesehatan publik 34 provinsi Indonesia periode "
        "2019–2024 ke dalam satu dashboard web terbuka tanpa login: prevalensi stunting balita, "
        "Bed Occupancy Rate (BOR) rumah sakit, rasio dokter dan tenaga kesehatan, angka harapan "
        "hidup (UHH), cakupan JKN, serta profil 6 penyakit prioritas. Seluruh angka nasional dan "
        "kawasan dihitung dengan rata-rata tertimbang populasi (serta bobot jumlah RS untuk BOR), "
        "dilengkapi 5 filter global, 6 jenis grafik interaktif, tabel 34 provinsi, dan ekspor CSV.",
        space_after=5.0,
    )

    add_callout(
        doc,
        "Catatan Transparansi & Metodologi Dataset (Semi-Sintetis Terkalibrasi)",
        "Dataset disusun melalui scripts/build_dataset.py dan tidak ditarik langsung dari API "
        "internal Kemenkes. Prevalensi stunting 2019, 2021–2023, serta profil dasar 2023 mengacu "
        "pada publikasi SSGI/SKI Kemenkes RI dan BPS; tahun 2020 diinterpolasi linier (karena SSGI "
        "2020 tidak dilaksanakan) dan tahun 2024 merupakan proyeksi tren historis (batas bawah 5,5%). "
        "Deret BOR, tenaga medis, dan fasilitas 2019–2024 direkonstruksi dengan seed deterministik "
        "(202505), sedangkan tabel 6 penyakit (1.224 baris) dimodelkan sebagai ilustrasi perbandingan "
        "antarkawasan. Batas 34 provinsi (BAKOSURTANAL/BIG) serta citra dan elevasi bumi 3D (ESRI, "
        "SRTM/GEBCO, NASA Black Marble) merupakan data geospasial asli.",
    )

    # =========================================================================
    # BAGIAN 1 — ARSITEKTUR SISTEM
    # =========================================================================
    add_h1(doc, "1", "Arsitektur Sistem dan Alur Data", space_before=6.0)
    add_body(
        doc,
        "Sisi server dijalankan menggunakan Flask (app.py) pada Vercel Python Runtime yang bersifat "
        "stateless. Data disimpan dalam basis data SQLite terindeks (data/nusasehat.db: 204 baris "
        "indikator kesehatan dan 1.224 baris penyakit) serta format Apache Parquet, lalu disimpan "
        "sementara di memori server memakai @lru_cache pada data_store.py. Untuk mempercepat "
        "pemuatan, batas wilayah hanya diunduh sekali melalui /api/geojson (258 KB, cache 24 jam) "
        "sehingga setiap perubahan filter ke /api/dashboard?geo_cached=1 hanya mengirim sekitar "
        "57 KB JSON.",
    )

    add_styled_table(
        doc,
        "Tabel 1. Struktur Kode Sumber dan Tugas Tiap Modul",
        ["Berkas", "Peran", "Tanggung Jawab Teknis"],
        [
            ["app.py", "Router Backend", "Menangani 7 endpoint publik: / (3D), /2d (2D), /preview-3d, /api/dashboard, /api/geojson, /api/export.csv, dan /health."],
            ["data_store.py", "Akses Data", "Membaca Parquet/SQLite, menyimpan cache filter via @lru_cache(maxsize=256), metadata 6 kawasan & 34 provinsi, serta GeoJSON."],
            ["charts.py", "Visualisasi", "Menyusun 4 KPI tertimbang dan 6 grafik Plotly: Peta Koroplet, Grafik Tren Ganda, Box Plot + Jitter, Scatter OLS, Batang SDM, dan Heatmap."],
            ["theme.py", "Tema Kustom", "Mengelola terpusat token Mode Gelap & Terang, katalog 5 metrik, skala warna persentil P95, template Plotly, dan variabel CSS."],
            ["dashboard.js", "Kontrol Antarmuka", "Mengatur 5 filter global, sinkronisasi URL, pembatalan permintaan lama (AbortController), tabel sortable, dan ekspor CSV."],
            ["archipelago3d.js", "Peta 3D WebGL", "Merender peta satelit 3D memakai Three.js single-pass MSAA dan 3 tekstur WebP lokal (599 KB), kontrol Geser/Orbit/Sinema/Atas tanpa kunci scroll."],
        ],
        col_widths_cm=[3.0, 2.7, 11.3],
        font_pt=8.7,
    )

    add_figure(
        doc,
        "hero_3d_light.png",
        "Gambar 1. Antarmuka utama NusaSehat Analytics (Mode Terang) di https://nusasehat-analytics.vercel.app: "
        "peta satelit 3D 34 provinsi, 4 kartu KPI interaktif, filter kawasan di kiri, kontrol kamera di kiri bawah, dan bilah filter di bawah.",
        width_cm=15.0,
    )

    # =========================================================================
    # BAGIAN 2 — PANDUAN DESAIN TEMA KUSTOM
    # =========================================================================
    add_h1(doc, "2", "Panduan Desain Tema Kustom (theme.py & atlas.css)", space_before=6.0)
    add_body(
        doc,
        "Tema kustom NusaSehat dikelola secara terpusat pada theme.py. Fungsi css_variables() "
        "menyuntikkan seluruh variabel CSS (--ns-*) ke templates/index.html untuk Mode Gelap dan "
        "Mode Terang, sementara apply_clinical_layout() menerapkan palet dan tipografi yang sama "
        "ke semua grafik Plotly. Skrip pembaca preferensi tema dijalankan sebelum CSS dimuat agar "
        "tidak terjadi perubahan warna mendadak saat halaman dibuka (anti-FOUC).",
    )

    add_styled_table(
        doc,
        "Tabel 2. Panduan Token, Skala Warna, dan Aturan Keterbacaan Tema Kustom",
        ["Aspek Desain", "Mode Gelap (Default)", "Mode Terang (?theme=light)", "Alasan Penerapan"],
        [
            ["Warna Latar & Kartu", "Biru gelap (#0A131A) & panel kaca (#0F1B24)", "Abu-abu sangat muda (#F4F8F6) & kartu putih (#FFFFFF)", "Tidak menggunakan gradien CSS dekoratif agar batas pulau, elevasi 3D, dan garis grafik tetap jelas."],
            ["Kontras Teks", "Teks putih/gading (#F4F8FA) pada latar gelap", "Teks gelap (#0F2420) pada latar terang", "Tidak memakai teks hitam pada blok berwarna; angka sel heatmap selalu berwarna putih (#FFFFFF)."],
            ["Skala Warna Metrik", "Teal (#1F6E5D) → Oker → Merah Tua (#B9382C)", "Teal (#1F6E5D) → Terakota → Merah Tua (#B9382C)", "Stunting rendah=teal, tinggi=merah. Metrik kapasitas dibatasi P95 agar DKI Jakarta tidak meratakan warna 33 provinsi lain."],
            ["Tipografi", "Plus Jakarta Sans (UI) & IBM Plex Mono (angka)", "Plus Jakarta Sans (UI) & IBM Plex Mono (angka)", "Angka monospace tabular menjaga deretan digit tetap sejajar pada kartu KPI, tooltip, dan tabel 34 provinsi."],
            ["Tata Letak Responsif", "Desktop 1440px, Tablet 960px, Ponsel 390px", "Desktop 1440px, Tablet 960px, Ponsel 390px", "Panel kontrol di tepi peta otomatis tersusun ke bawah pada layar ponsel tanpa perlu geser horizontal."],
        ],
        col_widths_cm=[2.8, 4.1, 4.1, 6.0],
        font_pt=8.5,
    )

    add_side_by_side_figures(
        doc,
        "hero_3d_dark.png",
        "focus_kalteng_3d.png",
        "Gambar 2. Kiri: Mode Gelap dengan tampilan lampu kota malam hari (NASA Black Marble) dan penanda ekstrem Bali–NTT. "
        "Kanan: Mode sorotan 1 provinsi (Kalimantan Tengah, 21,8%) dengan judul satu baris dan kartu ringkasan provinsi di kanan atas.",
        each_width_cm=8.2,
    )

    add_body(
        doc,
        "Untuk menjaga keterbacaan lintas grafik, tiap kawasan dibedakan dengan kombinasi warna "
        "sekaligus bentuk simbol pada diagram pencar (lingkaran untuk Sumatera, belah ketupat untuk "
        "Jawa & Bali, persegi untuk Kalimantan, segitiga untuk Sulawesi, bintang untuk Nusa Tenggara, "
        "dan heksagon untuk Maluku & Papua) sehingga tetap mudah dibedakan pada cetakan hitam-putih "
        "maupun bagi pembaca dengan keterbatasan penglihatan warna.",
        space_after=4.0,
    )

    # =========================================================================
    # BAGIAN 3 — 3 TEMUAN UTAMA (KEY INSIGHTS)
    # =========================================================================
    add_h1(doc, "3", "Tiga Temuan Utama (Key Insights) dari Visualisasi", space_before=6.0)

    # --- KEY INSIGHT 1 ---
    t0 = m["top3_stunt"].iloc[0]
    b0 = m["bot3_stunt"].iloc[0]
    gap_24 = float(t0["stunting_pct"] - b0["stunting_pct"])
    jabar, jatim, jateng = m["top3_pop"].iloc[0], m["top3_pop"].iloc[1], m["top3_pop"].iloc[2]

    add_h2(doc, "Temuan Utama 1 — Penurunan Stunting Belum Mengejar Target RPJMN 14% dengan Kesenjangan 30,5 pp")
    add_body(
        doc,
        f"Berdasarkan rata-rata tertimbang penduduk, prevalensi stunting nasional turun konsisten "
        f"dari {fmt_id(y19['stunt'])}% (2019) menjadi {fmt_id(y24['stunt'])}% (2024), atau berkurang "
        f"{fmt_id(stunt_drop)} pp (sekitar 1,5 pp/tahun). Laju tersebut belum cukup mengejar target "
        f"RPJMN 14,0% pada 2024 (masih {fmt_id(y24['stunt'] - 14.0)} pp di atas target). Sementara itu, "
        f"BOR rumah sakit kembali pulih ke {fmt_id(y24['bor'])}% (dalam rentang ideal Kemenkes 60–85%) "
        f"setelah sempat turun pada 2020 ({fmt_id(m['yearly'][1]['bor'])}%) dan melonjak saat puncak "
        f"pandemi 2021 ({fmt_id(m['yearly'][2]['bor'])}%). Di balik rata-rata nasional, selisih antara "
        f"{t0['province']} ({fmt_id(t0['stunting_pct'])}%) dan {b0['province']} "
        f"({fmt_id(b0['stunting_pct'])}%) mencapai {fmt_id(gap_24)} pp, sedangkan jumlah absolut balita "
        f"stunting terbesar berada di {jabar['province']} ({fmt_id(jabar['population_million'], 2)} jt jiwa; "
        f"{fmt_id(jabar['stunting_pct'])}%), {jatim['province']} ({fmt_id(jatim['population_million'], 2)} jt; "
        f"{fmt_id(jatim['stunting_pct'])}%), dan {jateng['province']} ({fmt_id(jateng['population_million'], 2)} jt; "
        f"{fmt_id(jateng['stunting_pct'])}%).",
    )

    yr_rows = [
        [
            str(r["year"]),
            f"{fmt_id(r['stunt'])}%",
            f"{fmt_id(r['bor'])}%",
            fmt_id(r["doc"], 2),
            fmt_id(r["bed"], 2),
            fmt_id(r["uhh"], 2),
            f"{fmt_id(r['jkn'])}%",
            fmt_int_id(r["rs"]),
        ]
        for r in m["yearly"]
    ]
    add_styled_table(
        doc,
        "Tabel 3. Perkembangan Indikator Kesehatan Nasional Tertimbang (2019–2024)",
        ["Tahun", "Stunting", "BOR RS", "Dokter/1rb", "TT/1rb", "UHH (Thn)", "JKN", "Total RS"],
        yr_rows,
        col_widths_cm=[1.5, 2.2, 2.1, 2.3, 1.9, 2.3, 2.2, 2.5],
        right_align_cols={0, 1, 2, 3, 4, 5, 6, 7},
        font_pt=8.7,
    )

    add_figure(
        doc,
        "act2_trend_rank.png",
        "Gambar 3. Grafik tren ganda Stunting vs BOR RS (2019–2024) dan daftar peringkat provinsi ekstrem 2024.",
        width_cm=15.4,
    )

    # --- KEY INSIGHT 2 ---
    above_items = [
        f"{r['province']} ({fmt_id(r['doctor_ratio_per_1k'], 2)})"
        for _, r in m["above_who_doc"].iterrows()
    ]
    above_str = ", ".join(above_items[:-1]) + f", dan {above_items[-1]}"
    add_h2(doc, f"Temuan Utama 2 — Defisit Dokter Meluas ({m['below_who_doc']}/34 Provinsi < WHO 1,00) Berkorelasi Negatif dengan Stunting")
    add_body(
        doc,
        f"Ketimpangan tenaga kesehatan paling tajam terlihat pada rasio dokter per 1.000 penduduk. "
        f"Pada 2024, {m['below_who_doc']} dari 34 provinsi masih berada di bawah standar minimum WHO "
        f"(1,00 dokter per 1.000 penduduk); hanya tiga provinsi yang melampaui ambang tersebut, yaitu "
        f"{above_str}. Sebaliknya, rasio tempat tidur rawat inap relatif lebih merata karena hanya "
        f"{m['below_who_bed']} provinsi (NTT, 0,97/1.000) yang berada di bawah 1,00. Diagram pencar "
        f"pada Gambar 4 menghasilkan korelasi Pearson r = {fmt_id(m['corr_doc_stunt'], 2)}: wilayah "
        f"dengan dokter lebih sedikit cenderung mencatat stunting lebih tinggi, meski korelasi ini "
        f"tidak otomatis membuktikan sebab-akibat tunggal karena sanitasi, air bersih, kemiskinan, "
        f"dan pola asuh juga berperan besar.",
    )

    add_figure(
        doc,
        "act2_box_scatter.png",
        "Gambar 4. Box plot sebaran stunting antarkawasan 2019–2024 (kiri) dan diagram pencar rasio dokter "
        "vs stunting 2024 dengan garis regresi OLS serta ambang WHO 1,00 (kanan).",
        width_cm=15.4,
    )

    # --- KEY INSIGHT 3 ---
    jb_sp = m["reg_wf"]["Jawa & Bali"]["sp"]
    nt_sp = m["reg_wf"]["Nusa Tenggara"]["sp"]
    sul_tot = m["reg_wf"]["Sulawesi"]["total"]
    jb_tot = m["reg_wf"]["Jawa & Bali"]["total"]
    sp_ratio = jb_sp / max(0.01, nt_sp)

    add_h2(doc, f"Temuan Utama 3 — Ketimpangan Dokter Spesialis ({fmt_id(sp_ratio, 1)}×) dan Perbedaan Pola Penyakit Antarkawasan")
    add_body(
        doc,
        f"Rincian 4 jenis tenaga kesehatan per 10.000 penduduk pada Gambar 5 menunjukkan kepadatan "
        f"total tertinggi justru berada di Sulawesi ({fmt_id(sul_tot)}/10.000) dibanding Jawa & Bali "
        f"({fmt_id(jb_tot)}/10.000) karena besarnya jumlah perawat dan bidan. Sebaliknya, sebaran "
        f"dokter spesialis timpang tajam: Jawa & Bali memiliki {fmt_id(jb_sp, 2)} spesialis per 10.000 "
        f"penduduk, sekitar {fmt_id(sp_ratio, 1)} kali lipat Nusa Tenggara ({fmt_id(nt_sp, 2)}/10.000). "
        f"Pada sisi kanan Gambar 5, matriks 6 penyakit (normalisasi warna per baris) memperlihatkan "
        f"pola beban ganda antara PTM (Hipertensi & Diabetes di Kalimantan dan Jawa–Bali) versus PM "
        f"(ISPA, Diare Balita, TB Paru di wilayah timur), dengan catatan tabel 6 penyakit ini "
        f"merupakan data model ilustratif.",
    )

    add_figure(
        doc,
        "act2_workforce_heatmap.png",
        "Gambar 5. Komposisi 4 jenis tenaga kesehatan per 10.000 penduduk (kiri) dan heatmap 6 penyakit "
        "prioritas × 6 kawasan dengan normalisasi warna per baris serta nilai aktual pada tiap sel (kanan).",
        width_cm=15.4,
    )

    # =========================================================================
    # BAGIAN 4 — KETERBATASAN, REKOMENDASI & SITASI SUMBER RESMI
    # =========================================================================
    add_h1(doc, "4", "Keterbatasan, Rekomendasi, dan Sitasi Sumber Dataset", space_before=6.0)
    add_bullet(
        doc,
        "Keterbatasan sistem & data: ",
        "Sebagian deret tahunan (stunting 2020/2024, rekonstruksi BOR/SDM 2019–2024, dan matriks "
        "6 penyakit) bersifat semi-sintetis terkalibrasi; data masih diagregasi pada 34 provinsi "
        "pra-pemekaran Papua (belum mencakup 514 kabupaten/kota); serta tampilan utama 3D memerlukan "
        "dukungan WebGL (tersedia rute /2d untuk perangkat tanpa WebGL).",
    )
    add_bullet(
        doc,
        "Prioritas ganda penanganan stunting: ",
        "Program intervensi gizi perlu menyasar dua kelompok sekaligus — provinsi dengan prevalensi "
        "tinggi (NTT 36,7%, Sulawesi Tenggara 29,7%, Aceh 28,5%, Sulawesi Barat 28,4%) untuk menekan "
        "disparitas, serta provinsi padat penduduk (Jawa Barat, Jawa Timur, Jawa Tengah) untuk "
        "menurunkan jumlah absolut balita stunting.",
    )
    add_bullet(
        doc,
        "Pemerataan dokter spesialis & integrasi data langsung: ",
        "Kesenjangan dokter spesialis 3,8× antara Jawa–Bali dan Nusa Tenggara memerlukan skema "
        "penugasan khusus disertai insentif serta penguatan rujukan telemedisin RS daerah. Pada "
        "pengembangan lanjut, skrip generator lokal sebaiknya diganti dengan alur integrasi data "
        "(ETL) langsung dari portal Satu Data Kesehatan Kemenkes dan Web API BPS untuk 38 provinsi.",
    )

    add_h2(doc, "Sitasi Sumber Dataset Resmi", space_before=6.0)
    refs = [
        "Badan Kebijakan Pembangunan Kesehatan (BKPK), Kementerian Kesehatan RI. (2020–2023). Buku Saku Hasil Survei Status Gizi Indonesia (SSGI) 2019, 2021, dan 2022.",
        "Badan Kebijakan Pembangunan Kesehatan (BKPK), Kementerian Kesehatan RI. (2024). Survei Kesehatan Indonesia (SKI) 2023 Dalam Angka.",
        "Kementerian Kesehatan RI. (2020–2024). Profil Kesehatan Indonesia Tahun 2019–2023. Jakarta: Pusat Data dan Teknologi Informasi.",
        "Badan Pusat Statistik (BPS). (2020–2024). Profil Statistik Kesehatan dan Statistik Indonesia. Jakarta: BPS RI.",
        "World Health Organization (WHO). Global Health Observatory — Medical Doctors Density Benchmark (1,00 per 1.000 penduduk).",
        "BAKOSURTANAL / Badan Informasi Geospasial (BIG). Peta Batas Administrasi Provinsi Indonesia Skala 1 : 250.000.",
    ]
    for i, ref in enumerate(refs, start=1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.65)
        p.paragraph_format.first_line_indent = Cm(-0.65)
        p.paragraph_format.space_after = Pt(2.2)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(f"[{i}]  {ref}")
        r.font.name = FONT_NAME
        r.font.size = Pt(9.1)
        r.font.color.rgb = RGB_INK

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
