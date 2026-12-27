"""Build the Chinese Word report from structured content, figures and tables."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import report_content as RC  # noqa: E402

FIG = ROOT / "figures"
NAVY = "0B1F3A"
BLUE = "2563EB"
TEAL = "0F766E"
INK = "172B4D"
MUTED = "52637A"
LINE = "CBD5E1"


def rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color.replace("#", ""))


def set_fonts(target, latin: str, eastasia: str, size: float | None = None, bold: bool | None = None, color: str | None = None):
    target.font.name = latin
    rpr = target.element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn("w:" + attr), None)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), eastasia)
    if size is not None:
        target.font.size = Pt(size)
    if bold is not None:
        target.font.bold = bold
    if color is not None:
        target.font.color.rgb = rgb(color)


def run_font(run, latin="Times New Roman", eastasia="宋体", size=12, bold=None, color=None):
    run.font.name = latin
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn("w:" + attr), None)
    rfonts.set(qn("w:ascii"), latin)
    rfonts.set(qn("w:hAnsi"), latin)
    rfonts.set(qn("w:eastAsia"), eastasia)
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold
    if color:
        run.font.color.rgb = rgb(color)


def shade(element, fill: str):
    tcpr = element.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcpr.append(shd)


def shade_par(par, fill: str):
    ppr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    ppr.append(shd)


def paragraph_border(par, color=BLUE, sz=14, side="bottom", space=4):
    ppr = par._p.get_or_add_pPr()
    pbdr = ppr.find(qn("w:pBdr"))
    if pbdr is None:
        pbdr = OxmlElement("w:pBdr")
        ppr.append(pbdr)
    el = OxmlElement("w:" + side)
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(sz))
    el.set(qn("w:space"), str(space))
    el.set(qn("w:color"), color)
    pbdr.append(el)


def set_cell_margins(table, top=55, bottom=55, left=95, right=95):
    tblpr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for side, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement("w:" + side)
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblpr.append(mar)


def add_field(par, instruction, size=9, color=MUTED):
    run = par.add_run()
    run_font(run, "Times New Roman", "宋体", size, False, color)
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(text)
    run._r.append(end)


def add_inline(par, text: str, size=12, color=INK, italic=False):
    pieces = re.split(r"(\*\*.*?\*\*|`.*?`)", text)
    for piece in pieces:
        if not piece:
            continue
        if piece.startswith("**") and piece.endswith("**") and len(piece) > 4:
            run = par.add_run(piece[2:-2])
            run_font(run, "Times New Roman", "宋体", size, True, color)
        elif piece.startswith("`") and piece.endswith("`") and len(piece) > 2:
            run = par.add_run(piece[1:-1])
            run_font(run, "Consolas", "微软雅黑", max(8.5, size - 1.5), False, "1D4ED8")
        else:
            run = par.add_run(piece)
            run_font(run, "Times New Roman", "宋体", size, False, color)
        run.font.italic = italic if not (piece.startswith("`") and piece.endswith("`")) else False


def style_doc(doc: Document):
    styles = doc.styles
    normal = styles["Normal"]
    set_fonts(normal, "Times New Roman", "宋体", 12)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(0)
    pf.space_before = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    h1 = styles["Heading 1"]
    set_fonts(h1, "Microsoft YaHei", "微软雅黑", 18, True, NAVY)
    h1.paragraph_format.page_break_before = True
    h1.paragraph_format.keep_with_next = True
    h1.paragraph_format.space_before = Pt(0)
    h1.paragraph_format.space_after = Pt(15)
    h1.paragraph_format.line_spacing = 1.15

    h2 = styles["Heading 2"]
    set_fonts(h2, "Microsoft YaHei", "微软雅黑", 13.5, True, NAVY)
    h2.paragraph_format.keep_with_next = True
    h2.paragraph_format.space_before = Pt(12)
    h2.paragraph_format.space_after = Pt(5)
    h2.paragraph_format.line_spacing = 1.15

    for s in ("Caption",):
        st = styles[s]
        set_fonts(st, "Microsoft YaHei", "微软雅黑", 9, False, MUTED)
        st.paragraph_format.space_before = Pt(3)
        st.paragraph_format.space_after = Pt(3)
        st.paragraph_format.line_spacing = 1.1
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER


def page_setup(section):
    section.page_width, section.page_height = Cm(21), Cm(29.7)
    section.top_margin, section.bottom_margin = Cm(2.35), Cm(2.15)
    section.left_margin = section.right_margin = Cm(2.6)
    section.header_distance, section.footer_distance = Cm(1.15), Cm(1.05)


def add_cover(doc: Document):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("企业管理与先进制造生产  ·  课程大作业")
    run_font(r, "Microsoft YaHei", "微软雅黑", 11.5, True, BLUE)
    paragraph_border(p, BLUE, 18, "bottom", 8)
    for _ in range(2):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.42
    r = p.add_run("基于遗传算法的 ABB IRB 120")
    run_font(r, "Microsoft YaHei", "微软雅黑", 25.5, True, NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.42
    r = p.add_run("工业机器人减速器轴系装配工作站")
    run_font(r, "Microsoft YaHei", "微软雅黑", 25.5, True, NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.42
    r = p.add_run("路径规划与生产效能优化")
    run_font(r, "Microsoft YaHei", "微软雅黑", 25.5, True, NAVY)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(15)
    r = p.add_run("——管理目标与工程约束耦合的建模、算法与仿真")
    run_font(r, "Microsoft YaHei", "微软雅黑", 13.5, False, MUTED)
    for _ in range(3):
        doc.add_paragraph()
    info = [
        ("课程名称", "企业管理与先进制造生产"),
        ("专业", "机械设计制造及其自动化"),
        ("学生姓名", "________________"),
        ("学    号", "________________"),
        ("班    级", "________________"),
        ("指导教师", "________________"),
        ("完成日期", "2026 年 12 月"),
    ]
    table = doc.add_table(rows=len(info), cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, (k, v) in enumerate(info):
        row = table.rows[i]
        row.height = Cm(0.82)
        for j, text in enumerate((k, v)):
            cell = row.cells[j]
            cell.width = Cm(3.5 if j == 0 else 8.7)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            par = cell.paragraphs[0]
            par.paragraph_format.space_after = Pt(0)
            par.paragraph_format.space_before = Pt(0)
            par.alignment = WD_ALIGN_PARAGRAPH.LEFT if j else WD_ALIGN_PARAGRAPH.RIGHT
            run = par.add_run(text)
            run_font(run, "Microsoft YaHei" if j == 0 else "SimSun", "微软雅黑" if j == 0 else "宋体", 11.5, j == 0, MUTED if j == 0 else INK)
    for _ in range(4):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("课程教学研究  ·  模型参数、数据来源与适用边界见正文")
    run_font(r, "Microsoft YaHei", "微软雅黑", 9.5, False, MUTED)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("2026 年 12 月")
    run_font(r, "Microsoft YaHei", "微软雅黑", 10.5, False, MUTED)


def add_heading(doc: Document, text: str, level: int):
    p = doc.add_paragraph(style="Heading 1" if level == 1 else "Heading 2")
    r = p.add_run(text)
    if level == 1:
        run_font(r, "Microsoft YaHei", "微软雅黑", 18, True, NAVY)
        paragraph_border(p, "60A5FA", 12, "bottom", 4)
    else:
        run_font(r, "Microsoft YaHei", "微软雅黑", 13.5, True, NAVY)
    return p


def add_body(doc: Document, text: str, bullet=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bullet:
        pf.left_indent = Cm(0.75)
        pf.first_line_indent = Cm(-0.45)
        r = p.add_run("•  ")
        run_font(r, "Times New Roman", "宋体", 12, True, BLUE)
    else:
        pf.first_line_indent = Cm(0.74)
    add_inline(p, text)
    return p


def add_equation(doc: Document, text: str, number: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.tab_stops.add_tab_stop(Cm(7.7), WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(Cm(15.6), WD_TAB_ALIGNMENT.RIGHT)
    p.add_run("\t")
    r = p.add_run(text)
    run_font(r, "Cambria Math", "宋体", 10.5, False, INK)
    p.add_run("\t")
    r = p.add_run(f"（{number}）")
    run_font(r, "Times New Roman", "宋体", 10.5, False, INK)


def add_code(doc: Document, caption: str, text: str):
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    cap.paragraph_format.keep_with_next = True
    cap.paragraph_format.space_before = Pt(5)
    cap.paragraph_format.space_after = Pt(2)
    r = cap.add_run(caption)
    run_font(r, "Microsoft YaHei", "微软雅黑", 9, True, MUTED)
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.28)
    p.paragraph_format.right_indent = Cm(0.2)
    p.paragraph_format.line_spacing = 1.02
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(8)
    p.paragraph_format.keep_together = True
    shade_par(p, "F3F6FA")
    paragraph_border(p, "CBD5E1", 5, "left", 6)
    lines = text.splitlines()
    for i, line in enumerate(lines):
        r = p.add_run(line)
        run_font(r, "Consolas", "微软雅黑", 8.4, False, "1F2937")
        if i < len(lines) - 1:
            r.add_break()


def add_figure(doc: Document, block: dict):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(str(FIG / block["name"]), width=Cm(block["width_cm"]))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(0)
    cap.paragraph_format.space_after = Pt(0)
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(block["caption"])
    run_font(r, "Microsoft YaHei", "微软雅黑", 8.8, True, INK)
    src = doc.add_paragraph()
    src.alignment = WD_ALIGN_PARAGRAPH.CENTER
    src.paragraph_format.space_before = Pt(1)
    src.paragraph_format.space_after = Pt(8)
    r = src.add_run(block["source"])
    run_font(r, "Microsoft YaHei", "微软雅黑", 7.6, False, MUTED)


def add_table(doc: Document, table_id: str):
    d = RC.TABLES[table_id]
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.keep_with_next = True
    cap.paragraph_format.space_before = Pt(5)
    cap.paragraph_format.space_after = Pt(2)
    r = cap.add_run(d["caption"])
    run_font(r, "Microsoft YaHei", "微软雅黑", 9.2, True, NAVY)
    rows = [d["header"]] + d["rows"]
    table = doc.add_table(rows=len(rows), cols=len(d["header"]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_cell_margins(table)
    # table header row repeat and no row split
    trpr = table.rows[0]._tr.get_or_add_trPr()
    header_flag = OxmlElement("w:tblHeader")
    header_flag.set(qn("w:val"), "true")
    trpr.append(header_flag)
    fs = 7.8 if len(d["header"]) >= 7 else 8.8
    for i, row in enumerate(rows):
        table.rows[i]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for j, value in enumerate(row):
            cell = table.rows[i].cells[j]
            cell.width = Cm(d["widths"][j])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if i == 0:
                shade(cell._tc, NAVY if len(d["header"]) >= 7 else BLUE)
            elif i % 2 == 0:
                shade(cell._tc, "F2F6FB")
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.keep_with_next = i < len(rows) - 1
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 or j == 0 or (len(row) > 1 and j == len(row) - 1 and len(str(value)) <= 6) else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(value))
            if i == 0:
                run_font(r, "Microsoft YaHei", "微软雅黑", fs, True, "FFFFFF")
            else:
                run_font(r, "Times New Roman", "宋体", fs, j == 0, INK)
    src = doc.add_paragraph()
    src.paragraph_format.space_before = Pt(2)
    src.paragraph_format.space_after = Pt(8)
    src.paragraph_format.line_spacing = 1.15
    r = src.add_run(d["source"].replace("`", ""))
    run_font(r, "Microsoft YaHei", "微软雅黑", 7.6, False, MUTED)


def add_reference(doc: Document, text: str):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.72)
    pf.first_line_indent = Cm(-0.72)
    pf.line_spacing = 1.25
    pf.space_after = Pt(2.5)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    m = re.match(r"(\[\d+\])\s*(.*)", text)
    if m:
        r = p.add_run(m.group(1) + " ")
        run_font(r, "Times New Roman", "宋体", 10, True, NAVY)
        add_inline(p, m.group(2), 10.2)
    else:
        add_inline(p, text, 10.2)


def add_header_footer(section):
    section.header.is_linked_to_previous = False
    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = hp.add_run("基于遗传算法的 ABB IRB 120 轴系装配工作站路径规划与生产效能优化")
    run_font(r, "Microsoft YaHei", "微软雅黑", 8, False, MUTED)
    paragraph_border(hp, "CBD5E1", 4, "bottom", 3)
    section.footer.is_linked_to_previous = False
    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run("第 ")
    run_font(r, "Times New Roman", "宋体", 9, False, MUTED)
    add_field(fp, "PAGE")
    r = fp.add_run(" 页  /  共 ")
    run_font(r, "Times New Roman", "宋体", 9, False, MUTED)
    add_field(fp, "NUMPAGES")
    r = fp.add_run(" 页")
    run_font(r, "Times New Roman", "宋体", 9, False, MUTED)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "1")
    section._sectPr.append(pg)


def add_toc(doc: Document, outline, page_map):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("目  录")
    run_font(r, "Microsoft YaHei", "微软雅黑", 21, True, NAVY)
    paragraph_border(p, "60A5FA", 12, "bottom", 5)
    for level, text in outline:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0 if level == 1 else 0.75)
        pf.first_line_indent = Cm(0)
        pf.line_spacing = 1.1
        pf.space_before = Pt(7 if level == 1 else 0)
        pf.space_after = Pt(0)
        pf.tab_stops.add_tab_stop(Cm(15.75), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = p.add_run(text)
        run_font(r, "Microsoft YaHei" if level == 1 else "SimSun", "微软雅黑" if level == 1 else "宋体", 11.2 if level == 1 else 10.6, level == 1, NAVY if level == 1 else INK)
        r = p.add_run("\t" + (str(page_map.get(text, "00")) if page_map else "00"))
        run_font(r, "Times New Roman", "宋体", 10.6, level == 1, NAVY if level == 1 else INK)


def build(out_path: Path, toc_json: Path | None = None):
    page_map = None
    if toc_json and toc_json.exists():
        page_map = json.loads(toc_json.read_text(encoding="utf-8"))
    outline = [(1 if b["type"] == "h1" else 2, b["text"]) for b in RC.BLOCKS if b["type"] in ("h1", "h2")]
    doc = Document()
    style_doc(doc)
    sec1 = doc.sections[0]
    page_setup(sec1)
    doc.core_properties.title = "基于遗传算法的ABB IRB 120工业机器人减速器轴系装配工作站路径规划与生产效能优化"
    doc.core_properties.subject = "企业管理与先进制造生产课程大作业"
    doc.core_properties.author = "irb120-shaftcell-ga contributors"
    doc.core_properties.keywords = "工业机器人;遗传算法;路径规划;装配工作站;生产效能"
    add_cover(doc)
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    page_setup(sec2)
    add_header_footer(sec2)
    # Abstract
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(15)
    r = p.add_run("摘  要")
    run_font(r, "Microsoft YaHei", "微软雅黑", 20, True, NAVY)
    for text in (RC.ABSTRACT, RC.ABSTRACT2, RC.ABSTRACT3, RC.ABSTRACT4):
        add_body(doc, text)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run("关键词：")
    run_font(r, "Microsoft YaHei", "微软雅黑", 12, True, NAVY)
    r = p.add_run(RC.KEYWORDS)
    run_font(r, "Times New Roman", "宋体", 12, False, INK)
    doc.add_page_break()
    add_toc(doc, outline, page_map)
    # Main content; Heading 1 has page_break_before so body starts fresh.
    for b in RC.BLOCKS:
        t = b["type"]
        if t == "h1":
            add_heading(doc, b["text"], 1)
        elif t == "h2":
            add_heading(doc, b["text"], 2)
        elif t == "p":
            add_body(doc, b["text"])
        elif t == "bullet":
            add_body(doc, b["text"].replace("**", ""), bullet=True)
        elif t == "eq":
            add_equation(doc, b["text"], b["number"])
        elif t == "fig":
            add_figure(doc, b)
        elif t == "table":
            add_table(doc, b["id"])
        elif t == "code":
            add_code(doc, b["caption"], b["text"])
        elif t == "ref":
            add_reference(doc, b["text"])
        else:
            raise ValueError(t)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    # Counts are diagnostic only; the paragraph text excludes tables to stay conservative.
    cjk = 0
    for b in RC.BLOCKS:
        if b["type"] not in ("h1", "h2", "ref", "code"):
            cjk += len(re.findall(r"[\u4e00-\u9fff]", b.get("text", "")))
    print(f"wrote {out_path} ({out_path.stat().st_size} bytes)")
    print("CJK characters in paragraphs/equations/bullets (excluding headings/refs/tables/code):", cjk)
    print("TOC entries:", len(outline), "page_map entries:", len(page_map or {}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "docs" / "report.docx"))
    parser.add_argument("--toc-json", default=None)
    args = parser.parse_args()
    build(Path(args.out), Path(args.toc_json) if args.toc_json else None)


if __name__ == "__main__":
    main()
