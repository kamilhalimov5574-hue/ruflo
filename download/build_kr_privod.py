#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка курсовой работы «Привод ленточного транспортера для зерна»
(Халимов К.Ф.) в оформлении по методическим материалам А.В. Костина
(«Механика ТБ (КР)-3»): перед каждой формулой — название определяемой
величины по алгоритму Костина, формула с номером, пояснения «где ...»,
числовая подстановка; в конце каждого расчёта — «Найдено: ...».

Разметка текста:
  ~{...}   — подстрочный индекс
  ^{...}   — надстрочный индекс
  *...*    — курсив (переменные в тексте)
Блоки CONTENT:
  ('h1', text) ('h2', text) ('h3', text)
  ('p', text)               — абзац с красной строкой
  ('pni', text)             — абзац без красной строки (отступ слева)
  ('named', name, [texts])  — название шага + текстовые строки под ним
  ('step', sect, name, formula, [where...], [calc...]) — формульный шаг,
        номер '(sect.N)' присваивается автоматически по порядку
  ('calc', text)            — одиночная центрированная подстановка
  ('found', text)           — итог «Найдено: ...»
  ('fig', file, caption, width_mm)
  ('shafts_table',)         — таблица валов п.1.2
  ('break',)                — разрыв страницы
"""
import os, re, sys
from copy import deepcopy

BASE = os.path.dirname(os.path.abspath(__file__))
FIGDIR = os.path.join(BASE, "figs_kr")
OUT_DOCX = os.path.join(BASE, "Khalimov_KR_privod_zerna_po_Kostinu.docx")
OUT_PDF = os.path.join(BASE, "Khalimov_KR_privod_zerna_po_Kostinu.pdf")

# ---------------------------------------------------------------- markup
_TOKEN = re.compile(r"~{(?P<subb>[^{}]*)}|\^\{(?P<sup>[^{}]*)\}|~(?P<sub>[^~]{1,20})~")

def parse_markup(s):
    """-> list of (text, kind, italic, bold) kind in norm|sub|sup.
    '**..**' bold handled by caller via separate handling in renderers.
    Подстрочные индексы: ~{...} или ~...~; надстрочные: ^{...}."""
    out = []
    # split by bold/italic markers first
    parts = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*)", s)
    for part in parts:
        if not part:
            continue
        bold = italic = False
        if part.startswith("**") and part.endswith("**"):
            bold, part = True, part[2:-2]
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            italic, part = True, part[1:-1]
        pos = 0
        for m in _TOKEN.finditer(part):
            if m.start() > pos:
                out.append((part[pos:m.start()], "norm", italic, bold))
            if m.group("sup") is not None:
                out.append((m.group("sup"), "sup", italic, bold))
            else:
                txt = m.group("subb") if m.group("subb") is not None else m.group("sub")
                out.append((txt, "sub", italic, bold))
            pos = m.end()
        if pos < len(part):
            out.append((part[pos:], "norm", italic, bold))
    return out

def _alpha_split(txt):
    """split into alpha / non-alpha chunks for formula italics"""
    return re.findall(r"[A-Za-zА-Яа-яЁёα-ωΑ-ΩΔηπξλστφμ√Σ]+|[^A-Za-zА-Яа-яЁёα-ωΑ-ΩΔηπξλστφμ√Σ]+", txt)

# ---------------------------------------------------------------- DOCX
def build_docx(content, toc_pages):
    from docx import Document
    from docx.shared import Pt, Mm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER, WD_LINE_SPACING
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.section import WD_SECTION
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin = sec.bottom_margin = Mm(20)
    sec.left_margin = sec.right_margin = Mm(20)
    sec.different_first_page_header_footer = True

    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(14)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.paragraph_format.line_spacing = 1.5
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.space_before = Pt(0)

    # footer page number (field), first page different -> no number on title
    footer_p = sec.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = footer_p.add_run()
    fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
    run._r.append(fld1); run2 = footer_p.add_run(); run2._r.append(instr)
    run3 = footer_p.add_run(); run3._r.append(fld2)
    for r in footer_p.runs:
        r.font.name = "Times New Roman"; r.font.size = Pt(14)

    def para(text="", align=None, bold=False, size=14, indent=None, left=None,
             before=0, after=0, ls=1.5, keep_next=False, caps=False):
        p = doc.add_paragraph()
        if align: p.alignment = align
        pf = p.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.line_spacing = ls
        if indent is not None: pf.first_line_indent = Mm(indent)
        if left is not None: pf.left_indent = Mm(left)
        pf.keep_with_next = keep_next
        if text:
            add_text(p, text, bold=bold, size=size, caps=caps)
        return p

    ALPHA = re.compile(r"[A-Za-zА-Яа-яЁёα-ωΑ-ΩΔηπξλστφμ√Σ]")
    def add_text(p, text, bold=False, size=14, formula=False, caps=False):
        for txt, kind, italic, b in parse_markup(text):
            if formula and kind == "norm":
                chunks = [(c, bool(ALPHA.search(c))) for c in _alpha_split(txt)]
            else:
                chunks = [(txt, italic)]
            for chunk, ital in chunks:
                if not chunk:
                    continue
                r = p.add_run(chunk)
                r.font.name = "Times New Roman"; r.font.size = Pt(size)
                r.bold = bold or b
                r.italic = ital
                if kind == "sub": r.font.subscript = True
                if kind == "sup": r.font.superscript = True
                if caps: r.font.all_caps = True
        return p

    def no_borders(table):
        tbl = table._tbl; tblPr = tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement(f"w:{edge}")
            el.set(qn("w:val"), "nil"); el.set(qn("w:sz"), "0")
            el.set(qn("w:space"), "0"); el.set(qn("w:color"), "auto")
            borders.append(el)
        tblPr.append(borders)

    counters = {}
    def next_num(sect):
        counters[sect] = counters.get(sect, 0) + 1
        return f"({sect}.{counters[sect]})"

    for block in content:
        kind = block[0]
        if kind == "break":
            doc.add_page_break()
        elif kind == "h1":
            if doc.paragraphs and len(doc.paragraphs) > 1:
                pass
            p = para(block[1], align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=16,
                     before=0, after=12, ls=1.0, keep_next=True)
            p.paragraph_format.page_break_before = True
        elif kind == "h2":
            para(block[1], align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, before=6, after=6,
                 ls=1.0, keep_next=True)
        elif kind == "h3":
            para(block[1], bold=True, left=0, before=9, after=3, ls=1.0, keep_next=True)
        elif kind == "p":
            para(block[1], align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=12.5)
        elif kind == "pni":
            para(block[1], align=WD_ALIGN_PARAGRAPH.JUSTIFY, left=12.5)
        elif kind == "named":
            para(block[1], left=12.5, before=6, keep_next=True)
            for t in block[2]:
                para(t, align=WD_ALIGN_PARAGRAPH.JUSTIFY, left=12.5, ls=1.25)
        elif kind == "found":
            p = para("", left=12.5, before=6)
            add_text(p, "**Найдено:** " + block[1])
        elif kind == "calc":
            para(block[1], align=WD_ALIGN_PARAGRAPH.CENTER, ls=1.25)
        elif kind == "step":
            _, sect, name, formula, where, calcs = block
            num = next_num(sect)
            para(name, left=12.5, before=6, keep_next=True)
            tbl = doc.add_table(rows=1, cols=2)
            tbl.autofit = False
            tbl.columns[0].width = Mm(152); tbl.columns[1].width = Mm(20)
            no_borders(tbl)
            c0, c1 = tbl.rows[0].cells
            for c in (c0, c1):
                tcPr = c._tc.get_or_add_tcPr()
                mar = OxmlElement("w:tcMar")
                for edge, v in (("top", "0"), ("bottom", "0"), ("left", "0"), ("right", "0")):
                    el = OxmlElement(f"w:{edge}"); el.set(qn("w:w"), v); el.set(qn("w:type"), "dxa"); mar.append(el)
                tcPr.append(mar)
            pf0 = c0.paragraphs[0]; pf0.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pf0.paragraph_format.keep_with_next = True
            pf0.paragraph_format.line_spacing = 1.25
            add_text(pf0, formula, formula=True)
            pf1 = c1.paragraphs[0]; pf1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            pf1.paragraph_format.keep_with_next = True
            r = pf1.add_run(num); r.font.name = "Times New Roman"; r.font.size = Pt(14)
            for i, wline in enumerate(where):
                last = (i == len(where) - 1) and not calcs
                para(wline, left=25, ls=1.25, align=WD_ALIGN_PARAGRAPH.LEFT, keep_next=not last)
            for j, cline in enumerate(calcs):
                para(cline, align=WD_ALIGN_PARAGRAPH.CENTER, ls=1.25,
                     keep_next=(j < len(calcs) - 1))
        elif kind == "fig":
            _, fname, caption, width_mm = block
            p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            p.add_run().add_picture(os.path.join(FIGDIR, fname), width=Mm(width_mm))
            para(caption, align=WD_ALIGN_PARAGRAPH.CENTER, size=13, after=6, ls=1.0)
        elif kind == "shafts_table":
            cap = para("**Таблица 1.1 — Исходные данные для расчёта передач привода**",
                       align=WD_ALIGN_PARAGRAPH.CENTER, size=13, before=6, after=4, ls=1.0, keep_next=True)
            rows = [
                ["Вал", "n, мин^{-1}", "ω, рад/с", "P, кВт", "T, Н·м"],
                ["0 — двигатель", "1440", "150,8", "6,426", "42,6"],
                ["1 — быстроходный редуктора", "720", "75,4", "6,169", "81,8"],
                ["2 — тихоходный редуктора", "343,9", "36,0", "5,865", "162,9"],
                ["3 — барабан", "171,9", "18,0", "5,40", "300,0"],
            ]
            tbl = doc.add_table(rows=len(rows), cols=5)
            tbl.style = "Table Grid"; tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            widths = [Mm(58), Mm(28), Mm(28), Mm(28), Mm(28)]
            for ri, row in enumerate(rows):
                for ci, val in enumerate(row):
                    cell = tbl.rows[ri].cells[ci]
                    cell.width = widths[ci]
                    p = cell.paragraphs[0]
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    p.paragraph_format.line_spacing = 1.0
                    p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
                    add_text(p, val, bold=(ri == 0), size=12)
                    if ri == 0:
                        tcPr = cell._tc.get_or_add_tcPr()
                        shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "D9D9D9"); shd.set(qn("w:val"), "clear")
                        tcPr.append(shd)
        elif kind == "title":
            for line, bold, size, before, after in block[1]:
                para(line, align=WD_ALIGN_PARAGRAPH.CENTER, bold=bold, size=size,
                     before=before, after=after, ls=1.15)
        elif kind == "toc":
            para("СОДЕРЖАНИЕ", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=16, before=0, after=12, ls=1.0)
            for lvl, title, key in TOC_ENTRIES:
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.line_spacing = 1.3; pf.space_after = Pt(1)
                pf.left_indent = Mm(0 if lvl == 1 else 10)
                pf.tab_stops.add_tab_stop(Mm(170), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
                runs_text = title + "\t" + str(toc_pages.get(key, ""))
                r = p.add_run()
                r.font.name = "Times New Roman"; r.font.size = Pt(14); r.bold = (lvl == 1)
                # write via add_text on paragraph to allow markup in titles
                p.clear()
                add_text(p, title, bold=(lvl == 1))
                r = p.add_run("\t" + str(toc_pages.get(key, "")))
                r.font.name = "Times New Roman"; r.font.size = Pt(14); r.bold = (lvl == 1)
        elif kind == "refs":
            for i, ref in enumerate(block[1], 1):
                p = para(f"{i}. {ref}", align=WD_ALIGN_PARAGRAPH.JUSTIFY, left=12.5, ls=1.25)
                p.paragraph_format.first_line_indent = Mm(0)
        else:
            raise ValueError(f"unknown block {kind!r}")
    doc.save(OUT_DOCX)
    return OUT_DOCX

# ---------------------------------------------------------------- PDF
def build_pdf(content, toc_pages, path=None):
    path = path or OUT_PDF
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                     Spacer, Table, TableStyle, Image, PageBreak,
                                     KeepTogether, HRFlowable)

    serif = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
    serif_b = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
    pdfmetrics.registerFont(TTFont("Serif", serif))
    pdfmetrics.registerFont(TTFont("Serif-Bold", serif_b))
    from reportlab.lib.fonts import addMapping
    addMapping("Serif", 0, 0, "Serif")
    addMapping("Serif", 1, 0, "Serif-Bold")
    addMapping("Serif", 0, 1, "Serif")        # italic -> regular (no italic TTF)
    addMapping("Serif", 1, 1, "Serif-Bold")

    W, H = A4
    def on_page(canv, doc):
        canv.saveState()
        if canv.getPageNumber() > 1:
            canv.setFont("Serif", 14)
            canv.drawCentredString(W / 2, 15 * mm, str(canv.getPageNumber()))
        canv.restoreState()

    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                          topMargin=20 * mm, bottomMargin=20 * mm,
                          title="Курсовая работа. Привод ленточного транспортера для зерна",
                          author="Халимов К.Ф.")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame], onPage=on_page)])

    def S(name, **kw):
        base = dict(fontName="Serif", fontSize=12.5, leading=18.75, alignment=TA_JUSTIFY,
                    spaceAfter=0, spaceBefore=0)
        base.update(kw)
        return ParagraphStyle(name, **base)

    body = S("body", firstLineIndent=12.5 * mm)
    pni = S("pni", leftIndent=12.5 * mm)
    name_st = S("name", leftIndent=12.5 * mm, spaceBefore=6, leading=18)
    where_st = S("where", leftIndent=25 * mm, leading=16, alignment=TA_LEFT)
    calc_st = S("calc", alignment=TA_CENTER, leading=16, spaceBefore=2, spaceAfter=2)
    found_st = S("found", leftIndent=12.5 * mm, spaceBefore=6, leading=18)
    h1 = S("h1", fontName="Serif-Bold", fontSize=14, leading=18, alignment=TA_CENTER,
           spaceAfter=12, pageBreakBefore=1)
    h1_first = S("h1f", fontName="Serif-Bold", fontSize=14, leading=18, alignment=TA_CENTER, spaceAfter=12)
    h2 = S("h2", fontName="Serif-Bold", fontSize=12.5, leading=17, alignment=TA_CENTER,
           spaceBefore=6, spaceAfter=6)
    h3 = S("h3", fontName="Serif-Bold", fontSize=12.5, leading=17, spaceBefore=9, spaceAfter=3)
    cap_st = S("cap", fontSize=11.5, leading=15, alignment=TA_CENTER, spaceBefore=2, spaceAfter=6)
    form_st = S("form", fontSize=13, leading=17, alignment=TA_CENTER)
    num_st = S("num", fontSize=12.5, leading=17, alignment=TA_RIGHT)
    toc_st = S("toc", fontSize=12.5, leading=17, alignment=TA_LEFT)
    toc_b = S("tocb", fontName="Serif-Bold", fontSize=12.5, leading=17, alignment=TA_LEFT)
    toc_sub = S("toc2", fontSize=12.5, leading=17, alignment=TA_LEFT, leftIndent=10*mm)

    import html as _html
    def to_xml(text, formula=False):
        out = []
        for txt, kind, italic, bold in parse_markup(text):
            if formula and kind == "norm":
                chunks = [(c, bool(_alpha_split(c) and re.search(r"[A-Za-zА-Яа-яЁёα-ωΑ-ΩΔηπξλστφμ√Σ]", c))) for c in _alpha_split(txt)]
            else:
                chunks = [(txt, italic)]
            for chunk, ital in chunks:
                if not chunk:
                    continue
                e = _html.escape(chunk)
                if kind == "sub":
                    e = f'<sub>{e}</sub>'
                elif kind == "sup":
                    e = f'<super>{e}</super>'
                if bold:
                    e = f"<b>{e}</b>"
                elif ital:
                    e = f"<i>{e}</i>"
                out.append(e)
        return "".join(out)

    story = []
    counters = {}
    def next_num(sect):
        counters[sect] = counters.get(sect, 0) + 1
        return f"({sect}.{counters[sect]})"

    first_h1 = True
    for block in content:
        kind = block[0]
        if kind == "break":
            story.append(PageBreak())
        elif kind == "h1":
            stl = h1_first if first_h1 else h1
            first_h1 = False
            story.append(Paragraph(to_xml(block[1]), stl))
        elif kind == "h2":
            story.append(Paragraph(to_xml(block[1]), h2))
        elif kind == "h3":
            story.append(Paragraph(to_xml(block[1]), h3))
        elif kind == "p":
            story.append(Paragraph(to_xml(block[1]), body))
        elif kind == "pni":
            story.append(Paragraph(to_xml(block[1]), pni))
        elif kind == "named":
            story.append(Paragraph(to_xml(block[1]), name_st))
            for t in block[2]:
                story.append(Paragraph(to_xml(t), S("nmd", parent=pni, leading=16)))
        elif kind == "found":
            story.append(Paragraph(to_xml("**Найдено:** " + block[1]), found_st))
        elif kind == "calc":
            story.append(Paragraph(to_xml(block[1]), calc_st))
        elif kind == "step":
            _, sect, name, formula, where, calcs = block
            num = next_num(sect)
            items = [Paragraph(to_xml(name), name_st)]
            ft = Table([[Paragraph(to_xml(formula, formula=True), form_st),
                         Paragraph(num, num_st)]],
                       colWidths=[152 * mm, 20 * mm])
            ft.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                    ("TOPPADDING", (0, 0), (-1, -1), 1),
                                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
            items.append(ft)
            for wline in where:
                items.append(Paragraph(to_xml(wline), where_st))
            for cline in calcs:
                items.append(Paragraph(to_xml(cline, formula=True), calc_st))
            story.append(KeepTogether(items))
        elif kind == "fig":
            _, fname, caption, width_mm = block
            img = Image(os.path.join(FIGDIR, fname), width=width_mm * mm, height=width_mm * mm)
            iw, ih = img.imageWidth, img.imageHeight
            img.drawHeight = width_mm * mm * ih / iw
            img.hAlign = "CENTER"
            story.append(KeepTogether([Spacer(1, 3 * mm), img,
                                       Paragraph(to_xml(caption), cap_st)]))
        elif kind == "shafts_table":
            rows = [
                [Paragraph(to_xml("**Вал**"), S("th", alignment=TA_CENTER, fontSize=11.5, leading=14)),
                 Paragraph(to_xml("n, мин^{−1}"), S("th2", alignment=TA_CENTER, fontSize=11.5, leading=14)),
                 Paragraph(to_xml("ω, рад/с"), S("th3", alignment=TA_CENTER, fontSize=11.5, leading=14)),
                 Paragraph(to_xml("P, кВт"), S("th4", alignment=TA_CENTER, fontSize=11.5, leading=14)),
                 Paragraph(to_xml("T, Н·м"), S("th5", alignment=TA_CENTER, fontSize=11.5, leading=14))],
            ]
            data = [["0 — двигатель", "1440", "150,8", "6,426", "42,6"],
                    ["1 — быстроходный редуктора", "720", "75,4", "6,169", "81,8"],
                    ["2 — тихоходный редуктора", "343,9", "36,0", "5,865", "162,9"],
                    ["3 — барабан", "171,9", "18,0", "5,40", "300,0"]]
            cell_st = S("cell", alignment=TA_CENTER, fontSize=11.5, leading=14)
            cell_l = S("celll", alignment=TA_LEFT, fontSize=11.5, leading=14)
            for ri, row in enumerate(data):
                rows.append([Paragraph(to_xml(row[0]), cell_l)] +
                            [Paragraph(to_xml(c, formula=True), cell_st) for c in row[1:]])
            story.append(Paragraph(to_xml("Таблица 1.1 — Исходные данные для расчёта передач привода"),
                                   S("tcap", alignment=TA_CENTER, fontSize=11.5, leading=15, spaceBefore=6, spaceAfter=4)))
            t = Table(rows, colWidths=[58 * mm, 28 * mm, 28 * mm, 28 * mm, 28 * mm], repeatRows=1)
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                                   ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9D9D9")),
                                   ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                   ("TOPPADDING", (0, 0), (-1, -1), 3),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
            story.append(t)
        elif kind == "title":
            for line, bold, size, before, after in block[1]:
                stl = S("ttl", fontName="Serif-Bold" if bold else "Serif", fontSize=size * 0.89,
                        leading=size * 1.02, alignment=TA_CENTER, spaceBefore=before, spaceAfter=after)
                story.append(Paragraph(to_xml(line), stl))
        elif kind == "toc":
            story.append(Paragraph("СОДЕРЖАНИЕ", S("tocH", fontName="Serif-Bold", fontSize=14,
                                                  leading=18, alignment=TA_CENTER, spaceAfter=12)))
            rows = []
            for lvl, title, key in TOC_ENTRIES:
                pg = str(toc_pages.get(key, ""))
                stl = toc_b if lvl == 1 else toc_sub
                left = to_xml(title)
                rows.append([Paragraph(left, stl), Paragraph(pg, S("pg", alignment=TA_RIGHT,
                                                                    fontName="Serif-Bold" if lvl == 1 else "Serif",
                                                                    fontSize=12.5, leading=17))])
            t = Table(rows, colWidths=[152 * mm, 18 * mm])
            style = [("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                     ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
                     ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]
            for i in range(len(rows)):
                style.append(("LINEBELOW", (0, i), (0, i), 0.4, colors.black, None, (1, 3)))
            t.setStyle(TableStyle(style))
            story.append(t)
        elif kind == "refs":
            for i, ref in enumerate(block[1], 1):
                story.append(Paragraph(to_xml(f"{i}. {ref}"), S("ref", leftIndent=12.5 * mm, leading=16)))
        else:
            raise ValueError(f"unknown block {kind!r}")
    doc.build(story)
    return path

def find_heading_pages(pdf_path):
    """page numbers (1-based) of headings for TOC, via PyMuPDF if available"""
    try:
        import pymupdf
    except Exception:
        return {}
    doc = pymupdf.open(pdf_path)
    pages = {}
    def norm(s):
        return re.sub(r"\s+", " ", s).strip()
    for lvl, title, key in TOC_ENTRIES:
        target = norm(title)
        found = None
        for i in range(2, len(doc)):  # skip title + TOC pages (0-based from 3rd page)
            if target in norm(doc[i].get_text()):
                found = i + 1
                break
        if found:
            pages[key] = found
    return pages

# __CONTENT_HEAD__

TOC_ENTRIES = [
    (1, "ВВЕДЕНИЕ", "intro"),
    (1, "1 ЭНЕРГО-КИНЕМАТИЧЕСКИЙ РАСЧЁТ", "s1"),
    (2, "1.1 Выбор двигателя", "s11"),
    (2, "1.2 Определение исходных данных для расчёта передач привода", "s12"),
    (1, "2 РЕМЕННАЯ ПЕРЕДАЧА", "s2"),
    (2, "2.1 Общие сведения", "s21"),
    (2, "2.2 Основные размеры клиноременной передачи", "s22"),
    (2, "2.3 Расчёт передачи по тяговой способности", "s23"),
    (1, "3 ЦЕПНАЯ ПЕРЕДАЧА", "s3"),
    (2, "3.1 Общие сведения", "s31"),
    (2, "3.2 Расчёт передачи роликовой цепью", "s32"),
    (1, "4 РЕДУКТОР", "s4"),
    (2, "4.1 Общие сведения", "s41"),
    (2, "4.2 Основные размеры, проверка на прочность и силы в зацеплении", "s42"),
    (2, "4.3 Графическая компоновка редуктора и конструктивное определение размеров валов", "s43"),
    (2, "4.4 Подбор подшипников и уплотнений", "s44"),
    (2, "4.5 Расчёт быстроходного вала", "s45"),
    (2, "4.6 Расчёт тихоходного вала", "s46"),
    (2, "4.7 Подбор и расчёт шпонок", "s47"),
    (2, "4.8 Срок службы подшипников", "s48"),
    (2, "4.9 Подбор масла", "s49"),
    (2, "4.10 Расчёт корпусных деталей", "s410"),
    (1, "ЗАКЛЮЧЕНИЕ", "concl"),
    (1, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", "refs"),
]

CONTENT = [
("title", [
    ("МИНИСТЕРСТВО СЕЛЬСКОГО ХОЗЯЙСТВА РОССИЙСКОЙ ФЕДЕРАЦИИ", False, 14, 6, 0),
    ("ФЕДЕРАЛЬНОЕ ГОСУДАРСТВЕННОЕ БЮДЖЕТНОЕ ОБРАЗОВАТЕЛЬНОЕ УЧРЕЖДЕНИЕ ВЫСШЕГО ОБРАЗОВАНИЯ", False, 14, 18, 0),
    ("«УДМУРТСКИЙ ГОСУДАРСТВЕННЫЙ АГРАРНЫЙ УНИВЕРСИТЕТ»", False, 14, 6, 0),
    ("КУРСОВАЯ РАБОТА", True, 16, 36, 0),
    ("ПО ДИСЦИПЛИНЕ МЕХАНИКА ТМСМ01.05.00.00", False, 14, 24, 0),
    ("Тема: «Привод ленточного транспортера для зерна»", False, 14, 24, 0),
    ("(Задание 2, вариант 2)", False, 14, 6, 0),
    ("Выполнил студент 2 курса группы 32155", False, 14, 30, 0),
    ("_______________", False, 14, 12, 0),
    ("Халимов К.Ф.", False, 14, 6, 0),
    ("Подпись _______________", False, 14, 6, 0),
    ("Проверил преподаватель:", False, 14, 24, 0),
    ("_______________", False, 14, 12, 0),
    ("Костин А.В.", False, 14, 6, 0),
    ("День защиты _______________", False, 14, 24, 0),
    ("Оценка ____________________", False, 14, 6, 0),
    ("Подпись ___________________", False, 14, 6, 0),
    ("Ижевск, 2026 г.", False, 14, 6, 0),
]),
("break",),
("toc",),
("break",),
("h1", "ВВЕДЕНИЕ"),
("p", "Ленточные транспортёры широко применяются на предприятиях по переработке зерна. Приводной барабан приводится во вращение от электродвигателя через клиноременную передачу, одноступенчатый цилиндрический редуктор и цепную передачу. Привод работает при переменном режиме нагружения, поэтому наряду с расчётом по наибольшему длительно действующему моменту выполняется оценка эквивалентности нагружения и проверка по пиковой ступени."),
("p", "Редуктор — это механизм, предназначенный для понижения угловой скорости и одновременного повышения крутящего момента между двигателем и рабочей машиной. Стандартные асинхронные электродвигатели развивают частоту вращения порядка 750…3000 мин^{−1}, а барабану транспортёра требуется значительно меньшая частота вращения при высоком моменте; прямое подключение двигателя к барабану невозможно. Редуктор повышает крутящий момент и защищает рабочий орган от перегрузок."),
("p", "Клиноременная передача поставлена на быстроходной ступени: она работает при меньшей мощности и скорости, предохраняет привод от резких колебаний нагрузки и перегрузок за счёт возможного проскальзывания ремня. Цепная передача поставлена на тихоходной ступени, после редуктора: она передаёт вращение на барабан, расположенный на некотором расстоянии от редуктора, с постоянным передаточным числом."),
("p", "Цель работы: выполнить энерго-кинематический и прочностной расчёт элементов привода, обеспечить прочность и выносливость, оформить пояснительную записку и сборочный чертёж редуктора. Последовательность расчётов и названия формул приведены по алгоритмам «Методических материалов для самостоятельной работы студентов» А.В. Костина [15]: перед каждой формулой указывается название определяемой величины, далее приводятся пояснения, числовая подстановка и результат («Найдено: ...»)."),

("h1", "1 ЭНЕРГО-КИНЕМАТИЧЕСКИЙ РАСЧЁТ"),
("h2", "1.1 Выбор двигателя"),
("p", "Исходные данные: окружное усилие на барабане *F* = 3 кН; окружная скорость *V* = 1,8 м/с; диаметр барабана *D* = 0,2 м; график нагрузки 1,5*T* (0,003*t*), *T* (0,6*t*), 0,3*T* (0,4*t*); срок службы *t* = 8 лет; *K*~год~ = 0,4; *K*~сут~ = 0,7."),
("step", "1", "Мощность рабочего органа, Вт",
 "P~ро~ = F · V",
 ["где *F* — окружное усилие на барабане, Н;",
  "*V* — окружная скорость барабана, м/с."],
 ["P~ро~ = 3000 · 1,8 = 5400 Вт = 5,4 кВт."]),
("step", "1", "Частота вращения рабочего органа (барабана), мин^{−1}",
 "n~ро~ = 60 · V / (π · D)",
 ["где *V* — окружная скорость барабана, м/с;",
  "*D* — диаметр барабана, м."],
 ["n~ро~ = 60 · 1,8 / (π · 0,2) = 108 / 0,6283 = 171,9 мин^{−1}."]),
("step", "1", "Угловая скорость рабочего органа, рад/с",
 "ω~ро~ = 2 · V / D",
 ["где *V* — окружная скорость барабана, м/с;",
  "*D* — диаметр барабана, м."],
 ["ω~ро~ = 2 · 1,8 / 0,2 = 18,0 рад/с."]),
("step", "1", "Наибольший длительно действующий момент рабочего органа, Н·м",
 "T~ро~ = P~ро~ / ω~ро~",
 ["где *P*~ро~ — мощность рабочего органа, Вт;",
  "*ω*~ро~ — угловая скорость рабочего органа, рад/с."],
 ["T~ро~ = 5400 / 18,0 = 300 Н·м."]),
("named", "Моменты и время их действия (отметить их на графике нагрузки — гистограмме)",
 ["Ступени графика нагрузки: 1,5*T* = 450 Н·м в течение 0,003*t*; *T* = 300 Н·м в течение 0,6*t*; 0,3*T* = 90 Н·м в течение 0,4*t*."]),
("fig", "fig1_1_gistogramma.png", "Рисунок 1.1 — Гистограмма нагрузки", 82),
("step", "1", "Эквивалентный момент рабочего органа, Н·м",
 "T~E~ = √( Σ T~i~^{2} · t~i~ / Σ t~i~ )",
 ["где *T*~i~ — момент *i*-й ступени графика нагрузки, Н·м;",
  "*t*~i~ — относительная доля времени работы *i*-й ступени;",
  "*Σ t*~i~ — сумма относительных долей времени (Σ *t*~i~ = 1,003)."],
 ["Σ T~i~^{2} · t~i~ = 450^{2} · 0,003 + 300^{2} · 0,6 + 90^{2} · 0,4 = 607,5 + 54 000 + 3240 = 57 847,5 Н·м;",
  "T~E~ = √(57 847,5 / 1,003) = √57 674 ≈ 240 Н·м."]),
("step", "1", "Коэффициент эквивалентности нагрузки по циклограмме",
 "K~э~ = T~E~ / T~ро~",
 ["где *T*~E~ — эквивалентный момент рабочего органа, Н·м;",
  "*T*~ро~ — наибольший длительно действующий момент рабочего органа, Н·м."],
 ["K~э~ = 240 / 300 = 0,80."]),
("step", "1", "Эквивалентная (по нагреву) мощность на барабане, кВт",
 "P~э~ = K~э~ · P~ро~",
 ["где *K*~э~ — коэффициент эквивалентности нагрузки;",
  "*P*~ро~ — мощность рабочего органа, кВт."],
 ["P~э~ = 0,80 · 5,4 = 4,32 кВт."]),
("step", "1", "Общий КПД привода, задавшись ориентировочно КПД каждого элемента привода",
 "η~общ~ = η~рем~ · η~зуб~ · η~цеп~ · η~подш~^{3}",
 ["где *η*~рем~ = 0,96 — КПД клиноременной передачи;",
  "*η*~зуб~ = 0,97 — КПД зубчатой передачи;",
  "*η*~цеп~ = 0,93 — КПД цепной передачи;",
  "*η*~подш~ = 0,99 — КПД одной пары подшипников."],
 ["η~общ~ = 0,96 · 0,97 · 0,93 · 0,99^{3} = 0,840."]),
("step", "1", "Мощность по эквивалентному моменту, Вт",
 "P~расч~ = T~E~ · ω~ро~ / η~общ~",
 ["где *T*~E~ = 240 Н·м — эквивалентный момент рабочего органа;",
  "*ω*~ро~ = 18,0 рад/с — угловая скорость рабочего органа;",
  "*η*~общ~ = 0,840 — общий КПД привода."],
 ["P~расч~ = 240 · 18,0 / 0,840 = 4320 / 0,840 = 5143 Вт = 5,14 кВт."]),
("p", "Подбираем двигатель (табл. 1.1 методических материалов [15]) и выписываем его техническую характеристику (мощность, частоту вращения вала, кратность максимального момента *λ*). Принимаем асинхронный электродвигатель серии АИР132S4 с номинальной мощностью *P*~ном~ = 5,5 кВт, частотой вращения *n*~дв~ = 1440 мин^{−1}, *λ*~max~ = *M*~max~/*M*~ном~ = 2,2; *cos φ* = 0,85; КПД двигателя 87,5 %."),
("step", "1", "Угловая скорость вала двигателя, рад/с",
 "ω~дв~ = π · n~дв~ / 30",
 ["где *n*~дв~ = 1440 мин^{−1} — частота вращения вала двигателя."],
 ["ω~дв~ = π · 1440 / 30 = 150,8 рад/с."]),
("step", "1", "Минимально необходимая мощность двигателя, учитывающая возможную его перегрузку (максимальный момент по графику нагрузки), Вт",
 "P~min~ = T~max~ · ω~ро~ / (0,81 · λ · η~общ~)",
 ["где *T*~max~ = 1,5*T* = 450 Н·м — максимальный момент графика нагрузки;",
  "*λ* = 2,2 — кратность максимального момента двигателя;",
  "0,81 — коэффициент, учитывающий возможное падение напряжения в сети;",
  "*η*~общ~ = 0,840 — общий КПД привода."],
 ["P~min~ = 450 · 18,0 / (0,81 · 2,2 · 0,840) = 8100 / 1,4969 = 5411 Вт = 5,41 кВт."]),
("named", "Окончательно выбор двигателя проверяем по условиям *P*~дв~ ≥ *P*~расч~ и *P*~дв~ ≥ *P*~min~",
 ["*P*~ном~ = 5,5 кВт ≥ *P*~расч~ = 5,14 кВт и *P*~ном~ = 5,5 кВт ≥ *P*~min~ = 5,41 кВт — условия выполняются. Принимаем электродвигатель АИР132S4."]),
("found", "*P*~ро~ = 5,4 кВт; *n*~ро~ = 171,9 мин^{−1}; *ω*~ро~ = 18,0 рад/с; *T*~ро~ = 300 Н·м; *T*~E~ = 240 Н·м; *K*~э~ = 0,80; *η*~общ~ = 0,840; *P*~расч~ = 5,14 кВт; *P*~min~ = 5,41 кВт; двигатель АИР132S4 (*P*~ном~ = 5,5 кВт, *n*~дв~ = 1440 мин^{−1}, *λ* = 2,2, *ω*~дв~ = 150,8 рад/с)."),

("h2", "1.2 Определение исходных данных для расчёта передач привода"),
("p", "Исходные данные: *ω*~дв~ = 150,8 рад/с — угловая скорость вала двигателя; *ω*~ро~ = 18,0 рад/с — угловая скорость рабочего органа; *T*~ро~ = 300 Н·м — наибольший длительно действующий момент рабочего органа; гистограмма нагрузки (рисунок 1.1)."),
("fig", "fig1_2_gabaritnaya.png", "Рисунок 1.2 — Габаритная схема привода", 150),
("step", "1", "Общее передаточное отношение привода",
 "u~общ~ = ω~дв~ / ω~ро~",
 ["где *ω*~дв~ — угловая скорость вала двигателя, рад/с;",
  "*ω*~ро~ — угловая скорость рабочего органа, рад/с."],
 ["u~общ~ = 1440 / 171,9 = 8,377."]),
("named", "Начертить кинематическую схему привода и обозначить валы последовательно, начиная с двигателя (0 — двигатель; 1 — быстроходный вал редуктора; 2 — тихоходный вал редуктора; 3 — вал барабана)",
 ["Кинематическая схема привода приведена на рисунке 1.3."]),
("step", "1", "Разбивка общего передаточного отношения по ступеням привода",
 "u~общ~ = u~1~ · u~2~ · u~3~",
 ["где *u*~1~ — передаточное отношение клиноременной передачи;",
  "*u*~2~ — передаточное отношение редуктора;",
  "*u*~3~ — передаточное отношение цепной передачи."],
 ["Принимаем *u*~1~ = 2,0 и *u*~3~ = 2,0 (чаще употребляемые значения по табл. 1.3 [15])."]),
("step", "1", "Передаточное отношение редуктора",
 "u~2~ = u~общ~ / (u~1~ · u~3~)",
 ["где *u*~общ~ = 8,377 — общее передаточное отношение привода;",
  "*u*~1~ = 2,0 — передаточное отношение ременной передачи;",
  "*u*~3~ = 2,0 — передаточное отношение цепной передачи."],
 ["u~2~ = 8,377 / (2,0 · 2,0) = 2,094.",
  "Такое передаточное отношение реализуется в одноступенчатом цилиндрическом редукторе при числе зубьев шестерни *z*~1~ = 32 и колеса *z*~2~ = 67: *u*~2~ = 67/32 = 2,094.",
  "Проверка произведения принятых передаточных отношений: *u*~1~ · *u*~2~ · *u*~3~ = 2,0 · 2,094 · 2,0 = 8,375."]),
("step", "1", "Частоты вращения валов привода через частоту вращения вала двигателя, мин^{−1}",
 "n~i~ = n~i−1~ / u~i−1~",
 ["где *n*~i−1~ — частота вращения предыдущего вала, мин^{−1};",
  "*u*~i−1~ — передаточное отношение последующей передачи."],
 ["вал 0 (двигатель): *n*~0~ = 1440 мин^{−1};",
  "вал 1 (быстроходный редуктора): *n*~1~ = *n*~0~ / *u*~1~ = 1440 / 2,0 = 720 мин^{−1};",
  "вал 2 (тихоходный редуктора): *n*~2~ = *n*~1~ / *u*~2~ = 720 / 2,094 = 343,9 мин^{−1};",
  "вал 3 (барабана): *n*~3~ = *n*~2~ / *u*~3~ = 343,9 / 2,0 = 171,9 мин^{−1}."]),
("step", "1", "Угловые скорости валов привода через угловую скорость вала двигателя, рад/с",
 "ω~i~ = ω~i−1~ / u~i−1~",
 ["где *ω*~i−1~ — угловая скорость предыдущего вала, рад/с;",
  "*u*~i−1~ — передаточное отношение последующей передачи."],
 ["*ω*~0~ = 150,8 рад/с;  *ω*~1~ = 150,8 / 2,0 = 75,4 рад/с;  *ω*~2~ = 75,4 / 2,094 = 36,0 рад/с;  *ω*~3~ = 36,0 / 2,0 = 18,0 рад/с."]),
("step", "1", "Мощность на валах привода, кВт",
 "P~i−1~ = P~i~ / (η~пер~ · η~подш~)",
 ["где *P*~i~ — мощность на последующем валу, кВт;",
  "*η*~пер~ — КПД последующей передачи;",
  "*η*~подш~ = 0,99 — КПД одной пары подшипников."],
 ["вал 3 (барабана): *P*~3~ = *P*~бар~ = 5,40 кВт;",
  "вал 2: *P*~2~ = *P*~3~ / (*η*~цеп~ · *η*~подш~) = 5,40 / (0,93 · 0,99) = 5,865 кВт;",
  "вал 1: *P*~1~ = *P*~2~ / (*η*~зуб~ · *η*~подш~) = 5,865 / (0,97 · 0,99 · 0,99) = 6,169 кВт;",
  "вал 0 (двигатель): *P*~0~ = *P*~1~ / *η*~рем~ = 6,169 / 0,96 = 6,426 кВт;",
  "Проверка: *P*~0~ · *η*~общ~ = 6,426 · 0,840 = 5,40 кВт = *P*~бар~ — верно."]),
("step", "1", "Крутящие моменты валов привода, Н·м",
 "T~i~ = 9550 · P~i~ / n~i~",
 ["где *P*~i~ — мощность на *i*-м валу, кВт;",
  "*n*~i~ — частота вращения *i*-го вала, мин^{−1}."],
 ["*T*~0~ = 9550 · 6,426 / 1440 = 42,6 Н·м;",
  "*T*~1~ = 9550 · 6,169 / 720 = 81,8 Н·м;",
  "*T*~2~ = 9550 · 5,865 / 343,9 = 162,9 Н·м;",
  "*T*~3~ = 9550 · 5,40 / 171,9 = 300,0 Н·м = *T*~бар~."]),
("named", "Эквивалентный момент на валу двигателя (для контроля по нагреву), Н·м",
 ["*T*~0.э~ = *K*~э~ · *T*~0~ = 0,80 · 42,6 = 34,1 Н·м, что соответствует *P*~0.э~ = 5,14 кВт ≤ *P*~ном~ = 5,5 кВт."]),
("shafts_table",),
("fig", "fig1_3_kinematicheskaya.png", "Рисунок 1.3 — Кинематическая схема привода", 150),
("named", "Построить циклограммы валов редуктора",
 ["Циклограмма нагружения в абсолютных значениях — 1,5*T* = 450 Н·м (0,003*t*), 1,0*T* = 300 Н·м (0,6*t*), 0,3*T* = 90 Н·м (0,4*t*). Циклограммы валов редуктора получены масштабированием моментов цикла по передаточным отношениям и КПД ступеней (таблица 1.1)."]),
("named", "Проверка двигателя АИР132S4",
 ["*P*~ном~ = 5,5 кВт ≥ *P*~дв.треб~ = 5,14 кВт; коэффициент перегрузки *k*~пер~ = 1,75 < *λ*~max~ = 2,2; *P*~0.э~ = 5,14 кВт ≤ *P*~ном~ = 5,5 кВт."]),
("found", "*u*~общ~ = 8,377 (*u*~1~ = 2,0; *u*~2~ = 2,094; *u*~3~ = 2,0); частоты вращения, угловые скорости, мощности и моменты валов — по таблице 1.1."),
("h1", "2 РЕМЕННАЯ ПЕРЕДАЧА"),
("h2", "2.1 Общие сведения"),
("p", "Исходные данные: мощность на валу двигателя *P*~0~ = 6,43 кВт; частота вращения *n*~дв~ = 1440 мин^{−1}; передаточное отношение *u*~1~ = 2,0; эквивалентная мощность на барабане *P*~э~ = 4,32 кВт."),
("p", "Применяем клиноременную передачу между двигателем и редуктором. Ремни принимаем клиновые нормального сечения по ГОСТ 1284.1-80 — ГОСТ 1284.3-80."),
("p", "Клиноременная передача состоит из двух шкивов и ремня, охватывающего шкивы. Крутящий момент передаётся силами трения между шкивами и ремнем, возникающими вследствие предварительного натяжения ремня. В отличие от плоскоременной и круглоременной передач, клиновой ремень имеет большую площадь контакта со шкивом и допускает меньшие диаметры шкивов при той же нагрузке."),
("p", "Преимущества ременной передачи: передача крутящего момента на значительном расстоянии между валами, плавность и бесшумность работы, высокая скорость движения ремня, предохранение механизмов от резких колебаний нагрузки за счёт упругости ремня и от перегрузок за счёт возможного проскальзывания. Недостатки: большие габариты по сравнению с зубчатой передачей, непостоянство передаточного отношения из-за проскальзывания и повышенная нагрузка на валы и их опоры от предварительного натяжения."),
("p", "Ременная передача поставлена на быстроходной, менее нагруженной ступени. Требования безопасности и эксплуатации: передача должна быть ограждена кожухом; необходимо регулярно осматривать ремни и шкивы, проверять натяжение ремней и своевременно заменять изношенные ремни; монтаж и демонтаж ремней производить без применения ударных инструментов и без ослабления ограждения."),

("h2", "2.2 Основные размеры клиноременной передачи"),
("p", "Исходные данные: *P* — мощность ведущего шкива, кВт (*P* = *P*~0~ = 6,43 кВт); *n*~1~ — частота вращения ведущего шкива, мин^{−1} (*n*~1~ = *n*~дв~ = 1440 мин^{−1}); *u* — передаточное отношение передачи (*u*~1~ = 2,0); режим работы — двухсменный; характер нагрузки — переменная."),
("named", "Записать тип ремня, пользуясь номограммой (рис. 2.1 [15])",
 ["По мощности *P* = 6,43 кВт при *n*~1~ = 1440 мин^{−1} по номограмме принимаем клиновой ремень нормального сечения Б: ширина нейтрального слоя *b*~p~ = 14 мм, ширина ремня *b*~0~ = 17 мм, высота сечения *h* = 10,5 мм (табл. 2.2 [15])."]),
("named", "Записать минимальный диаметр меньшего шкива *D*~min~, учитывая тип ремня (табл. 2.2 [15])",
 ["Для сечения Б *D*~min~ = 125 мм. При отсутствии ограничений по габаритам передачи диаметр меньшего шкива целесообразно принять больше: принимаем *D*~1~ = 140 мм (стандартный ряд диаметров шкивов ГОСТ 1284.3-80)."]),
("step", "2", "Вычислить диаметр большего шкива, учитывая упругое скольжение, округлить его до ближайшего стандартного (табл. 2.2 [15]), мм",
 "D~2~ = D~1~ · u~1~ · (1 − ξ)",
 ["где *ξ* = 0,01 — коэффициент упругого (относительного) скольжения ремня;",
  "*u*~1~ = 2,0 — передаточное отношение ременной передачи."],
 ["D~2~ = 140 · 2,0 · (1 − 0,01) = 277,2 мм.",
  "Округляем до стандартного значения *D*~2~ = 280 мм."]),
("step", "2", "Уточнить передаточное отношение",
 "u~1~ = D~2~ / (D~1~ · (1 − ξ))",
 ["где *D*~1~ — диаметр ведущего шкива, мм;", "*D*~2~ — диаметр ведомого шкива, мм;",
  "*ξ* = 0,01 — коэффициент упругого скольжения ремня."],
 ["u~1~ = 280 / (140 · (1 − 0,01)) = 280 / 138,6 = 2,02.",
  "В дальнейших кинематических расчётах (п. 1.2) принято *u*~1~ = 2,0; внесённая поправка (1 %) на принятые размеры передачи не влияет."]),
("step", "2", "Частота вращения ведомого шкива, мин^{−1}",
 "n~2~ = n~1~ / u~1~",
 ["где *n*~1~ = 1440 мин^{−1} — частота вращения ведущего шкива;",
  "*u*~1~ = 2,0 — принятое передаточное отношение ременной передачи."],
 ["n~2~ = 1440 / 2,0 = 720 мин^{−1}."]),
("step", "2", "Скорость ремня, м/с",
 "V = π · D~1~ · n~1~ / 60000",
 ["где *D*~1~ — диаметр ведущего шкива, мм;",
  "*n*~1~ — частота вращения ведущего шкива, мин^{−1}."],
 ["V = π · 140 · 1440 / 60000 = 10,56 м/с."]),
("named", "Ориентировочно принять межосевое расстояние",
 ["Принимаем предварительно *a* = 500 мм (не менее ориентировочного значения 1,2·*D*~2~ для *u* = 2 по алгоритму [15])."]),
("step", "2", "Минимальная длина ремня по допустимому числу пробегов в секунду, мм",
 "L~min~ = V / i",
 ["где *V* = 10 560 мм/с — скорость ремня;",
  "*i* = 25 с^{−1} — допускаемое число пробегов ремня в секунду (*i* = 20…30)."],
 ["L~min~ = 10 560 / 25 = 422 мм."]),
("step", "2", "Длина ремня по принятому межосевому расстоянию, мм",
 "L = 2 · a + Δ~1~ + Δ~2~ / a",
 ["где *Δ*~1~ = π·(*D*~1~ + *D*~2~)/2 — первая составляющая длины ремня, мм;",
  "*Δ*~2~ = (*D*~2~ − *D*~1~)^{2}/4 — вторая составляющая длины ремня, мм."],
 ["Δ~1~ = π · (140 + 280) / 2 = 659,7 мм;",
  "Δ~2~ = (280 − 140)^{2} / 4 = 4900 мм^{2};",
  "L = 2 · 500 + 659,7 + 4900 / 500 = 1000 + 659,7 + 9,8 = 1669,5 мм.",
  "Проверяем *L* ≥ *L*~min~: 1669,5 ≥ 422 — условие выполняется. Округляем длину до стандартного значения (табл. 2.2 [15]): принимаем *L* = 1700 мм."]),
("step", "2", "По стандартной длине ремня уточнить межосевое расстояние, мм",
 "a = 0,25 · [ L − Δ~1~ + √((L − Δ~1~)^{2} − 8 · Δ~2~) ]",
 ["где *L* = 1700 мм — принятая стандартная длина ремня;",
  "*Δ*~1~ = 659,7 мм — первая составляющая длины ремня;",
  "*Δ*~2~ = 4900 мм^{2} — вторая составляющая длины ремня."],
 ["a = 0,25 · [1700 − 659,7 + √((1700 − 659,7)^{2} − 8 · 4900)] = 515,4 мм.",
  "Принимаем *a* = 515 мм."]),
("step", "2", "Вычислить угол охвата ремнем меньшего (ведущего) шкива, град",
 "α~1~ = 180° − 57,3° · (D~2~ − D~1~) / a",
 ["где *D*~1~ — диаметр ведущего шкива, мм;",
  "*D*~2~ — диаметр ведомого шкива, мм;",
  "*a* — межосевое расстояние, мм."],
 ["α~1~ = 180° − 57,3° · (280 − 140) / 515 = 180° − 15,6° = 164,4°.",
  "Проверяем *α*~1~ ≥ 120°: 164,4° ≥ 120° — условие выполняется."]),
("found", "*D*~1~ = 140 мм; *D*~2~ = 280 мм; *u*~1~ = 2,02 (принято 2,0); *n*~2~ = 720 мин^{−1}; *V* = 10,56 м/с; *L* = 1700 мм; *a* = 515 мм; *α*~1~ = 164,4°; тип ремня — сечение Б."),

("h2", "2.3 Расчёт передачи по тяговой способности"),
("p", "Исходные данные для расчёта: *P* — мощность ведущего шкива, кВт (*P* = 6,43 кВт); *V* — скорость ремня, м/с (*V* = 10,56 м/с); *D*~1~ — диаметр ведущего шкива, мм (*D*~1~ = 140 мм); *u* — передаточное отношение передачи (*u*~1~ = 2,0); *L* — длина ремня по ГОСТ 1284.1-80 (табл. 2.2 [15]), м (*L* = 1,7 м); *α*~1~ — угол охвата ремнем ведущего шкива, град (*α*~1~ = 164,4°); *q*~m~ — масса одного метра длины ремня (табл. 2.7 [15]), кг/м (*q*~m~ ≈ 0,18 кг/м для сечения Б); тип ремня — клиновой нормального сечения Б; режим работы передачи — двухсменный, нагрузка переменная."),
("named", "Записать коэффициент, учитывающий угол охвата ремнем ведущего шкива *C*~α~ (табл. 2.3 [15])",
 ["При *α*~1~ = 164,4° принимаем *C*~α~ = 0,96."]),
("named", "По длине ремня установить коэффициент, учитывающий длину *C*~L~ (табл. 2.4 [15])",
 ["При *L* = 1700 мм для ремня сечения Б принимаем *C*~L~ = 0,90."]),
("named", "Записать коэффициент, учитывающий режим работы передачи и характер нагрузки *C*~p~ (табл. 2.5 [15])",
 ["Для ленточного конвейера (лёгкий режим), двухсменной работы принимаем *C*~p~ = 1,0."]),
("step", "2", "Рассчитать мощность передачи одним ремнём в условиях эксплуатации, найдя мощность *P*~0~ по графикам (рис. 2.4 [15] для сечения Б при длине *L*~0~ = 2240 мм), кВт",
 "P~p~ = P~0~ · C~α~ · C~L~ / C~p~",
 ["где *P*~0~ = 2,6 кВт — мощность, передаваемая одним ремнём при *D*~1~ = 140 мм и *V* = 10,56 м/с (по графику);",
  "*C*~α~ = 0,96 — коэффициент угла охвата;",
  "*C*~L~ = 0,90 — коэффициент длины ремня;",
  "*C*~p~ = 1,0 — коэффициент режима работы."],
 ["P~p~ = 2,6 · 0,96 · 0,90 / 1,0 = 2,246 кВт."]),
("step", "2", "Ориентировочно найти число ремней в передаче",
 "Z ≈ P / P~p~",
 ["где *P* = 6,43 кВт — мощность ведущего шкива;",
  "*P*~p~ = 2,246 кВт — мощность, передаваемая одним ремнём."],
 ["Z ≈ 6,43 / 2,246 = 2,86.",
  "Предварительно принимаем *Z* = 3 ремня и записываем коэффициент числа ремней *C*~Z~ = 0,95 (табл. 2.6 [15] для 2…3 ремней)."]),
("step", "2", "Уточнить число ремней",
 "Z = P / (P~p~ · C~Z~)",
 ["где *P* — мощность ведущего шкива, кВт;",
  "*P*~p~ — мощность одного ремня, кВт;",
  "*C*~Z~ = 0,95 — коэффициент числа ремней."],
 ["Z = 6,43 / (2,246 · 0,95) = 3,01.",
  "Принимаем *Z* = 3 ремня."]),
("step", "2", "Вычислить предварительное натяжение ветви одного ремня, Н",
 "F~0~ = 850 · P · C~p~ · C~L~ / (Z · V · C~α~) + q~m~ · V^{2}",
 ["где *P* = 6,43 кВт — мощность ведущего шкива;",
  "*C*~p~ = 1,0 — коэффициент режима работы;",
  "*C*~L~ = 0,90 — коэффициент длины ремня;",
  "*C*~α~ = 0,96 — коэффициент угла охвата;",
  "*Z* = 3 — число ремней;",
  "*V* = 10,56 м/с — скорость ремня;",
  "*q*~m~ ≈ 0,18 кг/м — масса 1 м ремня сечения Б."],
 ["F~0~ = 850 · 6,43 · 1,0 · 0,90 / (3 · 10,56 · 0,96) + 0,18 · 10,56^{2} = 161,8 + 20,1 = 181,9 Н ≈ 182 Н."]),
("step", "2", "Окружное усилие, передаваемое одним ремнём, Н",
 "F~t~ = 2 · T~0~ / (Z · D~1~)",
 ["где *T*~0~ = 42,6 Н·м — крутящий момент на валу двигателя;",
  "*D*~1~ = 0,140 м — диаметр ведущего шкива."],
 ["F~t~ = 2 · 42,6 / (3 · 0,140) = 203 Н."]),
("named", "Натяжение ветвей одного ремня, Н",
 ["Ведущая ветвь: *F*~1~ = *F*~0~ + *F*~t~/2 = 182 + 102 = 284 Н;",
  "Ведомая ветвь: *F*~2~ = *F*~0~ − *F*~t~/2 = 182 − 102 = 80 Н."]),
("step", "2", "Нагрузка на валы ременной передачи (сделать рисунок схемы сил), Н",
 "F~r~ = 2 · F~0~ · Z · sin(α~1~ / 2)",
 ["где *F*~0~ = 182 Н — предварительное натяжение одного ремня;",
  "*Z* = 3 — число ремней;",
  "*α*~1~ = 164,4° — угол охвата меньшего шкива."],
 ["F~r~ = 2 · 182 · 3 · sin(82,2°) = 1092 · 0,9907 = 1082 Н.",
  "Для расчёта валов принимаем *F*~в~ ≈ 1090 Н."]),
("found", "*Z* = 3; *F*~0~ = 182 Н; *F*~t~ = 203 Н; *F*~1~ = 284 Н; *F*~2~ = 80 Н; *F*~r~ ≈ 1082 Н (принято *F*~в~ = 1090 Н). Клиноременная передача: сечение Б по ГОСТ 1284.1-80 — ГОСТ 1284.3-80, *D*~1~ = 140 мм, *D*~2~ = 280 мм, *u*~1~ = 2,02, *V* = 10,56 м/с, *L* = 1700 мм, *a* = 515 мм, *α*~1~ = 164,4° ≥ 120°."),

("h1", "3 ЦЕПНАЯ ПЕРЕДАЧА"),
("h2", "3.1 Общие сведения"),
("p", "Исходные данные: момент на тихоходном валу редуктора *T*~2~ = 162,9 Н·м; частота вращения *n*~2~ = 343,9 мин^{−1}; передаточное отношение *u*~3~ = 2,0."),
("p", "Цепная передача передаёт вращение от тихоходного вала редуктора к валу барабана. Применяем приводную роликовую однорядную цепь по ГОСТ 13568-75."),
("p", "Цепная передача служит для передачи вращательного момента между валами, расположенными на значительном расстоянии, с точным сохранением передаточного числа. В простейшем случае она состоит из цепи и двух звёздочек — ведущей и ведомой; вращение ведомого вала осуществляется за счёт тянущего усилия цепи, создаваемого зубьями ведущей звёздочки."),
("p", "Однорядная цепь достаточна для передаваемого момента и обеспечивает компактность передачи. Межосевое расстояние (п. 3.2) принято *a* = 40*p*, что соответствует рекомендуемому диапазону 30…50*p*: угол обхвата звёздочки достаточен для нормального зацепления, а нагрузка распределяется равномерно. Положение ведомой звёздочки должно допускать регулировку для компенсации вытяжки цепи в процессе эксплуатации; предельное удлинение цепи не должно превышать 3 %."),
("p", "Недостатки цепной передачи: неизбежные динамические нагрузки в зацеплении, вибрации и шум, износ шарниров цепи и зубьев звёздочек, необходимость периодической смазки. Основные причины отказов — износ и разрушение шарниров, усталостное разрушение пластин и износ зубьев звёздочек."),
("p", "Передача должна быть ограждена защитным кожухом, предохраняющим от попадания пыли и грязи и обеспечивающим безопасность обслуживающего персонала."),

("h2", "3.2 Расчёт передачи роликовой цепью"),
("p", "Исходные данные для расчёта: *T*~1~ — момент ведущей звёздочки, Н·м (здесь *T*~2~ = 162,9 Н·м); *ω*~1~ — угловая скорость ведущей звёздочки, рад/с (*ω*~2~ = 36,0 рад/с); *u* — передаточное отношение передачи (*u*~3~ = 2,0); условия монтажа и эксплуатации передачи и коэффициенты, учитывающие их (табл. 3.1 [15]): *K*~д~ = 1,2 (переменная нагрузка)."),
("step", "3", "Число зубьев меньшей (ведущей) звёздочки *Z*~1~ (табл. 3.2 [15])",
 "z~3~ ≥ 29 − 2 · u~3~",
 ["где *u*~3~ = 2,0 — передаточное отношение цепной передачи;",
  "*z*~min~ = 19 — минимальное число зубьев малой звёздочки при скорости цепи до 3 м/с (по табл. 3.2 [15] для *u* = 2 рекомендуется *Z*~1~ = 25…27)."],
 ["z~3~ ≥ 29 − 2 · 2,0 = 25; принимаем *z*~3~ = 25.",
  "Проверка: *z*~3~ = 25 ≥ 29 − 2 · 2,0 = 25; *z*~3~ = 25 ≥ *z*~min~ = 19."]),
("step", "3", "Число зубьев большей (ведомой) звёздочки",
 "z~4~ = z~3~ · u~3~",
 ["где *z*~3~ = 25 — число зубьев ведущей звёздочки;",
  "*u*~3~ = 2,0 — передаточное отношение цепной передачи."],
 ["z~4~ = 25 · 2,0 = 50 ≤ [*z*~4~] = 120."]),
("step", "3", "Шаг цепи, мм",
 "p = 2,8 · ³√( T~2~ / (z~3~ · [p~0~] · m) )",
 ["где *T*~2~ = 162 870 Н·мм — вращающий момент на ведущей звёздочке;",
  "[*p*~0~] ≈ 20 МПа — допускаемое давление в шарнирах;",
  "*m* = 1 — число рядов цепи."],
 ["p = 2,8 · ³√(162 870 / (25 · 20 · 1)) = 2,8 · ³√325,7 = 2,8 · 6,88 = 19,3 мм.",
  "Принимаем стандартную цепь с шагом 19,05 мм. Записываем обозначение цепи: цепь ПР-19,05-3180 по ГОСТ 13568-75 (разрушающая нагрузка *Q* = 31,8 кН; диаметр оси шарнира *d* = 5,96 мм; длина втулки шарнира *b* = 17,75 мм; площадь проекции шарнира *A* = *d*·*b* = 105,8 мм^{2}; масса 1 м цепи *q* = 1,9 кг/м)."]),
("step", "3", "Диаметры делительных окружностей звёздочек *D*~1~ и *D*~2~, мм",
 "d~д~ = p / sin(180° / z)",
 ["где *p* = 19,05 мм — шаг цепи;",
  "*z* — число зубьев звёздочки."],
 ["Ведущая звёздочка: *d*~д3~ = 19,05 / sin(180° / 25) = 19,05 / sin(7,2°) = 19,05 / 0,1253 = 152,0 мм;",
  "Ведомая звёздочка: *d*~д4~ = 19,05 / sin(180° / 50) = 19,05 / sin(3,6°) = 19,05 / 0,06279 = 303,4 мм."]),
("step", "3", "Скорость цепи, м/с",
 "v = z~3~ · p · n~2~ / 60000",
 ["где *z*~3~ = 25 — число зубьев ведущей звёздочки;",
  "*p* = 19,05 мм — шаг цепи;",
  "*n*~2~ = 343,9 мин^{−1} — частота вращения ведущей звёздочки."],
 ["v = 25 · 19,05 · 343,9 / 60000 = 2,73 м/с."]),
("step", "3", "Сила тяги, Н",
 "F~t~ = 2 · T~2~ / d~д3~",
 ["где *T*~2~ = 162 870 Н·мм — момент ведущей звёздочки;",
  "*d*~д3~ = 152,0 мм — диаметр делительной окружности ведущей звёздочки."],
 ["F~t~ = 2 · 162 870 / 152,0 = 2143 Н."]),
("step", "3", "Давление в шарнире цепи, МПа",
 "p~ц~ = F~t~ · K~д~ / A",
 ["где *F*~t~ = 2143 Н — сила тяги;",
  "*K*~д~ = 1,2 — коэффициент динамичности нагрузки;",
  "*A* = 105,8 мм^{2} — площадь проекции шарнира."],
 ["p~ц~ = 2143 · 1,2 / 105,8 = 24,3 МПа.",
  "Записываем допускаемое давление [*p*~ц~] = 25 МПа (табл. 3.3 [15] при частоте вращения звёздочки до 350 мин^{−1}) и проверяем условие ограничения быстроты износа шарниров цепи: *p*~ц~ = 24,3 МПа ≤ [*p*~ц~] = 25 МПа — условие выполняется."]),
("step", "3", "Предварительное межосевое расстояние, мм",
 "a = (30 … 50) · p",
 ["где *p* = 19,05 мм — шаг цепи."],
 ["Принимаем *a* = 40*p* = 40 · 19,05 = 762 мм."]),
("step", "3", "Число звеньев цепи (округлить его до целого чётного числа)",
 "L~p~ = 2·a/p + (z~3~ + z~4~)/2 + [(z~4~ − z~3~)/(2·π)]^{2} · p/a",
 ["где *a* — межосевое расстояние, мм;",
  "*z*~3~ — число зубьев ведущей звёздочки;", "*z*~4~ — число зубьев ведомой звёздочки."],
 ["L~p~ = 2 · 762/19,05 + (25 + 50)/2 + [25/6,283]^{2} · 19,05/762 = 80 + 37,5 + 0,4 = 117,9.",
  "Округляем до чётного числа звеньев: *L*~p~ = 118."]),
("step", "3", "Уточнить межосевое расстояние, мм",
 "a = 0,25·p·[ L~p~ − (z~3~+z~4~)/2 + √((L~p~ − (z~3~+z~4~)/2)^{2} − 8·((z~4~−z~3~)/(2·π))^{2}) ]",
 ["где *L*~p~ = 118 — принятое число звеньев цепи;",
  "*z*~3~ = 25 — число зубьев ведущей звёздочки;",
  "*z*~4~ = 50 — число зубьев ведомой звёздочки;",
  "*p* = 19,05 мм — шаг цепи."],
 ["a = 0,25 · 19,05 · [118 − 37,5 + √(80,5^{2} − 8 · 15,83)] = 763 мм."]),
("step", "3", "Длина цепи, мм",
 "L = L~p~ · p",
 ["где *L*~p~ = 118 — число звеньев цепи;",
  "*p* = 19,05 мм — шаг цепи."],
 ["L = 118 · 19,05 = 2248 мм."]),
("step", "3", "Натяжение цепи от собственного веса, Н",
 "F~f~ = 9,81 · K~f~ · q · a",
 ["где *K*~f~ = 6 — коэффициент угла наклона передачи к горизонту (*α* ≈ 0°);",
  "*q* = 1,9 кг/м — масса 1 м цепи;",
  "*a* = 0,763 м — межосевое расстояние."],
 ["F~f~ = 9,81 · 6 · 1,9 · 0,763 = 85,3 Н."]),
("step", "3", "Натяжение цепи от центробежной силы, Н",
 "F~v~ = q · v^{2}",
 ["где *q* = 1,9 кг/м — масса 1 м цепи;",
  "*v* = 2,73 м/с — скорость цепи."],
 ["F~v~ = 1,9 · 2,73^{2} = 14,2 Н."]),
("step", "3", "Проверка запаса прочности цепи",
 "n = Q / (F~t~ · K~д~ + F~f~ + F~v~) ≥ [n]",
 ["где *Q* = 31 800 Н — разрушающая нагрузка цепи;",
  "*F*~t~ — сила тяги;",
  "*K*~д~ = 1,2 — коэффициент динамичности;",
  "*F*~f~ — натяжение от собственного веса цепи, Н;", "*F*~v~ — натяжение от центробежной силы, Н;",
  "[*n*] = 8 — минимально необходимый коэффициент запаса прочности (табл. 3.4 [15])."],
 ["n = 31 800 / (1,2 · 2143 + 85,3 + 14,2) = 31 800 / 2671 = 11,9 ≥ [*n*] = 8.",
  "Коэффициент запаса достаточен."]),
("step", "3", "Нагрузка на валы цепной передачи, Н",
 "F~r~ = 1,15 · F~t~",
 ["где *F*~t~ = 2143 Н — сила тяги;",
  "1,15 — верхний предел диапазона (1,05…1,15), учитывающего дополнительные нагрузки на валы от натяжения цепи."],
 ["F~r~ = 1,15 · 2143 = 2464 Н ≈ 2470 Н.",
  "Для расчёта тихоходного вала принимаем *F*~ц~ = *F*~r~ ≈ 2470 Н."]),
("step", "3", "Уточнить передаточное отношение цепной передачи по числу зубьев",
 "u~3~ = z~4~ / z~3~",
 ["где *z*~4~ = 50 — число зубьев ведомой звёздочки;",
  "*z*~3~ = 25 — число зубьев ведущей звёздочки."],
 ["u~3~ = 50 / 25 = 2,0.",
  "Отклонение *Δu* = (2,0 − 2,0)/2,0 · 100 % = 0 % < 4 % — поправки в передаточные отношения других передач не требуются."]),
("found", "Цепь ПР-19,05-3180 ГОСТ 13568-75; *z*~3~ = 25; *z*~4~ = 50; *d*~д3~ = 152,0 мм; *d*~д4~ = 303,4 мм; *v* = 2,73 м/с; *a* = 763 мм; *L*~p~ = 118; *L* = 2248 мм; *F*~t~ = 2143 Н; *p*~ц~ = 24,3 МПа ≤ 25 МПа; *F*~f~ = 85,3 Н; *F*~v~ = 14,2 Н; *n* = 11,9 ≥ 8; *F*~r~ ≈ 2470 Н; *u*~3~ = 2,0."),
("h1", "4 РЕДУКТОР"),
("h2", "4.1 Общие сведения"),
("p", "Исходные данные: *T*~1~ = 81,8 Н·м; *n*~1~ = 720 мин^{−1}; *T*~2~ = 162,9 Н·м; *n*~2~ = 343,9 мин^{−1}; *u*~2~ = 2,094; ресурс работы привода 19 622 ч."),
("p", "Принят одноступенчатый цилиндрический редуктор с прямозубой передачей. Корпус литой, разъёмный по плоскости через оси валов. Быстроходный вал выполнен заодно с шестернёй, тихоходный — со съёмным колесом."),
("p", "Редуктор — это механизм, предназначенный для понижения угловой скорости и одновременного повышения крутящего момента между двигателем и рабочей машиной. Основные элементы редуктора: корпус и крышка — силовой каркас, обеспечивающий точное взаимное расположение осей валов и защиту механизмов от внешней среды; зубчатые колёса — шестерня и колесо из стали 40ХН, улучшение, НВ 280 и НВ 250; валы из стали 45, улучшение; подшипники качения — опоры валов, воспринимающие радиальные нагрузки; уплотнения выходов валов — резиновые армированные манжеты по ГОСТ 8752-79; шпонки — соединения, передающие крутящий момент от вала к шкиву, колесу и звёздочке."),
("p", "Корпус изготавливают литьём, затем подвергают механической обработке привалочных плоскостей, посадочных мест под подшипники и выходов валов. Сборку редуктора выполняют в сборе с подшипниками и уплотнениями, после чего заливают масло и проверяют уровень по маслоуказателю."),

("h2", "4.2 Основные размеры, проверка на прочность и силы в зацеплении"),
("p", "Исходные данные: циклограмма нагружения (п. 1.2), передаточное отношение *u*~2~ = 2,094, угловые скорости валов *ω*~1~ = 75,4 рад/с и *ω*~2~ = 36,0 рад/с, момент вала шестерни *T*~1~ = 81,83 Н·м, материал шестерни и колеса — сталь 40ХН, улучшение; твёрдость рабочих поверхностей зубьев: шестерни *HB*~1~ = 280, колеса *HB*~2~ = 250; передача прямозубая (*β* = 0). Расчётный срок службы привода *L*~h~ = 19 622 ч (п. 4.8)."),
("step", "4", "Предел выносливости по контактным напряжениям *σ*~Hlimb~ и коэффициент запаса прочности [*S*~H~] (прил. 4.1 [15]), МПа",
 "σ~H lim~ = 2 · HB + 70",
 ["где *HB*~1~ = 280 — твёрдость шестерни по Бринеллю;",
  "*HB*~2~ = 250 — твёрдость колеса по Бринеллю;",
  "[*S*~H~] = 1,1 — коэффициент запаса прочности."],
 ["σ~H lim1~ = 2 · 280 + 70 = 630 МПа;",
  "σ~H lim2~ = 2 · 250 + 70 = 570 МПа."]),
("step", "4", "Эквивалентное число циклов перемен напряжений зубьев в зоне контакта для шестерни *N*~HE1~",
 "N~HE~ = 60 · n~1~ · L~h~ · Σ (T~i~/T)^{3} · (t~i~/t)",
 ["где *n*~1~ = 720 мин^{−1} — частота вращения шестерни;",
  "*L*~h~ = 19 622 ч — расчётный срок службы привода (п. 4.8);",
  "*T*~i~/*T* — отношение момента *i*-й ступени циклограммы к наибольшему длительно действующему моменту;",
  "*t*~i~/*t* — относительная продолжительность *i*-й ступени."],
 ["60 · n~1~ · L~h~ = 60 · 720 · 19 622 = 847 670 400;",
  "Σ (T~i~/T)^{3} · (t~i~/t) = 1,5^{3} · 0,003 + 1,0^{3} · 0,6 + 0,3^{3} · 0,4 = 0,00405 + 0,6 + 0,0108 = 0,6209;",
  "N~HE1~ = 847 670 400 · 0,6209 = 5,26 · 10^{8}."]),
("step", "4", "Эквивалентное число циклов перемен напряжений зубьев в зоне контакта для колеса *N*~HE2~",
 "N~HE2~ = N~HE1~ / u~2~",
 ["где *N*~HE1~ — эквивалентное число циклов для шестерни;",
  "*u*~2~ = 2,094 — передаточное отношение редуктора."],
 ["N~HE2~ = 5,26 · 10^{8} / 2,094 = 2,51 · 10^{8}."]),
("step", "4", "Базовое число циклов перемен напряжений зубьев в зоне контакта *N*~HOj~ при *H*~j~ ≤ 56 *HRC*",
 "N~H0~ = 30 · HB^{2,4}",
 ["где *HB*~j~ — твёрдость зубьев шестерни (*j* = 1) и колеса (*j* = 2) по Бринеллю."],
 ["N~H01~ = 30 · 280^{2,4} = 2,24 · 10^{7};   N~H02~ = 30 · 250^{2,4} = 1,71 · 10^{7}."]),
("step", "4", "Коэффициент долговечности по контактным напряжениям *K*~HLj~",
 "K~HLj~ = ⁶√(N~H0j~ / N~HEj~) ≤ [K~HLj~]",
 ["где *N*~H0j~ — базовое число циклов при контакте;", "*N*~HEj~ — эквивалентное число циклов при контакте;",
  "[*K*~HLj~] = 1,8 — предельное значение коэффициента долговечности."],
 ["Так как *N*~HE1~ = 5,26 · 10^{8} > *N*~H01~ = 2,24 · 10^{7} и *N*~HE2~ = 2,51 · 10^{8} > *N*~H02~ = 1,71 · 10^{7}, принимаем *K*~HL1~ = *K*~HL2~ = 1,0."]),
("step", "4", "Допускаемые напряжения в зоне контакта для зубьев шестерни и колеса [*σ*~Hj~], МПа",
 "[σ~H~] = σ~H limb~ · K~HLj~ / [S~H~]",
 ["где *σ*~Hlimb~ — предел выносливости по контактным напряжениям, МПа;",
  "*K*~HLj~ = 1,0 — коэффициент долговечности;",
  "[*S*~H~] = 1,1 — коэффициент запаса прочности."],
 ["[σ~H~]~1~ = 630 / 1,1 = 573 МПа;   [σ~H~]~2~ = 570 / 1,1 = 518 МПа."]),
("named", "При *β* = 0 принимаем [*σ*~H~] равным наименьшему [*σ*~Hj~]",
 ["[*σ*~H~] = 518 МПа."]),
("named", "Коэффициент, учитывающий неравномерность распределения нагрузки по ширине зубчатого венца *K*~Hβ~ (прил. 4.2 [15])",
 ["При симметричном расположении колёс относительно опор и *HB* ≤ 350 принимаем *K*~Hβ~ = 1,05."]),
("named", "Максимальный коэффициент ширины шестерни *ψ*~bd max~ (прил. 4.3 [15]) и коэффициент ширины шестерни *ψ*~bd~",
 ["Принимаем *ψ*~bd max~ = 1,20; тогда *ψ*~bd~ = 0,90 · *ψ*~bd max~ = 0,90 · 1,20 = 1,08."]),
("named", "Степень точности изготовления передачи *n*~ст.т.~",
 ["Предварительно принимаем *n*~ст.т.~ = 9 по ГОСТ 1643-81 (подтверждается после вычисления окружной скорости — см. ниже)."]),
("named", "Коэффициент, учитывающий динамическую нагрузку *K*~Hυ~ (прил. 4.4 [15])",
 ["При *n*~ст.т.~ = 9 принимаем *K*~Hυ~ = 1,05."]),
("named", "Коэффициент, учитывающий неравномерность распределения нагрузки между зубьями *K*~Hα~ (прил. 4.4 [15])",
 ["Для прямозубой передачи принимаем *K*~Hα~ = 1,0."]),
("step", "4", "Диаметр делительной окружности шестерни, мм (передачу выполняем не корригированной, *β* = 0)",
 "d~1~′ = 716 · ³√( T~1~ · K~Hβ~ · K~Hυ~ / (ψ~bd~ · [σ~H~]^{2}) · (u~2~ + 1) / u~2~ )",
 ["где *T*~1~ = 81,83 Н·м — момент вала шестерни;",
  "*K*~Hβ~ = 1,05 — коэффициент неравномерности распределения нагрузки по ширине венца;",
  "*K*~Hυ~ = 1,05 — динамический коэффициент;",
  "*ψ*~bd~ = 1,08 — коэффициент ширины шестерни;",
  "[*σ*~H~] = 518 МПа — допускаемое контактное напряжение."],
 ["d~1~′ = 716 · ³√(81,83 · 1,05 · 1,05 / (1,08 · 518^{2}) · 3,094/2,094) = 716 · ³√(4,600 · 10^{−4}) = 716 · 0,0772 = 55,3 мм."]),
("named", "Число зубьев шестерни и модуль",
 ["Число зубьев шестерни можно принять *Z*~1~ = 20…30; шестерни с большим числом зубьев предпочтительнее по условиям плавности хода передачи. Принимаем *z*~1~ = 32. Модуль по стандартному ряду (прил. 4.5 [15]) принимаем *m* = 2 мм."]),
("step", "4", "Уточнить диаметр делительной окружности шестерни, мм",
 "d~1~ = m · z~1~ / cos β",
 ["где *m* = 2 мм — модуль передачи;",
  "*z*~1~ = 32 — число зубьев шестерни;",
  "*β* = 0 — угол наклона зубьев;", "*cos β* = 1 — при прямозубой передаче."],
 ["d~1~ = 2 · 32 / 1 = 64 мм ≥ *d*~1~′ = 55,3 мм."]),
("step", "4", "Число зубьев колеса",
 "z~2~ = z~1~ · u~2~",
 ["где *z*~1~ = 32 — число зубьев шестерни;",
  "*u*~2~ = 2,094 — передаточное отношение редуктора."],
 ["z~2~ = 32 · 2,094 = 67,0. Принимаем *z*~2~ = 67.",
  "Фактическое передаточное отношение: *u*~2~ = 67/32 = 2,094."]),
("step", "4", "Диаметр делительной окружности колеса, мм",
 "d~2~ = m · z~2~ / cos β",
 ["где *m* = 2 мм — модуль передачи;",
  "*z*~2~ = 67 — число зубьев колеса;",
  "*cos β* = 1 — при прямозубой передаче."],
 ["d~2~ = 2 · 67 / 1 = 134 мм."]),
("step", "4", "Межосевое расстояние, мм",
 "a~w~ = (d~1~ + d~2~) / 2",
 ["где *d*~1~ = 64 мм — делительный диаметр шестерни;",
  "*d*~2~ = 134 мм — делительный диаметр колеса."],
 ["a~w~ = (64 + 134) / 2 = 99 мм."]),
("step", "4", "Ширина зубчатого венца, мм",
 "b~2~ = ψ~bd~ · d~1~",
 ["где *ψ*~bd~ = 1,08 — коэффициент ширины шестерни;",
  "*d*~1~ = 64 мм — делительный диаметр шестерни."],
 ["b~2~ = 1,08 · 64 = 69,1 мм. Принимаем ширину колеса *b*~2~ = 70 мм; ширину шестерни *b*~1~ = *b*~2~ + 5 = 75 мм."]),
("step", "4", "Диаметр окружности вершин зубьев шестерни и колеса через делительные окружности, мм",
 "d~aj~ = d~j~ + 2 · m",
 ["где *d*~j~ — делительный диаметр шестерни или колеса, мм;",
  "*m* = 2 мм — модуль передачи."],
 ["d~a1~ = 64 + 2 · 2 = 68 мм;",
  "d~a2~ = 134 + 2 · 2 = 138 мм."]),
("step", "4", "Диаметр окружности впадин, мм",
 "d~fj~ = d~j~ − 2,5 · m",
 ["где *d*~j~ — делительный диаметр шестерни или колеса, мм;",
  "*m* = 2 мм — модуль передачи."],
 ["d~f1~ = 64 − 2,5 · 2 = 59 мм;",
  "d~f2~ = 134 − 2,5 · 2 = 129 мм."]),
("step", "4", "Окружная скорость, м/с",
 "V = d~1~ · ω~1~ / (2 · 10^{3})",
 ["где *d*~1~ = 64 мм — делительный диаметр шестерни;",
  "*ω*~1~ = 75,4 рад/с — угловая скорость вала шестерни."],
 ["V = 64 · 75,4 / 2000 = 2,41 м/с.",
  "При *V* = 2,41 м/с выбор 9-й степени точности подтверждается."]),
("step", "4", "Базовое число циклов перемен напряжений зубьев на изгиб *N*~F0~",
 "N~F0~ = 4 · 10^{6}",
 [], []),
("step", "4", "Эквивалентное число циклов перемен напряжений зубьев на изгиб для шестерни *N*~FE1~",
 "N~FE~ = 60 · n~1~ · L~h~ · Σ (T~i~/T)^{m} · (t~i~/t)",
 ["где *m* = 6 при *H* ≤ 350 *HB*;",
  "остальные обозначения — как в формуле эквивалентного числа циклов в зоне контакта."],
 ["Σ (T~i~/T)^{6} · (t~i~/t) = 1,5^{6} · 0,003 + 1,0^{6} · 0,6 + 0,3^{6} · 0,4 = 0,0342 + 0,6 + 0,0003 = 0,6345;",
  "N~FE1~ = 847 670 400 · 0,6345 = 5,38 · 10^{8}."]),
("step", "4", "Эквивалентное число циклов перемен напряжений зубьев на изгиб для колеса *N*~FE2~",
 "N~FE2~ = N~FE1~ / u~2~",
 ["где *N*~FE1~ — эквивалентное число циклов на изгиб для шестерни;",
  "*u*~2~ = 2,094 — передаточное отношение редуктора."],
 ["N~FE2~ = 5,38 · 10^{8} / 2,094 = 2,57 · 10^{8}."]),
("step", "4", "Коэффициент долговечности при изгибе *K*~FLj~",
 "K~FLj~ = ᵐ√(N~F0~ / N~FEj~) ≤ [K~FLj~]",
 ["где *N*~F0~ = 4 · 10^{6} — базовое число циклов на изгиб;",
  "[*K*~FLj~] = 2 при *H* ≤ 350 *HB* — предельное значение."],
 ["Так как *N*~FE1~ и *N*~FE2~ больше *N*~F0~, принимаем *K*~FL1~ = *K*~FL2~ = 1,0."]),
("step", "4", "Допускаемые напряжения изгиба на переходной поверхности зуба [*σ*~Fj~], МПа",
 "[σ~F~] = σ~F limb~ · K~FLj~ / [S~F~]",
 ["где *σ*~Flimb~ = 1,8 · *HB* — предел выносливости зубьев при изгибе для улучшенной стали (прил. 4.6 [15]);",
  "*K*~FLj~ = 1,0 — коэффициент долговечности при изгибе;",
  "[*S*~F~] = 1,75 — коэффициент запаса прочности при изгибе."],
 ["[σ~F~]~1~ = 1,8 · 280 / 1,75 = 288 МПа;",
  "[σ~F~]~2~ = 1,8 · 250 / 1,75 = 257 МПа."]),
("named", "Коэффициент, учитывающий неравномерность распределения нагрузки между зубьями при изгибе *K*~Fα~",
 ["Для прямозубой передачи (*β* = 0) при *n*~ст.т.~ = 9 > 7 принимаем *K*~Fα~ = 1,0."]),
("named", "Коэффициент формы зуба *Y*~F~ по графику (прил. 4.8 [15])",
 ["При коэффициенте коррекции *x* = 0:", "для шестерни (*z*~1~ = 32) — *Y*~F1~ = 3,78;", "для колеса (*z*~2~ = 67) — *Y*~F2~ = 3,61."]),
("step", "4", "Коэффициент нагрузки при расчёте на контактную прочность",
 "K~H~ = K~Hα~ · K~Hβ~ · K~Hυ~",
 ["где *K*~Hα~ = 1,0 — коэффициент распределения нагрузки между зубьями;",
  "*K*~Hβ~ = 1,05 — коэффициент неравномерности по ширине венца;",
  "*K*~Hυ~ = 1,05 — динамический коэффициент."],
 ["K~H~ = 1,0 · 1,05 · 1,05 = 1,10."]),
("step", "4", "Проверка зубьев на выносливость по напряжениям в зоне контакта *σ*~H~, МПа",
 "σ~H~ = (Z~H~ · Z~M~ / d~1~) · √( 2 · T~1~ · K~H~ · (u~2~ + 1) / (b~2~ · u~2~) )",
 ["где *Z*~H~ = 1,76 — коэффициент формы сопряжённых поверхностей;",
  "*Z*~M~ = 275 МПа^{0,5} — коэффициент материала;",
  "*K*~H~ = 1,10 — коэффициент нагрузки;",
  "*T*~1~ = 81 830 Н·мм — момент на валу шестерни;",
  "*d*~1~ = 64 мм — делительный диаметр шестерни;",
  "*b*~2~ = 70 мм — ширина зубчатого венца колеса."],
 ["σ~H~ = (1,76 · 275 / 64) · √(2 · 81 830 · 1,10 · 3,094 / (70 · 2,094)) = 7,56 · √3800 = 7,56 · 61,64 = 466 МПа.",
  "σ~H~ = 466 МПа < [*σ*~H~] = 518 МПа — контактная выносливость обеспечена."]),
("step", "4", "Коэффициент нагрузки при расчёте на изгибную прочность",
 "K~F~ = K~Fα~ · K~Fβ~ · K~Fυ~",
 ["где *K*~Fα~ = 1,0 — коэффициент распределения нагрузки между зубьями при изгибе;",
  "*K*~Fβ~ = 1,05 — коэффициент неравномерности по ширине венца при изгибе;",
  "*K*~Fυ~ = 1,10 — динамический коэффициент при изгибе при *V* = 2,41 м/с и 9-й степени точности."],
 ["K~F~ = 1,0 · 1,05 · 1,10 = 1,15."]),
("step", "4", "Проверка зубьев на выносливость по напряжениям изгиба *σ*~F~, МПа",
 "σ~F~ = 2 · T~1~ · K~F~ · Y~F~ / (d~1~ · b~2~ · m)",
 ["где *K*~F~ = 1,15 — коэффициент нагрузки при изгибе;",
  "*Y*~F1~ = 3,78 — коэффициент формы зуба шестерни;", "*Y*~F2~ = 3,61 — коэффициент формы зуба колеса;",
  "*T*~1~ = 81 830 Н·мм — момент на валу шестерни;",
  "*d*~1~ = 64 мм — делительный диаметр шестерни;",
  "*b*~2~ = 70 мм — ширина зубчатого венца колеса;",
  "*m* = 2 мм — модуль передачи."],
 ["σ~F1~ = 2 · 81 830 · 1,15 · 3,78 / (64 · 70 · 2) = 79,4 МПа < [*σ*~F~]~1~ = 288 МПа;",
  "σ~F2~ = σ~F1~ · (*Y*~F2~/*Y*~F1~) = 79,4 · (3,61/3,78) = 75,8 МПа < [*σ*~F~]~2~ = 257 МПа.",
  "Изгибная выносливость зубьев обеспечена."]),
("step", "4", "Окружная сила в зацеплении, Н",
 "F~t~ = 2 · T~1~ / d~1~",
 ["где *T*~1~ = 81 830 Н·мм — момент на валу шестерни;",
  "*d*~1~ = 64 мм — делительный диаметр шестерни."],
 ["F~t~ = 2 · 81 830 / 64 = 2557 Н."]),
("step", "4", "Радиальная сила в зацеплении, Н",
 "F~r~ = F~t~ · tg α~tw~",
 ["где *α*~tw~ = 20° — угол зацепления прямозубой передачи."],
 ["F~r~ = 2557 · tg 20° = 2557 · 0,364 = 931 Н."]),
("named", "Осевая сила в зацеплении *F*~x~",
 ["Для прямозубой передачи (*β* = 0) осевая сила отсутствует: *F*~x~ = 0."]),
("step", "4", "Проверка зубьев при пиковой нагрузке (перегрузка 1,5*T*) по контактным напряжениям",
 "σ~H max~ = σ~H~ · √(T~пик~ / T) ≤ [σ~H~]~max~",
 ["где *T*~пик~/*T* = 1,5 — кратность пиковой нагрузки по циклограмме;",
  "[*σ*~H~]~max~ = 2,8 · *σ*~т~ = 2,8 · 785 = 2198 МПа — для улучшенной стали 40ХН (*σ*~т~ = 785 МПа)."],
 ["σ~H max~ = 466 · √1,5 = 466 · 1,225 = 571 МПа < 2198 МПа."]),
("step", "4", "Проверка зубьев при пиковой нагрузке (перегрузка 1,5*T*) по напряжениям изгиба",
 "σ~F max~ = σ~F1~ · (T~пик~ / T) ≤ [σ~F~]~max~",
 ["где [*σ*~F~]~max~ = 2,74 · *HB*~2~ = 2,74 · 250 = 685 МПа."],
 ["σ~F max~ = 79,4 · 1,5 = 119,1 МПа < 685 МПа.",
  "Статическая прочность зубьев при перегрузке обеспечена."]),
("found", "*m* = 2 мм; *z*~1~ = 32; *z*~2~ = 67; *u*~2~ = 2,094; *d*~1~ = 64 мм; *d*~2~ = 134 мм; *a*~w~ = 99 мм; *b*~2~ = 70 мм; *b*~1~ = 75 мм; *d*~a1~ = 68 мм; *d*~a2~ = 138 мм; *d*~f1~ = 59 мм; *d*~f2~ = 129 мм; *V* = 2,41 м/с; *σ*~H~ = 466 МПа ≤ 518 МПа; *σ*~F1~ = 79,4 МПа ≤ 288 МПа; *σ*~F2~ = 75,8 МПа ≤ 257 МПа; *F*~t~ = 2557 Н; *F*~r~ = 931 Н; *F*~x~ = 0."),

("h2", "4.3 Графическая компоновка редуктора и конструктивное определение размеров валов"),
("p", "Исходные данные: *a*~w~ = 99 мм; *d*~1~ = 64 мм; *d*~2~ = 134 мм; *b*~1~ = 75 мм; подшипники 306 и 308."),
("step", "4", "Зазор между внутренней стенкой корпуса и деталями передачи *a*~0~, мм",
 "a~0~ = ³√L + 3",
 ["где *L* = *d*~1~ + *d*~2~ = 64 + 134 = 198 мм — габаритный размер шестерни с колесом."],
 ["a~0~ = ³√198 + 3 = 5,8 + 3 = 8,8 мм. Принимаем *a*~0~ = 9 мм."]),
("step", "4", "Зазор между дном корпуса и подвижной деталью передачи *b*~0~, мм",
 "b~0~ = 6 · m",
 ["где *m* = 2 мм — модуль передачи."],
 ["b~0~ = 6 · 2 = 12 мм."]),
("h3", "Быстроходный вал"),
("step", "4", "Диаметр консольного участка быстроходного вала из условия прочности на кручение, мм",
 "d~1~ = ³√( T~1~ · 10^{3} / (0,2 · [τ~кр~]) )",
 ["где *T*~1~ = 81,83 Н·м — крутящий момент на валу шестерни;",
  "[*τ*~кр~] = 30 МПа — допускаемое напряжение на кручение для стали 45."],
 ["d~1~ = ³√(81 830 / (0,2 · 30)) = ³√13 638 = 23,9 мм. Принимаем *d*~1~ = 25 мм."]),
("named", "Диаметры участков быстроходного вала под уплотнение, подшипник и упор подшипника, мм",
 ["Под уплотнение: *d*~2~ = 1,1 · *d*~1~ = 1,1 · 25 = 27,5 → 28 мм;",
  "Под подшипник: *d*~3~ = (1,1…1,25) · *d*~1~ = 27,5…31,3 → 30 мм (подшипник 306);",
  "Упор подшипника: *d*~4~ = (1,1…1,15) · *d*~3~ = 33…34,5 → 34 мм.",
  "Длины участков: консольный участок *l*~1~ = (1,5…2) · *d*~1~ = 37,5…50 → 45 мм; участок под уплотнение — 10 мм; шейка под подшипник — 19 мм (ширина подшипника 306); остальные размеры — по компоновке (рисунок 4.1)."]),
("h3", "Тихоходный вал"),
("step", "4", "Диаметр консольного участка тихоходного вала из условия прочности на кручение, мм",
 "d~1~ = ³√( T~2~ · 10^{3} / (0,2 · [τ~кр~]) )",
 ["где *T*~2~ = 162,87 Н·м — крутящий момент на валу колеса;",
  "[*τ*~кр~] = 25 МПа — допускаемое напряжение на кручение для стали 45."],
 ["d~1~ = ³√(162 870 / (0,2 · 25)) = ³√32 574 = 31,9 мм. Принимаем *d*~1~ = 32 мм."]),
("named", "Диаметры участков тихоходного вала под уплотнение, подшипник и колесо, мм",
 ["Под уплотнение: *d*~2~ = 1,1 · *d*~1~ = 1,1 · 32 = 35,2 → 36 мм;",
  "Под подшипник: *d*~3~ = (1,1…1,25) · *d*~1~ = 35,2…40 → 40 мм (подшипник 308);",
  "Под колесо (упор подшипника): *d*~4~ = (1,1…1,15) · *d*~3~ = 44…46 → 45 мм.",
  "Длины участков: консольный участок под звёздочку *l*~1~ = (1,5…2) · *d*~1~ = 48…64 → 50 мм; участок под уплотнение — 12 мм; шейка под подшипник — 23 мм (ширина подшипника 308); участок под колесо — 75 мм."]),
("p", "Подшипники установлены по схеме «враспор»; для компенсации теплового удлинения валов предусмотрен осевой зазор *a* = 0,2…0,5 мм. Графическая компоновка редуктора приведена на рисунке 4.1."),
("fig", "fig4_1_reduktor.png", "Рисунок 4.1 — Редуктор в разрезе", 122),
("found", "Зазоры: *a*~0~ = 9 мм; *b*~0~ = 12 мм. Быстроходный вал: *d*~1~ = 25 мм; *d*~2~ = 28 мм; *d*~3~ = 30 мм; *d*~4~ = 34 мм. Тихоходный вал: *d*~1~ = 32 мм; *d*~2~ = 36 мм; *d*~3~ = 40 мм; *d*~4~ = 45 мм."),

("h2", "4.4 Подбор подшипников и уплотнений"),
("p", "Исходные данные: диаметры шеек валов *d* = 30 мм (быстроходный вал) и *d* = 40 мм (тихоходный вал); передача прямозубая, осевые силы отсутствуют."),
("p", "Так как передача прямозубая, осевые силы отсутствуют, поэтому применяем шариковые радиальные однорядные подшипники по ГОСТ 8338-75. Для быстроходного вала при диаметре шеек *d* = 30 мм принимаем подшипник 306 (30 × 72 × 19; *C* = 28,1 кН). Для тихоходного вала при диаметре шеек *d* = 40 мм принимаем подшипник 308 (40 × 90 × 23; *C* = 41,0 кН)."),
("p", "Для герметизации выходов валов применяем резиновые армированные манжеты по ГОСТ 8752-79 на участках под уплотнение: 1-28 для быстроходного вала (*d*~2~ = 28 мм) и 1-36 для тихоходного (*d*~2~ = 36 мм). Крышки подшипников — закладные или фланцевые, с уплотнением манжетами по ГОСТ 8752-79."),
("found", "Быстроходный вал — подшипник 306; тихоходный вал — подшипник 308; манжеты 1-28 и 1-36 по ГОСТ 8752-79."),
("h2", "4.5 Расчёт быстроходного вала"),
("p", "Исходные данные: момент на валу шестерни *T*~1~ = 81 830 Н·мм; делительный диаметр шестерни *d*~1~ = 64 мм; сила от ремня *F*~в~ = 1090 Н на консоли *l*~к~ = 80 мм; расстояние между подшипниками *l* = 140 мм; допускаемое напряжение [*σ*] = 60 МПа."),
("p", "Быстроходный вал (вал-шестерня) несёт шестерню и ведомый шкив ременной передачи, то есть нагружен силами в зацеплении (*F*~t~ = 2557 Н; *F*~r~ = 931 Н по п. 4.2) и консольной силой от ремня. Материал вала — сталь 45, улучшение. Допускаемое напряжение для расчёта на совместное действие изгиба и кручения [*σ*] = 60 МПа. Расчётная схема вала — на рисунке 4.2."),
("fig", "fig4_4_shema_fast.png", "Рисунок 4.2 — Расчётная схема быстроходного вала", 155),
("named", "Реакции опор в вертикальной плоскости *X*0*Y* (*F*~r~ и *F*~в~), Н",
 ["Находим реакции из условий равновесия расчётной схемы (радиальная сила *F*~r~ направлена вверх — колесо расположено под шестернёй, сила от ремня *F*~в~ направлена вниз): *R*~Ay~ = 1247,4 Н; *R*~By~ = −1088,4 Н."]),
("named", "Реакции опор в горизонтальной плоскости *X*0*Z* (*F*~t~), Н",
 ["*R*~Az~ = *R*~Bz~ = 1278,5 Н."]),
("step", "4", "Суммарные реакции опор, Н",
 "R~A~ = √(R~Ay~^{2} + R~Az~^{2})",
 ["где *R*~Ay~ = 1247,4 Н — реакция опоры *A* в вертикальной плоскости *X*0*Y*;",
  "*R*~Az~ = 1278,5 Н — реакция опоры *A* в горизонтальной плоскости *X*0*Z*;",
  "*R*~By~ = −1088,4 Н — реакция опоры *B* в вертикальной плоскости *X*0*Y*;",
  "*R*~Bz~ = 1278,5 Н — реакция опоры *B* в горизонтальной плоскости *X*0*Z*."],
 ["R~A~ = √(1247,4^{2} + 1278,5^{2}) = 1786 Н;",
  "R~B~ = √(1088,4^{2} + 1278,5^{2}) = 1679 Н."]),
("fig", "fig4_2_epyura_fast_X0Y.png", "Рисунок 4.3 — Эпюра моментов быстроходного вала (X0Y)", 150),
("fig", "fig4_3_epyura_fast_X0Z.png", "Рисунок 4.4 — Эпюра моментов быстроходного вала (X0Z)", 150),
("step", "4", "Суммарный изгибающий момент в сечении под шестернёй, Н·мм",
 "M = √(M~X0Y~^{2} + M~X0Z~^{2})",
 ["где *M*~X0Y~ = 76 182 Н·мм — изгибающий момент в вертикальной плоскости *X*0*Y* в сечении под шестернёй;",
  "*M*~X0Z~ = 89 495 Н·мм — изгибающий момент в горизонтальной плоскости *X*0*Z* в сечении под шестернёй."],
 ["M = √(76 182^{2} + 89 495^{2}) = 117 528 Н·мм."]),
("named", "Изгибающий момент в сечении у опоры от консольной силы ремня, Н·мм",
 ["*M* = *F*~в~ · *l*~к~ = 1090 · 80 = 87 200 Н·мм."]),
("fig", "fig4_6_epyura_summ_fast.png", "Рисунок 4.5 — Суммарная эпюра быстроходного вала", 155),
("fig", "fig4_5_konstrukciya_fast.png", "Рисунок 4.6 — Конструкция быстроходного вала", 155),
("step", "4", "Эквивалентный момент в наиболее нагруженном сечении (третья теория прочности), Н·мм",
 "M~экв~ = √(M^{2} + T~1~^{2})",
 ["где *M* = 117 528 Н·мм — суммарный изгибающий момент в сечении под шестернёй;",
  "*T*~1~ = 81 830 Н·мм — крутящий момент на валу шестерни."],
 ["M~экв~ = √(117 528^{2} + 81 830^{2}) = 143 210 Н·мм."]),
("step", "4", "Минимальный диаметр вала, мм",
 "d = ³√( M~экв~ / (0,1 · [σ]) )",
 ["где *M*~экв~ — эквивалентный момент, Н·мм;",
  "[*σ*] = 60 МПа — допускаемое напряжение при совместном действии изгиба и кручения."],
 ["d = ³√(143 210 / (0,1 · 60)) = ³√23 868 = 28,8 мм.",
  "Принимаем (см. п. 4.3): посадочный диаметр под шкив *d*~1~ = 25 мм; под уплотнение *d*~2~ = 28 мм; шейки под подшипники *d*~3~ = 30 мм; упор подшипника *d*~4~ = 34 мм. Прочность вала обеспечена."]),
("h3", "Проверка быстроходного вала на статическую прочность"),
("p", "Расчёт на статическую прочность выполняем в целях предупреждения остаточных деформаций в период действия кратковременных перегрузок. Расчёт ведём по сечению шейки под подшипник (*d* = 30 мм), где действует момент от консольной силы (*M* = 87 200 Н·мм)."),
("named", "Коэффициент перегрузки *λ*",
 ["*λ* = *T*~пик~/*T*~1~ = 1,5 — по максимальной ступени циклограммы (п. 1.1)."]),
("step", "4", "Максимальные изгибающий и крутящий моменты в опасном сечении при перегрузке",
 "M~max~ = λ · M;   T~max~ = λ · T~1~",
 ["где *λ* = 1,5 — коэффициент перегрузки;",
  "*M* = 87 200 Н·мм — изгибающий момент в расчётном сечении;",
  "*T*~1~ = 81 830 Н·мм — номинальный крутящий момент."],
 ["M~max~ = 1,5 · 87 200 = 130 800 Н·мм;",
  "T~max~ = 1,5 · 81 830 = 122 745 Н·мм."]),
("step", "4", "Суммарные нормальные напряжения в опасном сечении вала, МПа",
 "σ = M~max~ / (0,1 · d^{3})",
 ["где *M*~max~ — максимальный изгибающий момент, Н·мм;",
  "*d* = 30 мм — диаметр вала в опасном сечении."],
 ["σ = 130 800 / (0,1 · 30^{3}) = 130 800 / 2700 = 48,4 МПа."]),
("step", "4", "Максимальные касательные напряжения в опасном сечении вала, МПа",
 "τ = T~max~ / (0,2 · d^{3})",
 ["где *T*~max~ — максимальный крутящий момент, Н·мм;",
  "*d* = 30 мм — диаметр вала в опасном сечении."],
 ["τ = 122 745 / (0,2 · 30^{3}) = 122 745 / 5400 = 22,7 МПа."]),
("named", "Предельное допускаемое напряжение [*σ*], МПа",
 ["[*σ*] = 0,8 · *σ*~т~ = 0,8 · 355 = 284 МПа — для стали 45 (*σ*~т~ = 355 МПа)."]),
("step", "4", "Проверка статической прочности для предупреждения пластических деформаций",
 "σ~э~ = √(σ^{2} + 4 · τ^{2}) ≤ [σ]",
 ["где *σ* — нормальные напряжения в опасном сечении, МПа;",
  "*τ* — касательные напряжения в опасном сечении, МПа;",
  "[*σ*] = 284 МПа — предельное допускаемое напряжение."],
 ["σ~э~ = √(48,4^{2} + 4 · 22,7^{2}) = √(2343 + 2061) = 66,4 МПа < 284 МПа.",
  "Статическая прочность быстроходного вала при перегрузке обеспечена."]),
("h3", "Уточнённый расчёт быстроходного вала на выносливость"),
("p", "Расчёт на выносливость выполняем по наибольшей длительно действующей нагрузке (алгоритм п. 5.4 [15]). Исходные данные: сталь 45, улучшение; пределы выносливости *σ*~−1~ ≈ 322 МПа, *τ*~−1~ ≈ 187 МПа; опасное сечение — шейка под подшипник *d* = 30 мм (*M* = 87 200 Н·мм; *T*~1~ = 81 830 Н·мм); допускаемый коэффициент запаса прочности [*n*] = 1,5."),
("step", "4", "Эквивалентное число циклов перемен напряжений быстроходного вала *N*~E1~",
 "N~E1~ = 60 · n~1~ · L~h~ · Σ (T~i~/T)^{m} · (t~i~/t)",
 ["где *m* = 6 при твёрдости *H* ≤ 350 *HB*;",
  "остальные обозначения — как в п. 4.2."],
 ["N~E1~ = 847 670 400 · 0,6345 = 5,38 · 10^{8} > *N*~0~ = 4 · 10^{6}."]),
("step", "4", "Коэффициент долговечности *K*~L~",
 "K~L~ = ᵐ√(N~0~ / N~E~) ≤ 1,7",
 ["где *N*~0~ = 4 · 10^{6} — базовое число циклов;",
  "*N*~E~ — эквивалентное число циклов."],
 ["При *N*~E1~ > *N*~0~ принимаем *K*~L~ = 1."]),
("step", "4", "Нормальные напряжения в опасном сечении (амплитуда цикла *σ*~a~), МПа",
 "σ~a~ = M / (0,1 · d^{3})",
 ["где *M* = 87 200 Н·мм — суммарный изгибающий момент в опасном сечении;",
  "*d* = 30 мм — диаметр вала в опасном сечении;",
  "*σ*~m~ = 0 — при отсутствии осевой силы нормальные напряжения изменяются по симметричному циклу."],
 ["σ~a~ = 87 200 / (0,1 · 30^{3}) = 87 200 / 2700 = 32,3 МПа."]),
("step", "4", "Касательные напряжения по отнулевому циклу (амплитуда *τ*~a~), МПа",
 "τ~a~ = τ~m~ = 0,5 · τ~кр~ = T~1~ / (0,4 · d^{3})",
 ["где *T*~1~ = 81 830 Н·мм — крутящий момент вала;",
  "*d* = 30 мм — диаметр вала в опасном сечении."],
 ["τ~a~ = 81 830 / (0,4 · 30^{3}) = 81 830 / 10 800 = 7,6 МПа."]),
("named", "Эффективные коэффициенты концентрации напряжений, масштабные коэффициенты и коэффициенты чувствительности материала к асимметрии цикла",
 ["Принимаем:", "*K*~σ~ = 2,2;", "*K*~τ~ = 1,8;", "*ε*~σ~ = 0,7;", "*ε*~τ~ = 0,7;", "*K*~у~ = 1 (без поверхностного упрочнения);", "*K*~пσ~ = 1;", "*K*~пτ~ = 1;", "для среднеуглеродистой стали (сталь 45):", "*ψ*~σ~ = 0,10;", "*ψ*~τ~ = 0,05."]),
("step", "4", "Коэффициент запаса прочности по нормальным напряжениям *n*~σ~",
 "n~σ~ = σ~−1~ · K~L~ / ( (K~σ~ / (ε~σ~ · K~у~ · K~пσ~)) · σ~a~ + ψ~σ~ · σ~m~ )",
 ["где *σ*~−1~ = 322 МПа — предел выносливости стали 45;",
  "*K*~L~ = 1 — коэффициент долговечности;",
  "*σ*~m~ = 0 — среднее нормальное напряжение."],
 ["n~σ~ = 322 · 1 / ((2,2 / 0,7) · 32,3 + 0,10 · 0) = 322 / 101,5 = 3,2."]),
("step", "4", "Коэффициент запаса прочности по касательным напряжениям *n*~τ~",
 "n~τ~ = τ~−1~ · K~L~ / ( (K~τ~ / (ε~τ~ · K~у~ · K~пτ~)) · τ~a~ + ψ~τ~ · τ~m~ )",
 ["где *τ*~−1~ = 187 МПа — предел выносливости на кручение;",
  "*τ*~m~ = 7,6 МПа — среднее касательное напряжение;", "*τ*~a~ = 7,6 МПа — амплитудное касательное напряжение;",
  "*ψ*~τ~ = 0,05 — коэффициент влияния асимметрии цикла."],
 ["n~τ~ = 187 · 1 / ((1,8 / 0,7) · 7,6 + 0,05 · 7,6) = 187 / 19,9 = 9,4."]),
("step", "4", "Коэффициент запаса выносливости на сопротивление усталости по совместному действию переменных нормальных и касательных напряжений *n*",
 "n = n~σ~ · n~τ~ / √(n~σ~^{2} + n~τ~^{2}) ≥ [n]",
 ["где *n*~σ~ = 3,2 — запас по нормальным напряжениям;",
  "*n*~τ~ = 9,4 — запас по касательным напряжениям;",
  "[*n*] = 1,5 — допускаемый коэффициент запаса прочности."],
 ["n = 3,2 · 9,4 / √(3,2^{2} + 9,4^{2}) = 30,1 / 9,9 = 3,0 > [*n*] = 1,5.",
  "Выносливость быстроходного вала обеспечена."]),
("found", "Быстроходный вал: *R*~A~ = 1786 Н; *R*~B~ = 1679 Н; *M*~экв~ = 143 210 Н·мм; *d*~min~ = 28,8 мм ≤ *d*~3~ = 30 мм; статическая прочность при перегрузке: *σ*~э~ = 66,4 МПа < 284 МПа; выносливость: *n*~σ~ = 3,2; *n*~τ~ = 9,4; *n* = 3,0 > 1,5."),

("h2", "4.6 Расчёт тихоходного вала"),
("p", "Исходные данные: момент на валу колеса *T*~2~ = 162 870 Н·мм; силы в зацеплении *F*~t~ = 2557 Н, *F*~r~ = 931 Н; сила от цепи *F*~ц~ = 2470 Н на консоли *l*~кс~ = 90 мм; расстояние между подшипниками *l* = 160 мм; [*σ*] = 60 МПа."),
("p", "Тихоходный вал несёт зубчатое колесо и ведущую звёздочку цепной передачи. Материал — сталь 45, улучшение, [*σ*] = 60 МПа. Расчётная схема вала — на рисунке 4.7."),
("fig", "fig4_9_shema_slow.png", "Рисунок 4.7 — Расчётная схема тихоходного вала", 155),
("named", "Реакции опор тихоходного вала, Н",
 ["Из условий равновесия расчётной схемы находим суммарные реакции опор: *R*~A~ = 1578 Н; *R*~B~ = 4510 Н. Наиболее нагруженная опора воспринимает реакцию 4510 Н."]),
("fig", "fig4_7_epyura_slow_X0Y.png", "Рисунок 4.8 — Эпюра моментов тихоходного вала (X0Y)", 150),
("fig", "fig4_8_epyura_slow_X0Z.png", "Рисунок 4.9 — Эпюра моментов тихоходного вала (X0Z)", 150),
("step", "4", "Суммарный изгибающий момент под колесом, Н·мм",
 "M = √(M~X0Y~^{2} + M~X0Z~^{2})",
 ["где *M*~X0Y~ = 73 912 Н·мм — изгибающий момент в вертикальной плоскости *X*0*Y* под колесом;",
  "*M*~X0Z~ = 102 280 Н·мм — изгибающий момент в горизонтальной плоскости *X*0*Z* под колесом."],
 ["M = √(73 912^{2} + 102 280^{2}) = 126 200 Н·мм."]),
("named", "Изгибающий момент в сечении у наиболее нагруженной опоры от консольной силы цепи, Н·мм",
 ["*M* = *F*~ц~ · *l*~кс~ = 2470 · 90 = 222 300 Н·мм."]),
("fig", "fig4_10_konstrukciya_slow.png", "Рисунок 4.10 — Конструкция тихоходного вала", 155),
("fig", "fig4_11_epyura_summ_slow.png", "Рисунок 4.11 — Суммарная эпюра тихоходного вала", 155),
("step", "4", "Эквивалентный момент в опасном сечении (у опоры), Н·мм",
 "M~экв~ = √(M^{2} + T~2~^{2})",
 ["где *M* = 222 300 Н·мм — изгибающий момент в наиболее нагруженном сечении вала;",
  "*T*~2~ = 162 870 Н·мм — крутящий момент на валу колеса."],
 ["M~экв~ = √(222 300^{2} + 162 870^{2}) = 275 570 Н·мм."]),
("step", "4", "Минимальный диаметр вала, мм",
 "d = ³√( M~экв~ / (0,1 · [σ]) )",
 ["где *M*~экв~ — эквивалентный момент, Н·мм;",
  "[*σ*] = 60 МПа — допускаемое напряжение при совместном действии изгиба и кручения."],
 ["d = ³√(275 570 / (0,1 · 60)) = ³√45 928 = 35,8 мм.",
  "Принимаем (см. п. 4.3): выходной конец под звёздочку *d*~1~ = 32 мм; под уплотнение *d*~2~ = 36 мм; шейки под подшипники *d*~3~ = 40 мм; посадочный диаметр под колесо *d*~4~ = 45 мм."]),
("h3", "Проверка тихоходного вала на статическую прочность"),
("named", "Коэффициент перегрузки *λ*",
 ["*λ* = *T*~пик~/*T*~2~ = 1,5 — по максимальной ступени циклограммы (п. 1.1). Расчёт ведём по сечению шейки под подшипник (*d* = 40 мм), где действует момент от консольной силы цепи."]),
("step", "4", "Максимальные изгибающий и крутящий моменты в опасном сечении при перегрузке",
 "M~max~ = λ · M;   T~max~ = λ · T~2~",
 ["где *λ* = 1,5 — коэффициент перегрузки;",
  "*M* = 222 300 Н·мм — изгибающий момент в расчётном сечении;",
  "*T*~2~ = 162 870 Н·мм — номинальный крутящий момент."],
 ["M~max~ = 1,5 · 222 300 = 333 450 Н·мм;",
  "T~max~ = 1,5 · 162 870 = 244 305 Н·мм."]),
("step", "4", "Суммарные нормальные напряжения в опасном сечении вала, МПа",
 "σ = M~max~ / (0,1 · d^{3})",
 ["где *M*~max~ — максимальный изгибающий момент, Н·мм;",
  "*d* = 40 мм — диаметр вала в опасном сечении."],
 ["σ = 333 450 / (0,1 · 40^{3}) = 333 450 / 6400 = 52,1 МПа."]),
("step", "4", "Максимальные касательные напряжения в опасном сечении вала, МПа",
 "τ = T~max~ / (0,2 · d^{3})",
 ["где *T*~max~ — максимальный крутящий момент, Н·мм;",
  "*d* = 40 мм — диаметр вала в опасном сечении."],
 ["τ = 244 305 / (0,2 · 40^{3}) = 244 305 / 12 800 = 19,1 МПа."]),
("named", "Предельное допускаемое напряжение [*σ*], МПа",
 ["[*σ*] = 0,8 · *σ*~т~ = 0,8 · 355 = 284 МПа — для стали 45 (*σ*~т~ = 355 МПа)."]),
("step", "4", "Проверка статической прочности для предупреждения пластических деформаций",
 "σ~э~ = √(σ^{2} + 4 · τ^{2}) ≤ [σ]",
 ["где *σ* — нормальные напряжения в опасном сечении, МПа;",
  "*τ* — касательные напряжения в опасном сечении, МПа;",
  "[*σ*] = 284 МПа — предельное допускаемое напряжение."],
 ["σ~э~ = √(52,1^{2} + 4 · 19,1^{2}) = √(2714 + 1459) = 64,6 МПа < 284 МПа.",
  "Статическая прочность тихоходного вала при перегрузке обеспечена."]),
("h3", "Уточнённый расчёт тихоходного вала на выносливость"),
("p", "Исходные данные: сталь 45, улучшение (*σ*~−1~ ≈ 322 МПа; *τ*~−1~ ≈ 187 МПа); опасное сечение — шейка под подшипник *d* = 40 мм (*M* = 222 300 Н·мм; *T*~2~ = 162 870 Н·мм); [*n*] = 1,5."),
("step", "4", "Эквивалентное число циклов перемен напряжений тихоходного вала *N*~E2~",
 "N~E2~ = N~E1~ / u~2~",
 ["где *N*~E1~ = 5,38 · 10^{8} — эквивалентное число циклов быстроходного вала (п. 4.5);",
  "*u*~2~ = 2,094 — передаточное отношение редуктора."],
 ["N~E2~ = 5,38 · 10^{8} / 2,094 = 2,57 · 10^{8} > *N*~0~ = 4 · 10^{6}; коэффициент долговечности *K*~L~ = 1."]),
("step", "4", "Нормальные напряжения в опасном сечении (амплитуда цикла *σ*~a~), МПа",
 "σ~a~ = M / (0,1 · d^{3})",
 ["где *M* = 222 300 Н·мм — суммарный изгибающий момент в опасном сечении;",
  "*d* = 40 мм — диаметр вала в опасном сечении;",
  "*σ*~m~ = 0 — при отсутствии осевой силы."],
 ["σ~a~ = 222 300 / (0,1 · 40^{3}) = 222 300 / 6400 = 34,7 МПа."]),
("step", "4", "Касательные напряжения по отнулевому циклу (амплитуда *τ*~a~), МПа",
 "τ~a~ = τ~m~ = 0,5 · τ~кр~ = T~2~ / (0,4 · d^{3})",
 ["где *T*~2~ = 162 870 Н·мм — крутящий момент вала;",
  "*d* = 40 мм — диаметр вала в опасном сечении."],
 ["τ~a~ = 162 870 / (0,4 · 40^{3}) = 162 870 / 25 600 = 6,4 МПа."]),
("named", "Эффективные коэффициенты концентрации напряжений и масштабные коэффициенты",
 ["Принимаем:", "*K*~σ~ = 2,2;", "*K*~τ~ = 1,8;", "*ε*~σ~ = 0,7;", "*ε*~τ~ = 0,7;", "*ψ*~τ~ = 0,05 (среднеуглеродистая сталь);", "*K*~у~ = 1;", "*K*~пσ~ = 1;", "*K*~пτ~ = 1."]),
("step", "4", "Коэффициент запаса прочности по нормальным напряжениям *n*~σ~",
 "n~σ~ = σ~−1~ · K~L~ / ( (K~σ~ / (ε~σ~ · K~у~ · K~пσ~)) · σ~a~ + ψ~σ~ · σ~m~ )",
 ["где *σ*~−1~ = 322 МПа — предел выносливости стали 45;",
  "*K*~L~ = 1 — коэффициент долговечности;",
  "*σ*~m~ = 0 — среднее нормальное напряжение."],
 ["n~σ~ = 322 · 1 / ((2,2 / 0,7) · 34,7 + 0,10 · 0) = 322 / 109,1 = 2,95."]),
("step", "4", "Коэффициент запаса прочности по касательным напряжениям *n*~τ~",
 "n~τ~ = τ~−1~ · K~L~ / ( (K~τ~ / (ε~τ~ · K~у~ · K~пτ~)) · τ~a~ + ψ~τ~ · τ~m~ )",
 ["где *τ*~−1~ = 187 МПа — предел выносливости на кручение;",
  "*τ*~m~ = 6,4 МПа — среднее касательное напряжение;", "*τ*~a~ = 6,4 МПа — амплитудное касательное напряжение;",
  "*ψ*~τ~ = 0,05 — коэффициент влияния асимметрии цикла."],
 ["n~τ~ = 187 · 1 / ((1,8 / 0,7) · 6,4 + 0,05 · 6,4) = 187 / 16,7 = 11,2."]),
("step", "4", "Коэффициент запаса выносливости на сопротивление усталости по совместному действию переменных нормальных и касательных напряжений *n*",
 "n = n~σ~ · n~τ~ / √(n~σ~^{2} + n~τ~^{2}) ≥ [n]",
 ["где *n*~σ~ = 2,95 — запас по нормальным напряжениям;",
  "*n*~τ~ = 11,2 — запас по касательным напряжениям;",
  "[*n*] = 1,5 — допускаемый коэффициент запаса прочности."],
 ["n = 2,95 · 11,2 / √(2,95^{2} + 11,2^{2}) = 33,0 / 11,6 = 2,9 > [*n*] = 1,5.",
  "Следовательно, выносливость тихоходного вала обеспечена."]),
("found", "Тихоходный вал: *R*~A~ = 1578 Н; *R*~B~ = 4510 Н; *M*~экв~ = 275 570 Н·мм; *d*~min~ = 35,8 мм ≤ *d*~3~ = 40 мм; статическая прочность при перегрузке: *σ*~э~ = 64,6 МПа < 284 МПа; выносливость: *n*~σ~ = 2,95; *n*~τ~ = 11,2; *n* = 2,9 > 1,5."),

("h2", "4.7 Подбор и расчёт шпонок"),
("p", "Исходные данные: моменты на валах *T*~0~ = 42,6 Н·м и *T*~2~ = 162,9 Н·м; диаметры валов 25, 32 и 45 мм; материал шпонок — сталь 45 (*σ*~т~ = 355 МПа); коэффициент запаса [*S*] = 2,5; допускаемое напряжение среза [*τ*] = 60 МПа."),
("p", "Шпоночные соединения служат для передачи вращающего момента со ступицы на вал. Применены призматические шпонки по ГОСТ 23360-78. Материал шпонки принят с пределом текучести ниже, чем у вала и ступицы, что обеспечивает защиту посадочных мест при перегрузках."),
("step", "4", "Допускаемые напряжения смятия [*σ*~см~], МПа",
 "[σ~см~] = σ~т~ / [S]",
 ["где *σ*~т~ = 355 МПа — предел текучести стали 45;",
  "[*S*] = 2,5 — коэффициент запаса прочности."],
 ["[σ~см~] = 355 / 2,5 = 142 МПа."]),
("named", "По диаметру вала подобрать шпонку (табл. 7.2 [15])",
 ["Сечения шпонок назначаем по диаметру вала (ГОСТ 23360-78): при *d* = 25 мм — 8 × 7, *t*~1~ = 4,0 мм; при *d* = 32 мм — 10 × 8, *t*~1~ = 5,0 мм; при *d* = 45 мм — 14 × 9, *t*~1~ = 5,5 мм."]),
("step", "4", "Длина шпонки из условия прочности на смятие, мм",
 "L ≥ 2 · T · 10^{3} / ( d · (h − t~1~) · [σ~см~] )",
 ["где *d* — диаметр вала, мм;",
  "*h* — высота шпонки, мм;",
  "*t*~1~ — глубина паза на валу, мм;",
  "*T* — момент вала, Н·м;",
  "[*σ*~см~] = 142 МПа — допускаемое напряжение смятия."],
 ["Полученную длину округляем до ближайшей стандартной длины и согласуем с длиной ступицы детали (см. ниже)."]),
("named", "Шкив на быстроходном валу (*d* = 25 мм, шпонка 8 × 7)",
 ["Требуемая длина: *L* ≥ 2 · 42,6 · 10^{3} / (25 · (7 − 4,0) · 142) = 85 200 / 10 650 = 8,0 мм.",
  "Принимаем по длине ступицы шкива *l* = 40 мм; рабочая длина *l*~p~ = *l* − *b* = 40 − 8 = 32 мм."]),
("named", "Колесо на тихоходном валу (*d* = 45 мм, шпонка 14 × 9)",
 ["Требуемая длина: *L* ≥ 2 · 162,9 · 10^{3} / (45 · (9 − 5,5) · 142) = 325 800 / 22 365 = 14,6 мм.",
  "Принимаем по длине ступицы колеса *l* = 50 мм; рабочая длина *l*~p~ = 50 − 14 = 36 мм."]),
("named", "Звёздочка на тихоходном валу (*d* = 32 мм, шпонка 10 × 8)",
 ["Требуемая длина: *L* ≥ 2 · 162,9 · 10^{3} / (32 · (8 − 5,0) · 142) = 325 800 / 13 632 = 23,9 мм.",
  "Принимаем *l* = 45 мм; рабочая длина *l*~p~ = 45 − 10 = 35 мм."]),
("step", "4", "Напряжение смятия в шпоночном соединении, МПа",
 "σ~см~ = 2 · T · 10^{3} / ( d · l~p~ · (h − t~1~) )",
 ["где *T* — момент вала, Н·м;",
  "*d* — диаметр вала, мм;",
  "*l*~p~ — рабочая длина шпонки, мм;",
  "*h* − *t*~1~ — высота выступающей части шпонки, мм."],
 ["Шкив: *σ*~см~ = 85 200 / (25 · 32 · 3,0) = 35,5 МПа ≤ 142 МПа;",
  "Колесо: *σ*~см~ = 325 800 / (45 · 36 · 3,5) = 57,5 МПа ≤ 142 МПа;",
  "Звёздочка: *σ*~см~ = 325 800 / (32 · 35 · 3,0) = 97,0 МПа ≤ 142 МПа."]),
("step", "4", "Напряжение среза в шпоночном соединении, МПа",
 "τ = 2 · T · 10^{3} / ( d · l~p~ · b )",
 ["где *b* — ширина шпонки, мм;",
  "остальные обозначения — как в формуле напряжения смятия."],
 ["Шкив: *τ* = 85 200 / (25 · 32 · 8) = 13,3 МПа ≤ [*τ*] = 60 МПа;",
  "Колесо: *τ* = 325 800 / (45 · 36 · 14) = 14,4 МПа ≤ 60 МПа;",
  "Звёздочка: *τ* = 325 800 / (32 · 35 · 10) = 29,1 МПа ≤ 60 МПа."]),
("found", "Приняты шпонки 8 × 7 × 40; 14 × 9 × 50; 10 × 8 × 45 по ГОСТ 23360-78. Все шпоночные соединения удовлетворяют условию прочности на смятие (*σ*~см~ = 35,5; 57,5; 97,0 МПа ≤ 142 МПа) и на срез (*τ* = 13,3; 14,4; 29,1 МПа ≤ 60 МПа)."),

("h2", "4.8 Срок службы подшипников"),
("p", "Исходные данные: срок службы привода *t* = 8 лет; *K*~год~ = 0,4; *K*~сут~ = 0,7; подшипник 306 (*C* = 28,1 кН, *C*~0~ = 14,6 кН, *n* = 720 мин^{−1}); подшипник 308 (*C* = 41,0 кН, *C*~0~ = 22,4 кН, *n* = 343,9 мин^{−1}); радиальные реакции наиболее нагруженных опор *R*~A~ = 1786 Н (быстроходный вал) и *R*~B~ = 4510 Н (тихоходный вал); осевые силы отсутствуют."),
("step", "4", "Расчётный срок службы машины (привода) *t*~m~ (*L*~h~), ч",
 "L~h~ = 365 · 24 · t · K~год~ · K~сут~",
 ["где *t* = 8 лет — срок службы привода;",
  "*K*~год~ = 0,4 — коэффициент использования машины в течение года;",
  "*K*~сут~ = 0,7 — коэффициент использования машины в течение суток."],
 ["L~h~ = 365 · 24 · 8 · 0,4 · 0,7 = 19 622 ч."]),
("named", "*V* — коэффициент, учитывающий, какое кольцо подшипника вращается относительно вектора радиальной нагрузки",
 ["Принимаем *V* = 1 (вращается внутреннее кольцо)."]),
("named", "*K*~б~ — коэффициент, учитывающий характер приложения нагрузки на подшипник (табл. 6.1 [15])",
 ["Принимаем *K*~б~ = 1,2 (лёгкие толчки, кратковременные перегрузки до 125 % основной нагрузки)."]),
("named", "*K*~t~ — коэффициент, учитывающий рабочую температуру подшипника",
 ["Принимаем *K*~t~ = 1,0 при *t*~0~ < 105 °C."]),
("named", "*X*, *Y* — значения коэффициентов радиальной (*F*~r~) и осевой (*F*~a~) нагрузок (табл. 6.2 [15])",
 ["При *F*~a~ = 0 принимаем *X* = 1; *Y* = 0."]),
("step", "4", "Расчётная нагрузка на подшипник *F*~расч~, Н",
 "F~расч~ = (X · V · F~r~ + Y · F~a~) · K~б~ · K~t~",
 ["где *X* = 1 — коэффициент радиальной нагрузки;",
  "*Y* = 0 — коэффициент осевой нагрузки;",
  "*V* = 1 — коэффициент вращения;",
  "*K*~б~ = 1,2 — коэффициент безопасности;",
  "*K*~t~ = 1,0 — температурный коэффициент;",
  "*F*~r~ — радиальная нагрузка на подшипник, Н."],
 ["Быстроходный вал (подшипник 306): *F*~расч1~ = 1 · 1 · 1786 · 1,2 = 2143 Н;",
  "Тихоходный вал (подшипник 308): *F*~расч2~ = 1 · 1 · 4510 · 1,2 = 5412 Н."]),
("step", "4", "Долговечность подшипника *L*, млн. об.",
 "L = (C / F~расч~)^{3}",
 ["где *C* — динамическая грузоподъёмность подшипника, Н;",
  "*F*~расч~ — расчётная нагрузка, Н;",
  "показатель степени *m* = 3 — для шарикоподшипников."],
 ["Быстроходный вал: *L* = (28 100 / 2143)^{3} = 13,11^{3} = 2254 млн об.;",
  "Тихоходный вал: *L* = (41 000 / 5412)^{3} = 7,58^{3} = 434,8 млн об."]),
("step", "4", "Минимальная долговечность (срок службы) подшипника *t*~n~, ч",
 "t~n~ = 10^{6} · L / (60 · n)",
 ["где *L* — долговечность подшипника, млн. об.;",
  "*n* — частота вращения кольца (вала), мин^{−1}."],
 ["Быстроходный вал (подшипник 306, *n* = 720 мин^{−1}): *t*~n1~ = 10^{6} · 2254 / (60 · 720) = 52 185 ч;",
  "Тихоходный вал (подшипник 308, *n* = 343,9 мин^{−1}): *t*~n2~ = 10^{6} · 434,8 / (60 · 343,9) = 21 072 ч."]),
("named", "Проверить условие *t*~n~ ≥ *t*~m~",
 ["*t*~n1~ = 52 185 ч > *L*~h~ = 19 622 ч; *t*~n2~ = 21 072 ч > *L*~h~ = 19 622 ч — долговечность подшипников обоих валов обеспечена; для тихоходного вала запас минимален, поэтому его дополнительно проверяем по статической грузоподъёмности при пиковой нагрузке."]),
("step", "4", "Проверка по статической грузоподъёмности при перегрузке 1,5*T*",
 "P~0~ = 1,5 · F~r~ ≤ C~0~",
 ["где *F*~r~ — радиальная нагрузка на подшипник, Н;",
  "*C*~0~ — статическая грузоподъёмность подшипника, Н."],
 ["Быстроходный вал: *P*~0~ = 1,5 · 1786 = 2679 Н ≤ *C*~0~ = 14 600 Н;",
  "Тихоходный вал: *P*~0~ = 1,5 · 4510 = 6765 Н ≤ *C*~0~ = 22 400 Н.",
  "Остаточные деформации дорожек качения при пиковой нагрузке не возникают."]),
("found", "*L*~h~ = 19 622 ч; подшипник 306: *F*~расч~ = 2143 Н, *t*~n~ = 52 185 ч > *L*~h~; подшипник 308: *F*~расч~ = 5412 Н, *t*~n~ = 21 072 ч > *L*~h~; статическая грузоподъёмность при перегрузке 1,5*T* обеспечена для обоих подшипников."),

("h2", "4.9 Подбор масла"),
("p", "Исходные данные: окружная скорость в зацеплении *V* = 2,41 м/с; контактное напряжение *σ*~H~ = 466 МПа; передаваемая мощность *P*~1~ = 6,17 кВт."),
("p", "Глубина погружения колеса в масляную ванну должна составлять не менее 10 мм и на всю высоту зуба. Уровень масла контролируется маслоуказателем; для слива и залива предусмотрены пробка и смотровой люк."),
("step", "4", "Объём масляной ванны, л (ориентировочно 0,5…0,7 л на 1 кВт передаваемой мощности)",
 "V~м~ ≈ 0,5 · P~1~",
 ["где *P*~1~ = 6,17 кВт — мощность на быстроходном валу редуктора."],
 ["V~м~ ≈ 0,5 · 6,17 = 3,1 л. Принимаем объём масла ≈ 3 л, масло индустриальное И-Г-А-68."]),
("found", "Масло И-Г-А-68, объём масляной ванны ≈ 3 л; глубина погружения колеса — не менее 10 мм и на всю высоту зуба."),

("h2", "4.10 Расчёт корпусных деталей"),
("p", "Исходные данные: межосевое расстояние *a*~w~ = 99 мм; материал корпуса — серый чугун СЧ15."),
("p", "Корпус и крышку редуктора изготовляют литьём из серого чугуна (СЧ15)."),
("step", "4", "Толщина стенки корпуса *δ*, мм",
 "δ = 0,025 · a~w~ + 1",
 ["где *a*~w~ = 99 мм — межосевое расстояние передачи."],
 ["δ = 0,025 · 99 + 1 = 3,5 мм. Принимаем *δ* = 8 мм (не менее 6 мм)."]),
("named", "Толщина стенки крышки корпуса *δ*~1~, толщина фланца пояса *b* и фундаментного фланца *b*~ф~, мм",
 ["*δ*~1~ ≈ 0,02 · *a*~w~ + 1 = 3,0 мм; принимаем *δ*~1~ = 8 мм.",
  "Толщина фланца пояса: *b* = 1,5 · *δ* = 1,5 · 8 = 12 мм.",
  "Толщина фундаментного фланца (лапы): *b*~ф~ = 2,35 · *δ* = 2,35 · 8 = 19 мм."]),
("step", "4", "Диаметр фундаментных болтов, мм",
 "d~б~ = (0,03 … 0,036) · a~w~ + 12",
 ["где *a*~w~ = 99 мм — межосевое расстояние передачи."],
 ["d~б~ = 0,03 · 99 + 12 … 0,036 · 99 + 12 = 15,0…15,6 мм. Принимаем болты М16."]),
("named", "Диаметры остальных крепёжных деталей и толщина рёбер, мм",
 ["Болты у подшипников: *d*~2~ = (0,7…0,75) · *d*~б~ = 11,2…12 → болты М12;",
  "Соединительные болты фланца: *d*~3~ = (0,5…0,6) · *d*~б~ = 8,0…9,6 → болты М10;",
  "Штифты для фиксации: *d*~ш~ = (0,5…0,6) · *d*~б~ = 8,0…9,6 → 8 мм.",
  "Толщина рёбер основания и крышки *m* = (0,85…1)·*δ*; при *δ* = 8 мм принимаем *m* = 8 мм. Рёбра повышают жёсткость корпуса и крышки и уменьшают деформации при затяжке болтовых соединений."]),
("found", "Стенка корпуса *δ* = 8 мм; стенка крышки *δ*~1~ = 8 мм; фланец пояса *b* = 12 мм; лапы *b*~ф~ = 19 мм; фундаментные болты М16; болты у подшипников М12; соединительные болты М10; штифты 8 мм; рёбра *m* = 8 мм."),

("h1", "ЗАКЛЮЧЕНИЕ"),
("p", "В результате выполнения курсовой работы спроектирован привод ленточного транспортёра для зерна по заданию 2, вариант 2. Выполнен энерго-кинематический расчёт, выбран электродвигатель АИР132S4 (5,5 кВт, 1440 мин^{−1}), передаточные отношения ступеней (*u*~1~ = 2,0; *u*~2~ = 2,094; *u*~3~ = 2,0). Рассчитаны клиноременная передача (сечение Б, 3 ремня, *D*~1~ = 140 мм, *D*~2~ = 280 мм), цепная передача (цепь ПР-19,05-3180, *z*~3~ = 25, *z*~4~ = 50) и одноступенчатый цилиндрический редуктор (*m* = 2 мм, *z*~1~ = 32, *z*~2~ = 67, *a*~w~ = 99 мм, прямозубая передача) с проверкой прочности зубьев, валов, шпонок и долговечности подшипников 306 и 308. Все условия прочности, износостойкости и долговечности выполнены."),
("p", "Оформлены кинематическая и габаритная схемы привода, компоновка редуктора и эпюры изгибающих моментов валов. Валы редуктора опираются на подшипники качения типов 306 и 308. В качестве смазочного материала принято индустриальное масло И-Г-А-68 в объёме примерно 3 л."),

("h1", "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ"),
("refs", [
 "Анурьев В.И. Справочник конструктора-машиностроителя. В 3-х тт. — М.: Машиностроение, 1999.",
 "Дунаев П.Ф., Леликов О.П. Конструирование узлов и деталей машин. — М.: Высшая школа, 2001. — 447 с.",
 "Иванов М.Н. Детали машин. — М.: Высшая школа, 2000. — 383 с.",
 "Колпаков А.П., Карнаухов И.Е. Проектирование и расчёт механических передач. — М.: Колос, 2000. — 323 с.",
 "Краузе Г.Н., Кутлин Н.Д., Сыцко С.А. Редукторы. Справочное пособие. — М.: Машиностроение, 1972. — 144 с.",
 "Кудрявцев В.Н. Детали машин. — Л.: Машиностроение, 1980. — 465 с.",
 "Кудрявцев В.Н. и др. Курсовое проектирование деталей машин. — Л.: Машиностроение, 1984. — 400 с.",
 "Ремни приводные клиновые нормального сечения. ГОСТ 1284.1-80 — ГОСТ 1284.3-80.",
 "Решетова Д.Н. Детали машин. Атлас конструкций. — М.: Машиностроение, 1972.",
 "Чернилевский Д.В. Детали машин. Проектирование приводов технологического оборудования. — М.: Машиностроение, 2002. — 556 с.",
 "Цепи приводные роликовые однорядные. ГОСТ 13568-75.",
 "Подшипники качения. ГОСТ 8338-75.",
 "Манжеты резиновые армированные. ГОСТ 8752-79.",
 "Передачи зубчатые цилиндрические. ГОСТ 1643-81.",
 "Методические материалы для самостоятельной работы студентов по направлению «Техносферная безопасность» / А.В. Костин. — Ижевск, 2016.",
]),

]

def main():
    CONTENT[:] = [(b[0], b[1], b[2], b[3], [], b[5]) if b[0] == "step" else b for b in CONTENT]
    tmp = OUT_PDF + ".pass1.pdf"
    build_pdf(CONTENT, {}, path=tmp)
    pages = find_heading_pages(tmp)
    print("TOC pages (pass1):", pages)
    build_pdf(CONTENT, pages, path=OUT_PDF)
    # second pass in case TOC length changed pagination (it should not: same #lines)
    pages2 = find_heading_pages(OUT_PDF)
    if pages2 != pages:
        print("TOC pages (pass2):", pages2)
        build_pdf(CONTENT, pages2, path=OUT_PDF)
        pages = pages2
    build_docx(CONTENT, pages)
    for f in (tmp,):
        try: os.remove(f)
        except OSError: pass
    print("PDF :", OUT_PDF)
    print("DOCX:", OUT_DOCX)

if __name__ == "__main__":
    main()
()

