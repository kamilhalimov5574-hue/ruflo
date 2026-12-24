#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Сшивка итогового PDF:
  - оболочка var3: src p1 (титул), p2 (фото задания), p3 (содержание);
    титул «вариант 3» → «вариант 2»;
    содержание перенумеровано/переписано по заголовкам v15;
  - тело v15: calc2 p4..p32 (нумерация страниц совпадает: offset = 0);
  - 9 картинок var3 (figures/patched/) вставляется поверх векторных
    фигур v15: white-rect по банду выше подписи «Рисунок N» + insert_image
    с сохранением пропорций.
"""
import pymupdf

SRC, CALC, OUT = "src.pdf", "calc2.pdf", "danie2_var2_final.pdf"
SERIF_R = "fonts/LiberationSerif-Regular.ttf"
SERIF_B = "fonts/LiberationSerif-Bold.ttf"

# ---------- содержание по заголовкам v15 (calc2) ----------
# (bold?, текст, страница)
TOC = [
    (True,  "ВВЕДЕНИЕ", 4),
    (True,  "1 ЭНЕРГО-КИНЕМАТИЧЕСКИЙ РАСЧЁТ", 5),
    (False, "1.1 Выбор двигателя", 5),
    (False, "1.2 Определение исходных данных для расчёта передач привода", 7),
    (True,  "2 РЕМЕННАЯ ПЕРЕДАЧА", 10),
    (False, "2.1 Обоснование конструкции", 10),
    (False, "2.2 Подбор сечения ремня и определение основных размеров", 10),
    (False, "2.3 Расчёт передачи по тяговой способности", 11),
    (False, "2.4 Силы, действующие на валы", 12),
    (True,  "3 ЦЕПНАЯ ПЕРЕДАЧА", 14),
    (False, "3.1 Обоснование конструкции", 14),
    (False, "3.2 Подбор цепи", 14),
    (False, "3.3 Определение основных размеров", 15),
    (False, "3.4 Силы, действующие на валы, и проверка цепи", 15),
    (True,  "4 РЕДУКТОР", 17),
    (False, "4.1 Обоснование конструкции", 17),
    (False, "4.2 Расчёт передачи", 17),
    (False, "4.3 Графическая компоновка редуктора", 19),
    (False, "4.4 Подбор подшипников и уплотнений", 20),
    (False, "4.5 Расчёт быстроходного вала", 20),
    (False, "4.6 Расчёт тихоходного вала", 24),
    (False, "4.7 Подбор и расчёт шпонок", 28),
    (False, "4.8 Срок службы подшипников", 28),
    (False, "4.9 Подбор масла", 29),
    (False, "4.10 Расчёт корпусных деталей", 30),
    (True,  "ЗАКЛЮЧЕНИЕ", 31),
    (True,  "ЛИТЕРАТУРА", 32),
]

# ---------- слоты картинок: (страница calc2, подпись, файл) ----------
SLOTS = [
    (7,  "Рисунок 2",  "figures/patched/x479.png"),
    (19, "Рисунок 3",  "figures/patched/x2564.png"),
    (21, "Рисунок 4",  "figures/patched/x2842.png"),
    (21, "Рисунок 5",  "figures/patched/x2847.png"),
    (22, "Рисунок 6",  "figures/patched/x2861.png"),
    (22, "Рисунок 7",  "figures/patched/x2925.png"),
    (23, "Рисунок 8",  "figures/patched/x2968.png"),
    (25, "Рисунок 10", "figures/patched/x3289.png"),
    (25, "Рисунок 11", "figures/patched/x3316.png"),
]

PAGE_W = 595.0  # A4 width; высоту берём из doc


def text_lines(page):
    """[(x0, y0, x1, y1, text)] — строки текста страницы."""
    out = []
    for b in page.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            t = "".join(s["text"] for s in l["spans"])
            x0, y0, x1, y1 = l["bbox"]
            out.append((x0, y0, x1, y1, t))
    return out


def is_body(x0, x1):
    """Абзац/формула body-текста: слева и широкий.
    Подписи фигур — узкие (w<240), поэтому не попадают."""
    return x0 <= 130 and (x1 - x0) >= 240


def main():
    src = pymupdf.open(SRC)
    calc = pymupdf.open(CALC)
    out = pymupdf.open()
    out.insert_pdf(src, from_page=0, to_page=2)     # p1 титул, p2 фото, p3 содержание
    out.insert_pdf(calc, from_page=3, to_page=31)   # p4..p32 тело v15

    # ===== 1) титул: вариант 3 → вариант 2 =====
    p1 = out[0]
    title = None
    for b in p1.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            for s in l["spans"]:
                if "вариант 3" in s["text"]:
                    title = (s["origin"], s["size"], s["text"])
    assert title, "строка «вариант 3» на титуле не найдена"
    origin, size, text = title
    new_text = text.replace("вариант 3", "вариант 2")
    w_text = pymupdf.Font(fontfile=SERIF_R).text_length(text, fontsize=size)
    r = pymupdf.Rect(origin[0] - 3, origin[1] - size, origin[0] + w_text + 6,
                     origin[1] + 4)
    p1.add_redact_annot(r)
    p1.apply_redactions()
    p1.insert_text(origin, new_text, fontsize=size, fontname="LSerif",
                   fontfile=SERIF_R, color=(0, 0, 0))
    print(f"титул: «{text.strip()}» → «{new_text.strip()}»")

    # ===== 2) содержание (src p3) =====
    p3 = out[2]
    lines = text_lines(p3)
    entries = [L for L in lines if L[0] >= 80 and L[0] <= 110 and 90 <= L[1] <= 600
               and ("..." in L[4] or L[4].strip().startswith(("ВВЕДЕНИЕ", "1 ", "2 ",
                                                             "3 ", "4 ", "ЗАКЛЮЧЕНИЕ",
                                                             "СПИСОК")))]
    assert entries, "строки содержания не найдены"
    y_first = min(e[1] for e in entries)          # верх первой строки
    y_last = max(e[3] for e in entries)           # низ последней строки
    # базовая линия первой строки (origin.y у span)
    base0 = None
    for b in p3.get_text("dict")["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            if abs(l["bbox"][1] - y_first) < 1:
                base0 = l["spans"][0]["origin"][1]
    assert base0, "базовая линия содержания не найдена"
    dy = 16.97
    x_bold, x_reg, right = 85.2, 106.4, 552.8

    p3.add_redact_annot(pymupdf.Rect(80, y_first - 6, right + 6, y_last + 6))
    p3.apply_redactions()
    p3.insert_font(fontname="LSerif", fontfile=SERIF_R)
    p3.insert_font(fontname="LSerifB", fontfile=SERIF_B)
    f_r = pymupdf.Font(fontfile=SERIF_R)
    f_b = pymupdf.Font(fontfile=SERIF_B)
    for i, (bold, title_t, page_no) in enumerate(TOC):
        yb = base0 + i * dy
        x0 = x_bold if bold else x_reg
        font = f_b if bold else f_r
        fn = "LSerifB" if bold else "LSerif"
        num = str(page_no)
        w_t = font.text_length(title_t, fontsize=13)
        w_n = font.text_length(num, fontsize=13)
        w_dot = font.text_length(".", fontsize=13)
        x_num = right - w_n
        n = max(4, int((x_num - w_t - x0 - 4 * w_dot) / w_dot))
        p3.insert_text((x0, yb), title_t, fontsize=13, fontname=fn, color=(0, 0, 0))
        p3.insert_text((x0 + w_t + w_dot, yb), "." * n, fontsize=13, fontname=fn,
                       color=(0, 0, 0))
        p3.insert_text((x_num, yb), num, fontsize=13, fontname=fn, color=(0, 0, 0))
    print(f"содержание: {len(TOC)} строк (y {y_first:.1f}..{y_last:.1f})")

    # ===== 3) картинки =====
    for pno, cap_prefix, img_path in SLOTS:
        page = out[pno - 1]            # нумерация calc2 = нумерация итоговая
        lines = text_lines(page)
        caps = [L for L in lines if L[4].strip().startswith(cap_prefix)
                and not (cap_prefix == "Рисунок 2"
                         and L[4].strip().startswith("Рисунок 2а"))]
        assert len(caps) == 1, f"p{pno} {cap_prefix}: найдено подписей {len(caps)}"
        cx0, cy0, cx1, cy1, cap_t = caps[0]
        print(f"  p{pno} «{cap_t.strip()[:50]}» ← {img_path}")

        # банд: выше подписи, ниже последнего body-текста / предыдущей подписи
        body_ys = [L[3] for L in lines
                   if is_body(L[0], L[2]) and L[3] < cy0 and L[1] > 36]
        # подписи предыдущих рисунков (+ продолжение многострочной подписи,
        # напр. «X0Y)» — вторая строка; иначе банд её затирает)
        prev_caps = [L for L in lines
                     if L[4].strip().startswith("Рисунок") and L[3] < cy0]
        if prev_caps:
            lb = max(L[3] for L in prev_caps)
            cur = lb
            grew = True
            while grew:
                grew = False
                for L in lines:
                    if (L[1] >= cur and L[1] - cur <= 14 and L[3] < cy0
                            and L[3] > lb and L[4].strip()
                            and not L[4].strip().startswith("Рисунок")):
                        lb = L[3]
                        cur = lb
                        grew = True
            lower_bound = lb
        else:
            lower_bound = 36
        cands = [y + 4 for y in body_ys if y > lower_bound - 1]
        band_top = max(cands) if cands else (lower_bound + 4)
        band_bottom = cy0 - 4
        assert band_bottom - band_top > 60, \
            f"p{pno} {cap_prefix}: банд слишком мал ({band_top:.0f}..{band_bottom:.0f})"

        rect = pymupdf.Rect(36, band_top, PAGE_W - 36, band_bottom)
        page.draw_rect(rect, color=None, fill=(1, 1, 1), width=0)

        # вставка с пропорциями
        img = pymupdf.Pixmap(img_path)
        iw, ih = img.width, img.height
        bw, bh = rect.width, rect.height
        scale = min(bw / iw, bh / ih)
        w, h = iw * scale, ih * scale
        x = rect.x0 + (bw - w) / 2
        y = rect.y0 + (bh - h) / 2
        page.insert_image(pymupdf.Rect(x, y, x + w, y + h), filename=img_path)
        print(f"      банд {band_top:.0f}..{band_bottom:.0f}, "
              f"картинка {w:.0f}×{h:.0f} @ ({x:.0f},{y:.0f})")

    out.save(OUT, deflate=True)
    print(f"→ {OUT} ({out.page_count} стр.)")
    out.close()
    src.close()
    calc.close()


if __name__ == "__main__":
    main()
