#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборочный чертёж редуктора ТМСМ01.05.00.00 СБ (привод ленточного
транспортера для зерна, Халимов К.Ф., УдГАУ 32155).

Данные взяты из пояснительной записки курсовой работы
«Khalimov конец_KR_privod_zerna.pdf» (ТМСМ01.05.00.00):
  - одноступенчатый цилиндрический редуктор, прямозубая передача
  - модуль m = 2 мм, z1 = 32 (шестерня), z2 = 67 (колесо), u2 = 2,094
  - aw = 99 мм; d1 = 64, da1 = 68, df1 = 59, b1 = 75 мм
               d2 = 134, da2 = 138, df2 = 129, b2 = 70 мм
  - Т1 = 81,8 Н·м (n1 = 720 мин-1), Т2 = 162,9 Н·м (n2 = 343,9 мин-1)
  - подшипники 306 (30x72x19) быстроходный вал, 308 (40x90x23) тихоходный
  - быстроходный вал: ⌀25 под шкив, ⌀28 под манжету, ⌀30к6 подшипник,
    ⌀34 упор; расстояние между подшипниками 140 мм
  - тихоходный вал: ⌀32 под звёздочку, ⌀36 под манжету, ⌀40к6 подшипник,
    ⌀45 под колесо; расстояние между подшипниками 160 мм
  - шпонки: 8x7x40 (быстроходный), 10x8x45 (звёздочка), 14x9x50 (колесо),
    ГОСТ 23360-78
  - корпус СЧ15, стенка δ=8 мм, фланец пояса 12 мм, лапы 19 мм,
    фундаментные болты М16 (отв. ⌀18), штифты ⌀8
  - манжеты ГОСТ 8752-79: 1-28x47x10 и 1-36x52x10
  - масло И-Г-А-68, объём ≈3 л

Компоновка листа — по примеру SAVE_20261228_161700.jpg
(ТМСМ01.05.00.00 СБ, формат А1): главный вид + вид слева + разрез
по осям валов под главным видом, технические характеристики справа.

На выходе: PDF (PyMuPDF, шрифт встраивается) и SVG (тот же код,
шрифт встраивается base64) — лист А1 и спецификация А4.

Запуск:  python3 build_drawing.py
"""

import base64
import math
import os

import pymupdf as fitz
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

BASE = os.path.dirname(os.path.abspath(__file__))
FONT_PATH = os.path.join(BASE, "fonts", "gost_B_italic.ttf")
OUT_DIR = BASE

S = 72.0 / 25.4  # мм -> пункты PDF

# ----------------------------------------------------------------------------
# Холст: рисует одновременно в PDF (PyMuPDF) и в SVG.
# Все координаты — миллиметры листа, начало слева сверху, Y вниз.
# rot у текста — визуальный поворот против часовой стрелки, градусы
# (0 = слева направо, 90 = снизу вверх).
# ----------------------------------------------------------------------------


class Canvas:
    def __init__(self, w_mm, h_mm, title=""):
        self.w, self.h = w_mm, h_mm
        self.doc = fitz.open()
        self.page = self.doc.new_page(width=w_mm * S, height=h_mm * S)
        self.page.insert_font(fontname="GOSTBI", fontfile=FONT_PATH)
        self.font = fitz.Font(fontfile=FONT_PATH)
        self.svg = []
        font_b64 = base64.b64encode(open(FONT_PATH, "rb").read()).decode()
        self.svg.append(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm}mm" '
            f'height="{h_mm}mm" viewBox="0 0 {w_mm} {h_mm}">\n'
            "<style>\n"
            "@font-face{font-family:'GOSTB';"
            f"src:url(data:font/ttf;base64,{font_b64}) format('truetype');}}\n"
            "text{font-family:'GOSTB',sans-serif;fill:#000;}\n"
            "</style>\n"
            f"<title>{title}</title>\n"
            f'<rect x="0" y="0" width="{w_mm}" height="{h_mm}" fill="#fff"/>\n'
        )

    # --- внутреннее -------------------------------------------------------
    def _pdf_dashes(self, dash):
        if not dash:
            return None
        vals = " ".join(f"{float(v) * S:.2f}" for v in dash.split())
        return f"[{vals}] 0"

    def _svg_dash(self, dash):
        return f' stroke-dasharray="{dash}"' if dash else ""

    def _shape(self):
        return self.page.new_shape()

    # --- примитивы --------------------------------------------------------
    def line(self, x1, y1, x2, y2, w=0.5, dash=None):
        sh = self._shape()
        sh.draw_line(fitz.Point(x1 * S, y1 * S), fitz.Point(x2 * S, y2 * S))
        sh.finish(color=(0, 0, 0), width=w * S, dashes=self._pdf_dashes(dash),
                  closePath=False)
        sh.commit()
        self.svg.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="#000" stroke-width="{w}"{self._svg_dash(dash)}/>\n')

    def lines(self, segs, w=0.25, dash=None):
        """Несколько отрезков одним элементом (штриховка)."""
        if not segs:
            return
        path = []
        for (x1, y1), (x2, y2) in segs:
            sh = self._shape()
            sh.draw_line(fitz.Point(x1 * S, y1 * S), fitz.Point(x2 * S, y2 * S))
            sh.finish(color=(0, 0, 0), width=w * S,
                      dashes=self._pdf_dashes(dash), closePath=False)
            sh.commit()
            path.append(f"M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}")
        self.svg.append(
            f'<path d="{" ".join(path)}" stroke="#000" stroke-width="{w}" '
            f'fill="none"{self._svg_dash(dash)}/>\n')

    def poly(self, pts, w=0.5, dash=None, close=True, fill=None, stroke=True):
        """Ломаная/полигон. fill=None — без заливки, 'white'/'black'."""
        sh = self._shape()
        ppts = [fitz.Point(x * S, y * S) for x, y in pts]
        sh.draw_polyline(ppts)
        fcol = None
        if fill == "white":
            fcol = (1, 1, 1)
        elif fill == "black":
            fcol = (0, 0, 0)
        sh.finish(color=(0, 0, 0) if stroke else None, fill=fcol, width=w * S,
                  dashes=self._pdf_dashes(dash), closePath=close)
        sh.commit()
        d = f"M{pts[0][0]:.2f} {pts[0][1]:.2f}" + "".join(
            f"L{x:.2f} {y:.2f}" for x, y in pts[1:])
        if close:
            d += "Z"
        fsvg = fill if fill else "none"
        ssvg = "#000" if stroke else "none"
        self.svg.append(
            f'<path d="{d}" stroke="{ssvg}" stroke-width="{w}" fill="{fsvg}"'
            f'{self._svg_dash(dash)}/>\n')

    def rect(self, x1, y1, x2, y2, w=0.5, dash=None, fill=None, stroke=True):
        self.poly([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], w=w, dash=dash,
                  close=True, fill=fill, stroke=stroke)

    def circle(self, cx, cy, r, w=0.5, dash=None, fill=None):
        sh = self._shape()
        sh.draw_circle(fitz.Point(cx * S, cy * S), r * S)
        fcol = None
        if fill == "white":
            fcol = (1, 1, 1)
        elif fill == "black":
            fcol = (0, 0, 0)
        sh.finish(color=(0, 0, 0), fill=fcol, width=w * S,
                  dashes=self._pdf_dashes(dash), closePath=True)
        sh.commit()
        fsvg = fill if fill else "none"
        self.svg.append(
            f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" stroke="#000" '
            f'stroke-width="{w}" fill="{fsvg}"{self._svg_dash(dash)}/>\n')

    def text_w(self, s, size):
        return self.font.text_length(s, fontsize=size * S) / S

    def text(self, s, x, y, size=5.0, align="left", rot=0):
        """x,y — точка на базовой линии (привязка по align вдоль направления)."""
        tw = self.text_w(s, size)
        off = {"left": 0.0, "center": tw / 2.0, "right": tw}[align]
        # стартовая точка без поворота (для morph / svg-transform)
        sx, sy = x - off, y
        if rot % 360 == 0:
            self.page.insert_text(fitz.Point(sx * S, sy * S), s,
                                  fontname="GOSTBI", fontsize=size * S)
        else:
            twr = fitz.TextWriter(self.page.rect)
            anchor = fitz.Point(x * S, y * S)
            twr.append(fitz.Point(sx * S, sy * S), s, font=self.font,
                       fontsize=size * S)
            twr.write_text(self.page, morph=(anchor, fitz.Matrix(rot)))
        tr = ""
        if rot % 360 != 0:
            tr = f' transform="rotate({-rot} {x:.2f} {y:.2f})"'
        self.svg.append(
            f'<text x="{sx:.2f}" y="{sy:.2f}" font-size="{size}"{tr}>'
            f"{_esc(s)}</text>\n")

    def arrow(self, x, y, ang_deg, length=3.2, width=1.1):
        """Стрелка-остриё в точке (x,y) по направлению ang_deg (визуально,
        против часовой стрелки от +x)."""
        a = math.radians(ang_deg)
        dx, dy = math.cos(a), -math.sin(a)
        px, py = -dy, dx
        bx, by = x - dx * length, y - dy * length
        pts = [(x, y), (bx + px * width / 2, by + py * width / 2),
               (bx - px * width / 2, by - py * width / 2)]
        self.poly(pts, w=0.3, close=True, fill="black")

    def hatch(self, poly, spacing=4.0, angle=45.0, w=0.22):
        """Штриховка shapely-полигона. angle — визуальный наклон линий."""
        if poly.is_empty:
            return
        a = math.radians(angle)
        dx, dy = math.cos(a), -math.sin(a)          # направление линий
        nx, ny = -dy, dx                            # нормаль
        minx, miny, maxx, maxy = poly.bounds
        cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
        R = math.hypot(maxx - minx, maxy - miny)
        t0 = cx * nx + cy * ny
        segs = []
        t = t0 - R
        while t <= t0 + R:
            # точка на линии в проекции центра полигона (не от начала координат!)
            bx = cx + nx * (t - t0)
            by = cy + ny * (t - t0)
            ln = LineString([(bx - dx * R, by - dy * R),
                             (bx + dx * R, by + dy * R)])
            inter = ln.intersection(poly)
            if not inter.is_empty:
                geoms = []
                if inter.geom_type == "LineString":
                    geoms = [inter]
                elif inter.geom_type == "MultiLineString":
                    geoms = list(inter.geoms)
                for g in geoms:
                    if g.length > 0.8:
                        coords = list(g.coords)
                        segs.append((coords[0], coords[-1]))
            t += spacing
        self.lines(segs, w=w)

    # --- вывод ------------------------------------------------------------
    def save(self, pdf_path, svg_path=None):
        self.svg.append("</svg>\n")
        self.doc.save(pdf_path)
        if svg_path:
            with open(svg_path, "w", encoding="utf-8") as f:
                f.write("".join(self.svg))


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


# ----------------------------------------------------------------------------
# Геометрические помощники (координаты листа, мм)
# ----------------------------------------------------------------------------

def arc_pts(cx, cy, r, a1, a2, step=4.0):
    """Точки дуги. Углы — математические (0 = +x, против часовой в модели
    с Y вверх); в лист (Y вниз) переводит вызывающий код либо здесь
    через sheet=True."""
    pts = []
    n = max(2, int(abs(a2 - a1) / step) + 1)
    for i in range(n + 1):
        a = math.radians(a1 + (a2 - a1) * i / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def rounded_rect_poly(x1, y1, x2, y2, r):
    pts = []
    for cxr, cyr, a1, a2 in [(x2 - r, y1 + r, -90, 0), (x2 - r, y2 - r, 0, 90),
                             (x1 + r, y2 - r, 90, 180), (x1 + r, y1 + r, 180, 270)]:
        pts += arc_pts(cxr, cyr, r, a1, a2, step=9.0)
    return Polygon(pts)


def rect_poly(x1, y1, x2, y2):
    return Polygon([(x1, y1), (x2, y1), (x2, y2), (x1, y2)])


def circle_poly(cx, cy, r, res=48):
    return Point(cx, cy).buffer(r, resolution=res // 4)


def hex_pts(cx, cy, r_corner, rot_deg=0):
    return [(cx + r_corner * math.cos(math.radians(rot_deg + 60 * k)),
             cy + r_corner * math.sin(math.radians(rot_deg + 60 * k)))
            for k in range(6)]


# ----------------------------------------------------------------------------
# Размерные линии и выноски (ГОСТ 2.307 / 2.316)
# ----------------------------------------------------------------------------

DASH_CENTER = "16 3 3.5 3"
DASH_HIDDEN = "6 2.2"
DIM_SIZE = 5.0


def dim_h(cv, x1, x2, y, label, ext_y1, ext_y2, label_rot=0):
    """Горизонтальная размерная линия на высоте y между x1..x2;
    выносные линии от точек (x1,ext_y1) и (x2,ext_y2)."""
    cv.line(x1, ext_y1, x1, y + (3 if y > ext_y1 else -3), w=0.22)
    cv.line(x2, ext_y2, x2, y + (3 if y > ext_y2 else -3), w=0.22)
    cv.line(x1, y, x2, y, w=0.3)
    cv.arrow(x1, y, 180)
    cv.arrow(x2, y, 0)
    cv.text(label, (x1 + x2) / 2, y - 1.6, size=DIM_SIZE, align="center",
            rot=label_rot)


def dim_v(cv, x, y1, y2, label, ext_x1, ext_x2):
    """Вертикальная размерная линия (y1 сверху, y2 снизу листа)."""
    cv.line(ext_x1, y1, x + (3 if x > ext_x1 else -3), y1, w=0.22)
    cv.line(ext_x2, y2, x + (3 if x > ext_x2 else -3), y2, w=0.22)
    cv.line(x, y1, x, y2, w=0.3)
    cv.arrow(x, y1, 90)
    cv.arrow(x, y2, 270)
    cv.text(label, x - 2.2, (y1 + y2) / 2, size=DIM_SIZE, align="center", rot=90)


def chain_h(cv, nodes, labels, y, ext_top):
    """Цепочка горизонтальных размеров. nodes — [x0,x1,...,xn],
    labels — подписи сегментов. Выносные линии от ext_top."""
    for x in nodes:
        cv.line(x, ext_top, x, y + 3, w=0.22)
    cv.line(nodes[0], y, nodes[-1], y, w=0.3)
    for (a, b) in zip(nodes[:-1], nodes[1:]):
        cv.arrow(a, y, 180)
        cv.arrow(b, y, 0)
    for lab, a, b in zip(labels, nodes[:-1], nodes[1:]):
        if (b - a) >= 13:
            cv.text(lab, (a + b) / 2, y - 1.6, size=DIM_SIZE, align="center")
        else:  # узкий сегмент — подпись над линией со сдвигом
            cv.text(lab, (a + b) / 2, y - 1.6, size=DIM_SIZE, align="center")


def leader(cv, tx, ty, pts, w=0.28):
    """Лидер-выноска: точка на детали (tx,ty) -> ломанная pts (конец — полка).
    Стрелка у детали, направление — от второй точки к первой."""
    allpts = [(tx, ty)] + pts
    cv.poly(allpts, w=w, close=False)
    (x1, y1), (x2, y2) = allpts[0], allpts[1]
    ang = math.degrees(math.atan2(-(y1 - y2), x1 - x2))
    cv.arrow(tx, ty, ang, length=3.0, width=1.0)


def balloon(cv, num, tx, ty, shelf_x, shelf_y, side="r", stack=1):
    """Выноска позиции: полка длиной 22 мм, номер над полкой.
    side='r' — полка от точки влево направо (лидер подходит слева),
    side='l' — полка влево от лидера. stack>1 — группа (болт/гайка/шайба):
    дополнительные полки ниже с номерами num+1, num+2..."""
    if side == "r":
        x1, x2 = shelf_x, shelf_x + 22
        tx_num = shelf_x + 1.5
    else:
        x1, x2 = shelf_x - 22, shelf_x
        tx_num = shelf_x - 20.5
    leader(cv, tx, ty, [(x1 if side == "r" else x2, shelf_y)])
    for i in range(stack):
        yy = shelf_y + i * 7.0
        cv.line(x1, yy, x2, yy, w=0.35)
        if i > 0:
            cv.line(x1, yy - 7.0, x1, yy, w=0.35)
        cv.text(str(num + i), tx_num, yy - 1.4, size=DIM_SIZE)


# CHUNK2-MARKER

# ----------------------------------------------------------------------------
# Рамка листа и основная надпись (ГОСТ 2.104, форма 1)
# ----------------------------------------------------------------------------

DESIGNATION = "ТМСМ01.05.00.00 СБ"


def draw_frame(cv, w, h):
    # внутренняя рамка: слева 20 мм, остальные поля 5 мм
    cv.rect(20, 5, w - 5, h - 5, w=0.7)
    # штамп обозначения слева вверху (повёрнут, как в примере)
    cv.rect(20, 5, 94, 19, w=0.5)
    cv.text(DESIGNATION, 57, 15.2, size=7, align="center", rot=180)


def draw_title_block(cv, x0, y0, designation, name1, name2, org,
                     scale_txt, dev="Халимов К.Ф.", prov="Костин А.В."):
    """Основная надпись 185x55 (ГОСТ 2.104 форма 1). (x0,y0) — левый
    верхний угол. Справа внизу — организация (например, УдГАУ 32155)."""
    X1 = x0 + 185
    Y1 = y0 + 55
    cv.rect(x0, y0, X1, Y1, w=0.7)
    # --- левая таблица (ширина 62): строки изменений в полосе обозначения
    lx = x0 + 62
    for b in (3.75, 7.5, 11.25, 15):
        cv.line(x0, y0 + b, lx, y0 + b, w=0.35)
    cv.line(lx, y0, lx, Y1, w=0.5)
    for xx in (x0 + 6, x0 + 15, x0 + 41, x0 + 53):
        cv.line(xx, y0, xx, Y1, w=0.35)
    # строки ниже полосы обозначения: шапка, подписи
    rowb = [15, 21, 26.5, 32, 37, 42.5, 48, 55]  # границы от y0
    for b in rowb[1:-1]:
        cv.line(x0, y0 + b, lx, y0 + b, w=0.35)
    for t, cx in [("Изм.", x0 + 3), ("Лист", x0 + 10.5), ("№ докум.", x0 + 28),
                  ("Подп.", x0 + 47), ("Дата", x0 + 57.5)]:
        cv.text(t, cx, y0 + 19.6, size=3.6, align="center")
    for lab, b in [("Разраб.", 26.5), ("Пров.", 32), ("Т.контр.", 37),
                   ("Н.контр.", 48), ("Утв.", 55)]:
        cv.text(lab, x0 + 1.2, y0 + b - 1.5, size=3.8)
    cv.text(dev, x0 + 16.5, y0 + 25, size=4)
    cv.text(prov, x0 + 16.5, y0 + 30.5, size=4)
    # --- обозначение (центр правой части, правее левой таблицы) ---
    cv.line(lx, y0 + 15, X1, y0 + 15, w=0.5)
    cv.text(designation, (lx + X1) / 2, y0 + 11.5, size=11, align="center")
    # --- наименование ---
    nx1 = lx + 72
    cv.line(nx1, y0 + 15, nx1, Y1, w=0.5)
    cv.line(lx, y0 + 37, nx1, y0 + 37, w=0.5)
    cv.text(name1, (lx + nx1) / 2, y0 + 29, size=11, align="center")
    cv.text(name2, (lx + nx1) / 2, y0 + 35.5, size=9, align="center")
    # --- правая таблица (ширина 51): Лит.|Масса|Масштаб / Лист|Листов|1 ---
    rx = nx1
    cv.line(rx, y0 + 22, X1, y0 + 22, w=0.35)
    cv.line(rx, y0 + 31, X1, y0 + 31, w=0.35)
    cv.line(rx, y0 + 37, X1, y0 + 37, w=0.5)
    cv.line(rx + 10, y0 + 15, rx + 10, y0 + 31, w=0.35)
    cv.line(rx + 30, y0 + 15, rx + 30, y0 + 37, w=0.35)
    cv.line(rx + 15, y0 + 31, rx + 15, y0 + 37, w=0.35)
    for xx in (rx + 3.33, rx + 6.66):
        cv.line(xx, y0 + 22, xx, y0 + 31, w=0.25)
    for t, cx in [("Лит.", rx + 5), ("Масса", rx + 20), ("Масштаб", rx + 40.5)]:
        cv.text(t, cx, y0 + 20.5, size=4.2, align="center")
    if scale_txt:
        cv.text(scale_txt, rx + 40.5, y0 + 29.5, size=9, align="center")
    cv.text("Лист", rx + 7.5, y0 + 35.5, size=4.2, align="center")
    cv.text("Листов", rx + 22.5, y0 + 35.5, size=4.2, align="center")
    cv.text("1", rx + 40.5, y0 + 35.5, size=7, align="center")
    # --- организация ---
    cv.text(org, (rx + X1) / 2, y0 + 48, size=8.5, align="center")


def draw_tech(cv, x, y):
    lines = [
        ("Технические характеристики:", True),
        ("1 Передаточное число – 2,094;", False),
        ("2 Модуль – 2 мм; зубья: шестерня 32, колесо 67;", False),
        ("3 Межосевое расстояние – 99 мм;", False),
        ("4 Крутящий момент на выходном валу – 162,9 Н·м;", False),
        ("5 Частота вращения выходного вала – 343,9 мин-1;", False),
        ("6 Коэффициент полезного действия редуктора – 0,97;", False),
        ("7 Подшипники качения 306 и 308, установлены враспор;", False),
        ("8 Объём масла – 3 л.", False),
        ("9 Масло индустриальное И-Г-А-68 по ГОСТ 20799-88.", False),
        ("10 Уровень масла контролировать по маслоуказателю.", False),
    ]

    # заголовок с подчёркиванием
    cv.text(lines[0][0], x, y + 6, size=6.5)
    wline = cv.text_w(lines[0][0], 6.5)
    cv.line(x, y + 7.6, x + wline, y + 7.6, w=0.35)
    yy = y + 16
    for t, _ in lines[1:]:
        cv.text(t, x, yy + 5, size=6)
        yy += 8.2


# ----------------------------------------------------------------------------
# ГЛАВНЫЙ ВИД (модель: x — межосевое направление, y — вверх; листы справа)
# Медленная ось (колесо) слева, быстрая (шестерня) справа, aw = 99.
# ----------------------------------------------------------------------------

def draw_main(cv):
    MX = lambda x: 155 + x
    MY = lambda y: 133 - y
    SX, SY = MX(0), MY(0)          # тихоходный вал (колесо)
    FX, FY = MX(99), MY(0)         # быстроходный вал (шестерня)

    # --- центральные линии (до контуров) ---
    cv.line(MX(-125), SY, MX(189), SY, w=0.3, dash=DASH_CENTER)
    cv.line(SX, MY(99), SX, MY(-117), w=0.3, dash=DASH_CENTER)
    cv.line(FX, MY(63), FX, MY(-117), w=0.3, dash=DASH_CENTER)

    # --- делительная окружность колеса ⌀134 (фантомная, под приливом) ---
    cv.circle(SX, SY, 67, w=0.3, dash=DASH_CENTER)

    # --- фундаментный фланец (лапы), 19 мм ---
    cv.rect(MX(-104), MY(-108), MX(168), MY(-89), w=0.6, fill="white")
    # отверстия ⌀18 под болты М16 (передний ряд), x = -79 и 143
    for hx in (-79, 143):
        cv.line(MX(hx - 9), MY(-89), MX(hx - 9), MY(-108), w=0.35)
        cv.line(MX(hx + 9), MY(-89), MX(hx + 9), MY(-108), w=0.35)

    # --- силуэт корпуса с крышкой ---
    slow_arc = [(MX(92 * math.cos(math.radians(a))),
                 MY(92 * math.sin(math.radians(a))))
                for a in range(168, 57, -4)]
    fast_arc = [(MX(99 + 56 * math.cos(math.radians(a))),
                 MY(56 * math.sin(math.radians(a))))
                for a in range(104, 11, -4)]
    body = ([(MX(-88), MY(-89)), (MX(-91), MY(-28)), (MX(-92), MY(6))]
            + slow_arc
            + [(MX(85.5), MY(54.3))]
            + fast_arc
            + [(MX(155), MY(-25)), (MX(150), MY(-89))])
    cv.poly(body, w=0.7, close=True, fill="white")

    # --- фланец разъёма корпуса с крышкой (y = ±11) ---
    cv.poly(list(rounded_rect_poly(MX(-118), MY(11), MX(182), MY(-11),
                                   11).exterior.coords),
            w=0.5, close=True, fill="white")
    # болты М10 фланца (передний ряд, x=-103 и 167): головка сверху, гайка снизу
    for bx in (-103, 167):
        cv.rect(MX(bx - 8), MY(20), MX(bx + 8), MY(11), w=0.35, fill="white")
        cv.rect(MX(bx - 10), MY(13.5), MX(bx + 10), MY(11), w=0.3)
        cv.rect(MX(bx - 8), MY(-20), MX(bx + 8), MY(-11), w=0.35, fill="white")
        cv.rect(MX(bx - 10), MY(-13.5), MX(bx + 10), MY(-11), w=0.3)
        # фаски на углах головок и гаек
        cv.line(MX(bx - 8), MY(17.5), MX(bx - 5.5), MY(20), w=0.3)
        cv.line(MX(bx + 8), MY(17.5), MX(bx + 5.5), MY(20), w=0.3)
        cv.line(MX(bx - 8), MY(-17.5), MX(bx - 5.5), MY(-20), w=0.3)
        cv.line(MX(bx + 8), MY(-17.5), MX(bx + 5.5), MY(-20), w=0.3)
    # установочный штифт ⌀8 слева (передний ряд)
    cv.rect(MX(-88), MY(11), MX(-80), MY(-11), w=0.35, fill="white")
    cv.line(MX(-84), MY(16), MX(-84), MY(-16), w=0.25, dash=DASH_CENTER)

    # --- общий прилив под подшипники (объединение окружностей ⌀130 и ⌀110) ---
    pad = unary_union([Point(0, 0).buffer(65, resolution=48),
                       Point(99, 0).buffer(55, resolution=48)])
    pad_pts = [(MX(x), MY(y)) for x, y in pad.exterior.coords]
    cv.poly(pad_pts, w=0.5, close=True, fill="white")

    # --- рёбра жёсткости на передней стенке ---
    cv.poly([(MX(-8), MY(44)), (MX(8), MY(44)), (MX(5), MY(86)),
             (MX(-5), MY(86))], w=0.4, close=True, fill="white")
    cv.poly([(MX(-8), MY(-50)), (MX(8), MY(-50)), (MX(5), MY(-89)),
             (MX(-5), MY(-89))], w=0.4, close=True, fill="white")
    cv.poly([(MX(91), MY(-42)), (MX(107), MY(-42)), (MX(104), MY(-89)),
             (MX(94), MY(-89))], w=0.4, close=True, fill="white")
    # галтели у оснований нижних рёбер
    cv.line(MX(-5), MY(-89), MX(-10), MY(-81), w=0.3)
    cv.line(MX(5), MY(-89), MX(10), MY(-81), w=0.3)
    cv.line(MX(94), MY(-89), MX(89), MY(-81), w=0.3)
    cv.line(MX(104), MY(-89), MX(109), MY(-81), w=0.3)

    # --- крышки подшипников ---
    # быстроходная (глухая, передняя) — рисуем первой (позади тихоходной)
    cv.circle(FX, FY, 53, w=0.6, fill="white")          # фланец ⌀106
    cv.circle(FX, FY, 38, w=0.4)                        # ступень
    cv.circle(FX, FY, 10, w=0.35)                       # центр глухой крышки
    cv.circle(FX, FY, 4.5, w=0.3)                       # центральное углубление
    cv.circle(FX, FY, 43, w=0.25, dash=DASH_CENTER)     # окружность болтов
    for a_deg in (15, 75, 135, 195, 255, 315):
        a = math.radians(a_deg)
        bx, by = FX + 43 * math.cos(a), FY - 43 * math.sin(a)
        cv.circle(bx, by, 10.5, w=0.3)
        cv.poly(hex_pts(bx, by, 11, rot_deg=a_deg + 30), w=0.4,
                close=True, fill="white")
        cv.circle(bx, by, 6, w=0.3)
    # тихоходная (проходная с манжетой, передняя) — поверх
    cv.circle(SX, SY, 61, w=0.6, fill="white")          # фланец ⌀122
    cv.circle(SX, SY, 47, w=0.4)                        # ступень
    cv.circle(SX, SY, 26, w=0.4)                        # гнездо манжеты ⌀52
    cv.circle(SX, SY, 51, w=0.25, dash=DASH_CENTER)     # окружность болтов
    for a_deg in (30, 90, 150, 210, 270, 330):
        a = math.radians(a_deg)
        bx, by = SX + 51 * math.cos(a), SY - 51 * math.sin(a)
        cv.circle(bx, by, 12.5, w=0.3)
        cv.poly(hex_pts(bx, by, 11, rot_deg=a_deg + 30), w=0.4,
                close=True, fill="white")
        cv.circle(bx, by, 6.5, w=0.3)
    # выходной конец тихоходного вала ⌀32 со шпоночным пазом
    cv.circle(SX, SY, 16, w=0.5, fill="white")
    cv.rect(SX - 5, SY - 15.2, SX + 5, SY - 11, w=0.4, fill="white")
    # осевые риски на торце тихоходного вала
    cv.line(SX - 23, SY, SX - 18, SY, w=0.25, dash=DASH_CENTER)
    cv.line(SX + 18, SY, SX + 23, SY, w=0.25, dash=DASH_CENTER)
    cv.line(SX, SY - 23, SX, SY - 18, w=0.25, dash=DASH_CENTER)
    cv.line(SX, SY + 18, SX, SY + 23, w=0.25, dash=DASH_CENTER)

    # --- смотровой люк с пробкой на наклонной крышке ---
    # наклон между дугами: направление -33°, центр люка ≈ (68, 73)
    ang = math.radians(-33)
    ux, uy = math.cos(ang), math.sin(ang)      # вдоль наклонa (модель)
    nx, ny = -uy, ux                           # наружу (модель)
    cxm, cym = 65, 68.5

    def on_lu(u, v):
        return (MX(cxm + ux * u + nx * v), MY(cym + uy * u + ny * v))

    plate = [on_lu(-28, 0), on_lu(28, 0), on_lu(28, 4), on_lu(-28, 4)]
    cv.poly(plate, w=0.5, close=True, fill="white")
    cv.poly([on_lu(-24, 1.2), on_lu(24, 1.2), on_lu(24, 2.8),
             on_lu(-24, 2.8)], w=0.25, close=True)
    for u in (-22, 22):
        bx, by = on_lu(u, 2)
        cv.circle(bx, by, 4.2, w=0.3)
        cv.poly(hex_pts(bx, by, 3.4, rot_deg=-33 + 30), w=0.35, close=True,
                fill="white")
    # пробка-отдушина: стержень и накатная головка
    stem = [on_lu(10, 4), on_lu(18, 4), on_lu(18, 12), on_lu(10, 12)]
    cv.poly(stem, w=0.45, close=True, fill="white")
    nut = [on_lu(8, 8), on_lu(20, 8), on_lu(20, 12), on_lu(8, 12)]
    cv.poly(nut, w=0.4, close=True, fill="white")
    for vv in (5.5, 7.0):
        x1, y1 = on_lu(10, vv)
        x2, y2 = on_lu(18, vv)
        cv.line(x1, y1, x2, y2, w=0.25)
    cap = [on_lu(6, 12), on_lu(22, 12), on_lu(22, 18), on_lu(6, 18)]
    cv.poly(cap, w=0.5, close=True, fill="white")
    for u in (10, 14, 18):
        x1, y1 = on_lu(u, 12)
        x2, y2 = on_lu(u, 18)
        cv.line(x1, y1, x2, y2, w=0.3)
    plug_xy = on_lu(14, 18)

    # --- местный вырез: масляная ванна и маслоуказатель (щуп) ---
    brk = [(MX(-94), MY(-16)), (MX(-80), MY(-27)), (MX(-68), MY(-44)),
           (MX(-57), MY(-63)), (MX(-49), MY(-80)), (MX(-43), MY(-89))]
    cv.poly(brk, w=0.4, close=False)
    # внутренняя полость внизу слева
    cv.line(MX(-82), MY(-24), MX(-82), MY(-81), w=0.35)
    cv.line(MX(-82), MY(-81), MX(-44), MY(-81), w=0.35)
    # уровень масла: колесо погружено на 10 мм (от вершины da2=-69 до -59);
    # поверхность волнистая, ниже — редкая штриховка масляной ванны
    oil_pts = [(MX(-82 + i * 2.2), MY(-59 + 0.7 * math.sin(i * 1.7)))
               for i in range(11)]
    cv.poly(oil_pts, w=0.35, close=False)
    for (ox1, oy1, ox2, oy2) in [(-80, -63, -72, -70), (-74, -62, -66, -69),
                                 (-68, -64, -61, -71), (-78, -72, -70, -79),
                                 (-70, -73, -63, -79)]:
        cv.line(MX(ox1), MY(oy1), MX(ox2), MY(oy2), w=0.22)
    # щуп маслоуказателя (вход в левую стенку на y=-48)
    cv.line(MX(-101), MY(-46), MX(-62), MY(-76), w=0.8)
    for tt in (0.58, 0.78):  # риски уровня на стержне
        px_, py_ = -101 + 39 * tt, -46 - 30 * tt
        cv.line(MX(px_ - 1.8), MY(py_ - 2.4), MX(px_ + 1.8), MY(py_ + 2.4),
                w=0.35)
    cap_x, cap_y = MX(-104), MY(-48)
    cv.poly([(cap_x - 6, cap_y - 5), (cap_x + 5, cap_y - 7),
             (cap_x + 7, cap_y + 3), (cap_x - 4, cap_y + 5)],
            w=0.5, close=True, fill="white")
    for (kx1, ky1, kx2, ky2) in [(-4, -4, -2, 4), (-1, -5.5, 1, 3.5),
                                (2, -6, 4, 2.5)]:
        cv.line(cap_x + kx1, cap_y + ky1, cap_x + kx2, cap_y + ky2, w=0.25)
    dip_xy = (MX(-104), MY(-48))

    # --- сливная пробка на передней стенке внизу справа ---
    cv.circle(MX(128), MY(-78), 17, w=0.35)   # прилив (бобышка)
    cv.circle(MX(128), MY(-78), 14, w=0.4)
    cv.circle(MX(128), MY(-78), 11.5, w=0.3)  # шайба пробки
    cv.poly(hex_pts(MX(128), MY(-78), 10, rot_deg=15), w=0.45,
            close=True, fill="white")
    cv.circle(MX(128), MY(-78), 5, w=0.35)
    drain_xy = (MX(128), MY(-78))

    # --- размеры главного вида ---
    # общий размер фланца разъёма — 300 (сверху)
    dim_h(cv, MX(-118), MX(182), 24, "300", MY(11), MY(11))
    # цепочка по лапам: 25 | 222 | 25 (отверстия ⌀18)
    chain_h(cv, [MX(-104), MX(-79), MX(143), MX(168)],
            ["25", "222", "25"], 253, MY(-108))
    # цепочка: край лапы — ось колеса — ось шестерни — край: 104 | 99 | 69
    chain_h(cv, [MX(-104), MX(0), MX(99), MX(168)],
            ["104", "99", "69"], 266, MY(-108))

    # --- выноски главного вида ---
    # 1 маслоуказатель
    balloon(cv, 1, dip_xy[0], dip_xy[1], 46, 238, side="l")
    # 2 пробка маслоналивного отверстия
    balloon(cv, 2, plug_xy[0], plug_xy[1], 322, 48, side="r")
    # 30 люк смотровой
    balloon(cv, 30, *on_lu(-20, 2), 188, 40, side="r")
    # 8 корпус (нижняя часть справа)
    balloon(cv, 8, MX(146), MY(-52), 348, 202, side="r")
    # 9 крышка корпуса (верхняя часть справа у фланца)
    balloon(cv, 9, MX(168), MY(4), 348, 88, side="r")
    # 10 пробка сливного отверстия
    balloon(cv, 10, drain_xy[0], drain_xy[1], 338, 262, side="r")
    # 17/18/19 болт+гайка+шайба крышки подшипника (верхний болт тихоходной)
    balloon(cv, 17, SX, SY - 51, 84, 42, side="r", stack=3)
    # 20/21/22 болт+гайка+шайба фланца разъёма (левый болт)
    balloon(cv, 20, MX(-103), MY(16), 46, 152, side="l", stack=3)
    # 23 штифт установочный
    balloon(cv, 23, MX(-84), MY(6), 46, 198, side="l")
    # диаметры фланцев крышек подшипников
    def cover_label(txt, tx, ty, px, py):
        wt = cv.text_w(txt, 5)
        x_end = tx + wt + 1.5 if px > tx else tx - 1.5
        cv.rect(tx - 1.5, ty - 4.6, tx + wt + 1.5, ty + 1.8, w=0.1,
                fill="white", stroke=False)
        cv.text(txt, tx, ty, size=5)
        leader(cv, px, py, [(x_end, ty - 1.5)], w=0.25)
    cover_label("⌀122", 36, 98,
                SX + 61 * math.cos(math.radians(140)),
                SY - 61 * math.sin(math.radians(140)))
    cover_label("⌀106", 330, 182,
                FX + 53 * math.cos(math.radians(-52)),
                SY - 53 * math.sin(math.radians(-52)))
    # подпись делительной окружности колеса
    cv.text("⌀134", 52, 64, size=5)
    cv.line(52, 66, 80, 66, w=0.3)
    leader(cv, MX(-47), MY(47), [(80, 66)])

# CHUNK3-MARKER

# ----------------------------------------------------------------------------
# ВИД СЛЕВА (справа от главного вида). Модель: z — вдоль валов
# (направление к зрителю главного вида — вправо на листе), y — вверх.
# Тихоходный вал выходит к зрителю (+z, вправо), быстроходный — назад
# (-z, влево).
# ----------------------------------------------------------------------------

def draw_side(cv):
    SX = lambda z: 500 + z
    SY = lambda y: 133 - y

    # центральная линия валов
    cv.line(SX(-152), SY(0), SX(172), SY(0), w=0.3, dash=DASH_CENTER)

    # --- фундаментный фланец 240 мм, отверстия 4x⌀18 (z=±95) ---
    cv.rect(SX(-120), SY(-89), SX(120), SY(-108), w=0.6, fill="white")
    for hz in (-95, 95):
        cv.rect(SX(hz - 9), SY(-89), SX(hz + 9), SY(-108), w=0.35,
                fill="white")
    # местные разрезы у отверстий (штриховка рядом с отверстием)
    for seg in [(-112, -104), (-86, -78), (78, 86), (104, 112)]:
        cv.hatch(rect_poly(SX(seg[0]), SY(-89), SX(seg[1]), SY(-108)),
                 spacing=2.6, angle=45, w=0.22)
    # видимые кромки отверстий (передняя/задняя пары совпадают в проекции)
    for hz in (-95, 95):
        cv.line(SX(hz - 9), SY(-89), SX(hz - 9), SY(-108), w=0.35)
        cv.line(SX(hz + 9), SY(-89), SX(hz + 9), SY(-108), w=0.35)

    # --- нижняя часть корпуса ---
    lower = [(SX(-100), SY(-89)), (SX(-84), SY(-20)), (SX(-84), SY(11)),
             (SX(84), SY(11)), (SX(84), SY(-20)), (SX(100), SY(-89))]
    cv.poly(lower, w=0.6, close=True, fill="white")

    # --- крышка корпуса (верх) ---
    upper = [(SX(-84), SY(11)), (SX(-84), SY(40)), (SX(-60), SY(88)),
             (SX(-50), SY(92)), (SX(50), SY(92)), (SX(60), SY(88)),
             (SX(84), SY(40)), (SX(84), SY(11))]
    cv.poly(upper, w=0.6, close=True, fill="white")

    # --- приливы подшипников и крышки (сначала дальние — быстроходные,
    #     затем ближние — тихоходные; перекрытия по x в этой проекции нет
    #     в направлении z, полосы идут уступами) ---
    # быстроходный вал, задняя (+выход) крышка с манжетой: z -96.5..-84.5
    cv.rect(SX(-96.5), SY(-53), SX(-84.5), SY(53), w=0.5, fill="white")
    # быстроходный вал, передняя глухая крышка: z 84.5..96.5
    cv.rect(SX(84.5), SY(-53), SX(96.5), SY(53), w=0.5, fill="white")
    # тихоходный вал, задняя глухая крышка: прилив z -96.5..-84, крышка -108.5..-96.5
    cv.rect(SX(-96.5), SY(-65), SX(-84), SY(65), w=0.45, fill="white")
    cv.rect(SX(-108.5), SY(-61), SX(-96.5), SY(61), w=0.5, fill="white")
    # тихоходный вал, передняя проходная крышка: прилив 84..96.5, крышка 96.5..108.5
    cv.rect(SX(84), SY(-65), SX(96.5), SY(65), w=0.45, fill="white")
    cv.rect(SX(96.5), SY(-61), SX(108.5), SY(61), w=0.5, fill="white")

    # болты крышек (головки на наружных торцах, видны по своим y)
    def cover_bolts_side(z_face, direction, ys, half=8):
        for yc in ys:
            z2 = z_face + direction * 8
            cv.rect(SX(min(z_face, z2)), SY(yc + half), SX(max(z_face, z2)),
                    SY(yc - half), w=0.35, fill="white")
            zw = z_face + direction * 2.2
            cv.rect(SX(min(z_face, zw)), SY(yc + half + 1.5),
                    SX(max(z_face, zw)), SY(yc - half - 1.5), w=0.3,
                    fill="white")
    # тихоходные крышки (болты М12, окружность ⌀102, углы 30..330 -> y=±25.5,±51)
    cover_bolts_side(108.5, +1, (51, -51))
    cover_bolts_side(-108.5, -1, (51, -51))
    # быстроходные крышки (болты М12, окружность ⌀86, углы 15..315 -> y=±41.5)
    cover_bolts_side(-96.5, -1, (41.5, -41.5))
    cover_bolts_side(96.5, +1, (41.5, -41.5))

    # --- фланец разъёма по бокам (z=±110) с болтами М10 ---
    cv.rect(SX(-110), SY(11), SX(110), SY(-11), w=0.5, fill="white")
    for bz in (-95, 95):
        cv.rect(SX(bz - 8), SY(20), SX(bz + 8), SY(11), w=0.35, fill="white")
        cv.rect(SX(bz - 10), SY(13.5), SX(bz + 10), SY(11), w=0.3,
                fill="white")
        cv.rect(SX(bz - 8), SY(-20), SX(bz + 8), SY(-11), w=0.35,
                fill="white")
        cv.rect(SX(bz - 10), SY(-11), SX(bz + 10), SY(-13.5), w=0.3,
                fill="white")

    # --- выходные концы валов ---
    # быстроходный ⌀25 влево: z -96.5..-141.5, шпонка 8x7x40 сверху
    cv.rect(SX(-141.5), SY(-12.5), SX(-96.5), SY(12.5), w=0.5, fill="white")
    cv.line(SX(-141.5), SY(12.5), SX(-141.5), SY(9), w=0.4)   # фаска
    cv.line(SX(-141.5), SY(-12.5), SX(-141.5), SY(-9), w=0.4)
    cv.rect(SX(-141.5), SY(15.2), SX(-101.5), SY(12.5), w=0.4, fill="white")
    # тихоходный ⌀32 вправо: z 108.5..158.5, шпонка 10x8x45 сверху
    cv.rect(SX(108.5), SY(-16), SX(158.5), SY(16), w=0.5, fill="white")
    cv.line(SX(158.5), SY(16), SX(158.5), SY(12), w=0.4)
    cv.line(SX(158.5), SY(-16), SX(158.5), SY(-12), w=0.4)
    cv.rect(SX(113.5), SY(19), SX(158.5), SY(16), w=0.4, fill="white")

    # --- маслоуказатель на торцевой стенке: головка щупа (шестигранник) ---
    cv.poly(hex_pts(SX(0), SY(-42), 10, rot_deg=30), w=0.45, close=True,
            fill="white")
    cv.circle(SX(0), SY(-42), 6.5, w=0.4, fill="white")
    # уровень масла в смотровом стекле
    cv.line(SX(-6.2), SY(-40), SX(6.2), SY(-40), w=0.3)
    cv.line(SX(-4), SY(-41.5), SX(-2), SY(-42.8), w=0.25)
    cv.line(SX(1), SY(-41.8), SX(3.2), SY(-43), w=0.25)

    # --- размеры вида слева ---
    # общая высота 200 (справа)
    dim_v(cv, SX(190), SY(92), SY(-108), "200", SX(60), SX(60))
    # общая длина с выходными концами 300 (снизу)
    dim_h(cv, SX(-141.5), SX(158.5), 266, "300", SY(-108), SY(-108))
    # ширина по лапам: 25 | 190 | 25
    chain_h(cv, [SX(-120), SX(-95), SX(95), SX(120)],
            ["25", "190", "25"], 251, SY(-108))
    # ширина между торцами крышек 205 (сверху)
    dim_h(cv, SX(-108.5), SX(108.5), 30, "205", SY(65), SY(65))
    # вылеты выходных концов: быстроходный 45, тихоходный 50
    dim_h(cv, SX(-141.5), SX(-96.5), SY(-30), "45", SY(-12.5), SY(-12.5))
    dim_h(cv, SX(108.5), SX(158.5), SY(-30), "50", SY(-16), SY(-16))

    # --- выноски вида слева ---
    # 24/25/26 фундаментные болты (отверстие слева внизу)
    balloon(cv, 24, SX(-98), SY(-95), 334, 206, side="l", stack=3)
    cv.text("4 отв. ⌀18", 340, 240, size=5)
    cv.line(340, 242, 386, 242, w=0.3)
    leader(cv, SX(-95), SY(-98), [(386, 242)])
    # 27 шпонка быстроходного вала
    balloon(cv, 27, SX(-122), SY(15.2), 312, 86, side="l")
    # 28 шпонка тихоходного вала
    balloon(cv, 28, SX(136), SY(19), 668, 86, side="r")

# CHUNK4-MARKER

# ----------------------------------------------------------------------------
# РАЗРЕЗ ПО ОСЯМ ВАЛОВ (под главным видом).
# Модель: x — межосевое направление (влево колесо, вправо шестерня),
# z — вдоль валов: +z (к зрителю главного вида) — вниз на листе,
# тихоходный вал выходит вниз, быстроходный — вверх. aw = 99.
# Валы в продольном разрезе не штрихуются (ГОСТ), подшипники показаны
# условно без штриховки, колесо и крышки штрихуются.
# ----------------------------------------------------------------------------

def _bearing(cv, CX, CY, xc, z_in, z_out, d, D, ball_r, pitch_r):
    """Условное изображение шарикового подшипника в разрезе с фасками
    на кольцах.
    xc — ось вала (модель x), z_in/z_out — торцы подшипника (модель z)."""
    zc = (z_in + z_out) / 2
    za, zb = min(z_in, z_out), max(z_in, z_out)
    rin1, rin2 = d / 2, d / 2 + (D - d) * 0.28
    rout1, rout2 = D / 2 - (D - d) * 0.28, D / 2

    def chamfered(x1, x2, z1, z2, c):
        pts = [(x1, z1 + c), (x1, z2 - c), (x1 + c, z2), (x2 - c, z2),
               (x2, z2 - c), (x2, z1 + c), (x2 - c, z1), (x1 + c, z1)]
        return [(CX(x), CY(z)) for x, z in pts]

    for sgn in (-1, 1):
        # внутреннее и наружное кольца с фасками по углам
        cv.poly(chamfered(xc + sgn * rin1, xc + sgn * rin2,
                          za + 0.8, zb - 0.8, 1.6), w=0.4, close=True,
                fill="white")
        cv.poly(chamfered(xc + sgn * rout1, xc + sgn * rout2,
                          za + 1.6, zb - 1.6, 1.6), w=0.4, close=True,
                fill="white")
        # шарик
        cv.circle(CX(xc + sgn * pitch_r), CY(zc), ball_r, w=0.4,
                  fill="white")

def draw_section(cv):
    CX = lambda x: 155 + x
    CY = lambda z: 417 + z

    # --- корпус и крышка: рама в разрезе ---
    outer = rounded_rect_poly(CX(-118), CY(-110), CX(182), CY(110), 10)
    cavity = rounded_rect_poly(CX(-82), CY(-68.5), CX(143), CY(68.5), 8)
    # гнёзда подшипников
    bore_s_p = rect_poly(CX(-45), CY(68.5), CX(45), CY(96.5))
    bore_s_m = rect_poly(CX(-45), CY(-96.5), CX(45), CY(-68.5))
    bore_f_p = rect_poly(CX(99 - 36), CY(60.5), CX(99 + 36), CY(84.5))
    bore_f_m = rect_poly(CX(99 - 36), CY(-84.5), CX(99 + 36), CY(-60.5))
    # крышки подшипников (вычитаем из корпуса, штрихуем отдельно)
    # тихоходная проходная (+z): пластина x±61, z96.5..108.5, отверстие ⌀52
    cov_s_p = rect_poly(CX(-61), CY(96.5), CX(61), CY(108.5)).difference(
        rect_poly(CX(-26), CY(96.5), CX(26), CY(108.5)))
    # тихоходная глухая (-z): пластина с карманом x±24, z-96.5..-102
    cov_s_m = rect_poly(CX(-61), CY(-108.5), CX(61), CY(-96.5)).difference(
        rect_poly(CX(-24), CY(-102), CX(24), CY(-96.5)))
    # быстроходная проходная (-z): пластина 99±53, z-96.5..-84.5, отв. ⌀47
    cov_f_m = rect_poly(CX(46), CY(-96.5), CX(152), CY(-84.5)).difference(
        rect_poly(CX(99 - 23.5), CY(-96.5), CX(99 + 23.5), CY(-84.5)))
    # быстроходная глухая (+z): пластина с карманом x99±20, z84.5..90
    cov_f_p = rect_poly(CX(46), CY(84.5), CX(152), CY(96.5)).difference(
        rect_poly(CX(99 - 20), CY(84.5), CX(99 + 20), CY(90)))
    # отверстия болтов фланца разъёма и штифтов в раме
    holes = []
    for hx, hz, hr in [(-103, 95, 5), (-103, -95, 5), (167, 95, 5),
                       (167, -95, 5), (-84, 95, 4), (-84, -95, 4),
                       (140, 95, 4), (140, -95, 4)]:
        holes.append(circle_poly(CX(hx), CY(hz), hr, res=24))
    frame = outer.difference(cavity)
    for b in (bore_s_p, bore_s_m, bore_f_p, bore_f_m):
        frame = frame.difference(b)
    # отверстия и карманы крышек — пустоты, а не материал корпуса
    for void in (rect_poly(CX(-26), CY(96.5), CX(26), CY(108.5)),
                 rect_poly(CX(-24), CY(-102), CX(24), CY(-96.5)),
                 rect_poly(CX(99 - 23.5), CY(-96.5), CX(99 + 23.5), CY(-84.5)),
                 rect_poly(CX(99 - 20), CY(84.5), CX(99 + 20), CY(90))):
        frame = frame.difference(void)
    for c in (cov_s_p, cov_s_m, cov_f_m, cov_f_p):
        frame = frame.difference(c.buffer(-0.01) if c.geom_type == "Polygon" else c)
    for hgeo in holes:
        frame = frame.difference(hgeo)
    # приливы гнёзд быстроходного подшипника, выступающие в полость
    for sgn in (1, -1):
        boss = rect_poly(CX(99 - 43), CY(60.5 * sgn if sgn > 0 else -84.5),
                         CX(99 + 43), CY(84.5) if sgn > 0 else CY(-60.5))
        boss = boss.difference(rect_poly(
            CX(99 - 36), CY(60.5) if sgn > 0 else CY(-84.5),
            CX(99 + 36), CY(84.5) if sgn > 0 else CY(-60.5)))
        frame = frame.union(boss)
    # контур рамы
    def draw_shapely_outline(poly, w=0.6):
        geoms = poly.geoms if poly.geom_type == "MultiPolygon" else [poly]
        for g in geoms:
            cv.poly(list(g.exterior.coords), w=w, close=True)
            for interior in g.interiors:
                cv.poly(list(interior.coords), w=w, close=True)
    draw_shapely_outline(frame, w=0.55)
    cv.hatch(frame, spacing=4.2, angle=45, w=0.22)
    # крышки подшипников — штриховка в другую сторону
    for cgeo in (cov_s_p, cov_s_m, cov_f_m, cov_f_p):
        draw_shapely_outline(cgeo, w=0.45)
        cv.hatch(cgeo, spacing=4.2, angle=-45, w=0.22)
    # фаски у входов гнёзд подшипников
    for (bx_, bz_) in [(45, 68.5), (-45, 68.5), (45, -68.5), (-45, -68.5)]:
        sgnz = 1 if bz_ > 0 else -1
        cv.line(CX(bx_), CY(bz_ + sgnz * 3),
                CX(bx_ + (3 if bx_ > 0 else -3)), CY(bz_), w=0.35)
    for (bx_, bz_) in [(99 + 36, 60.5), (99 - 36, 60.5),
                       (99 + 36, -60.5), (99 - 36, -60.5)]:
        sgnz = 1 if bz_ > 0 else -1
        off = 3 if bx_ > 99 else -3
        cv.line(CX(bx_), CY(bz_ + sgnz * 3), CX(bx_ + off), CY(bz_), w=0.35)
    # отверстия болтов/штифтов в раме
    for hx, hz, hr in [(-103, 95, 5), (-103, -95, 5), (167, 95, 5),
                       (167, -95, 5), (-84, 95, 4), (-84, -95, 4),
                       (140, 95, 4), (140, -95, 4)]:
        cv.circle(CX(hx), CY(hz), hr, w=0.4)
        cv.line(CX(hx - hr - 3), CY(hz), CX(hx + hr + 3), CY(hz), w=0.2,
                dash=DASH_CENTER)
        cv.line(CX(hx), CY(hz - hr - 3), CX(hx), CY(hz + hr + 3), w=0.2,
                dash=DASH_CENTER)

    # --- валы (не штрихуются) ---
    # тихоходный: контур по ступеням ⌀32/⌀36/⌀40/⌀45
    slow_shaft = [
        (-16, -98), (-16, -91.5), (-20, -91.5), (-20, -68.5), (-22.5, -68.5),
        (-22.5, 68.5), (-20, 68.5), (-20, 91.5), (-18, 91.5), (-18, 108.5),
        (-16, 108.5), (-16, 152), (-14.5, 153.5), (14.5, 153.5), (16, 152),
        (16, 108.5), (18, 108.5), (18, 91.5), (20, 91.5), (20, 68.5),
        (22.5, 68.5), (22.5, -68.5), (20, -68.5), (20, -91.5), (16, -91.5),
        (16, -98),
    ]
    cv.poly([(CX(x), CY(z)) for x, z in slow_shaft], w=0.55, close=True,
            fill="white")
    # быстроходный вал-шестерня: ⌀25/⌀28/⌀30/⌀34 + шестерня ⌀68 (z±37.5)
    fast_shaft = [
        (99 - 12.5, -141.5), (99 - 12.5, -96.5), (99 - 14, -96.5),
        (99 - 14, -79.5), (99 - 15, -79.5), (99 - 15, -60.5),
        (99 - 17, -60.5), (99 - 17, -37.5), (99 - 34, -37.5),
        (99 - 34, 37.5), (99 - 17, 37.5), (99 - 17, 60.5),
        (99 - 15, 60.5), (99 - 15, 79.5), (99 - 12.5, 79.5),
        (99 - 12.5, 88), (99 + 12.5, 88), (99 + 12.5, 79.5),
        (99 + 15, 79.5), (99 + 15, 60.5), (99 + 17, 60.5),
        (99 + 17, 37.5), (99 + 34, 37.5), (99 + 34, -37.5),
        (99 + 17, -37.5), (99 + 17, -60.5), (99 + 15, -60.5),
        (99 + 15, -79.5), (99 + 14, -79.5), (99 + 14, -96.5),
        (99 + 12.5, -96.5), (99 + 12.5, -140), (99 + 11, -141.5),
        (99 - 11, -141.5), (99 - 12.5, -140),
    ]
    cv.poly([(CX(x), CY(z)) for x, z in fast_shaft], w=0.55, close=True,
            fill="white")
    # центровые отверстия на торцах валов
    cv.poly([(CX(-2.6), CY(153.5)), (CX(2.6), CY(153.5)), (CX(0), CY(146))],
            w=0.3, close=True)
    cv.poly([(CX(99 - 2.6), CY(-141.5)), (CX(99 + 2.6), CY(-141.5)),
             (CX(99), CY(-134))], w=0.3, close=True)
    # линия впадин шестерни ⌀59 и признак зубьев у венца
    for sgn in (-1, 1):
        cv.line(CX(99 + sgn * 29.5), CY(-37.5), CX(99 + sgn * 29.5),
                CY(37.5), w=0.35)
    for i, zz in enumerate((-30, -18, -6, 6, 18, 30)):
        cv.line(CX(99 + 29.5), CY(zz), CX(99 + 34), CY(zz + 9), w=0.3)
        cv.line(CX(99 - 34), CY(zz + 9), CX(99 - 29.5), CY(zz), w=0.3)

    # --- колесо зубчатое (штрихуется) ---
    def wheel_half(sgn):
        return [(sgn * 69, -35), (sgn * 56, -35), (sgn * 56, -10),
                (sgn * 39, -10), (sgn * 39, -35), (sgn * 22.5, -35),
                (sgn * 22.5, 35), (sgn * 39, 35), (sgn * 39, 10),
                (sgn * 56, 10), (sgn * 56, 35), (sgn * 69, 35)]
    for sgn in (-1, 1):
        wp = Polygon([(CX(x), CY(z)) for x, z in wheel_half(sgn)])
        cv.poly(list(wp.exterior.coords), w=0.55, close=True, fill="white")
        cv.hatch(wp, spacing=4.2, angle=-45, w=0.22)
    for sgn in (-1, 1):
        cv.line(CX(sgn * 64.5), CY(-35), CX(sgn * 64.5), CY(35), w=0.35)
    # риски зубьев у торцов венца колеса и фаски на углах обода
    for sgn in (-1, 1):
        for zz in (-28, -19, -10, -1, 8, 17, 26):
            cv.line(CX(sgn * 64.5), CY(zz), CX(sgn * 69), CY(zz + 4.5), w=0.3)
        for zend in (-35, 35):
            cv.line(CX(sgn * 69), CY(zend - (2.5 if zend > 0 else -2.5)),
                    CX(sgn * 66.5), CY(zend), w=0.3)
    # фаски на углах венца шестерни
    for sgn in (-1, 1):
        for zend in (-37.5, 37.5):
            cv.line(CX(99 + sgn * 34),
                    CY(zend - (2.5 if zend > 0 else -2.5)),
                    CX(99 + sgn * 31.5), CY(zend), w=0.3)
    # делительные линии колеса ⌀134 / шестерни ⌀64
    for sgn in (-1, 1):
        cv.line(CX(sgn * 67), CY(-41), CX(sgn * 67), CY(41), w=0.3,
                dash=DASH_CENTER)
    cv.line(CX(99 - 32), CY(-42), CX(99 - 32), CY(42), w=0.3, dash=DASH_CENTER)
    cv.line(CX(99 + 32), CY(-42), CX(99 + 32), CY(42), w=0.3, dash=DASH_CENTER)

    # --- манжеты: стальной каркас, резиновая кромка, браслетная пружина ---
    def seal(xs, xo, z_lo, z_hi, oil_low):
        out = 1 if xo > xs else -1
        zo = z_lo if oil_low else z_hi        # сторона масла (к полости)
        zi = z_hi if oil_low else z_lo        # наружная сторона
        span = zi - zo
        wdt = abs(xo - xs)
        # стальной каркас (наружная часть)
        cv.rect(CX(xs + out * wdt * 0.55), CY(zo + span * 0.22),
                CX(xo), CY(zi - span * 0.05), w=0.35, fill="white")
        # резиновая кромка: клин от вала (масляная сторона) к каркасу
        lip = [(xs, zo + span * 0.08),
               (xs + out * 1.2, zo + span * 0.42),
               (xo - out * 0.8, zo + span * 0.72),
               (xo - out * 0.8, zi - span * 0.08),
               (xs + out * wdt * 0.35, zi - span * 0.30),
               (xs, zo + span * 0.38)]
        cv.poly([(CX(x), CY(z)) for x, z in lip], w=0.35, close=True,
                fill="black")
        # браслетная пружина — кружок на тыльной стороне кромки
        cv.circle(CX(xs + out * wdt * 0.42), CY(zo + span * 0.66), 1.4,
                  w=0.3, fill="white")
    seal(-18, -26, 98.5, 108.5, True)      # тихоходная, сторона +z
    seal(18, 26, 98.5, 108.5, True)
    seal(99 - 14, 99 - 23.5, -96.5, -86.5, False)   # быстроходная, сторона -z
    seal(99 + 14, 99 + 23.5, -96.5, -86.5, False)

    # --- подшипники 308 и 306 (условно, без штриховки) ---
    _bearing(cv, CX, CY, 0, 68.5, 91.5, 40, 90, 7.0, 32.5)
    _bearing(cv, CX, CY, 0, -91.5, -68.5, 40, 90, 7.0, 32.5)
    _bearing(cv, CX, CY, 99, 60.5, 79.5, 30, 72, 5.8, 25.5)
    _bearing(cv, CX, CY, 99, -79.5, -60.5, 30, 72, 5.8, 25.5)

    # болты крышек подшипников в плоскости разреза (М12): головка, шайба,
    # стержень с резьбой — крайние болты окружностей ⌀102 и ⌀86
    def cover_bolt(xb, z_face, z_dir):
        # шайба
        cv.rect(CX(xb - 11), CY(z_face), CX(xb + 11),
                CY(z_face + z_dir * 2.0), w=0.3, fill="white")
        # головка М12 (s=19, k=7.5)
        cv.rect(CX(xb - 9.5), CY(z_face + z_dir * 2.0), CX(xb + 9.5),
                CY(z_face + z_dir * 9.5), w=0.4, fill="white")
        # стержень сквозь крышку в корпус
        cv.rect(CX(xb - 6), CY(z_face + z_dir * 2.0), CX(xb + 6),
                CY(z_face - z_dir * 20), w=0.35, fill="white")
        # резьба: тонкие линии внутреннего диаметра
        for sx in (-5.1, 5.1):
            cv.line(CX(xb + sx), CY(z_face - z_dir * 2),
                    CX(xb + sx), CY(z_face - z_dir * 19), w=0.2)
    cover_bolt(-51, 108.5, 1)    # тихоходная проходная крышка
    cover_bolt(51, 108.5, 1)
    cover_bolt(-51, -108.5, -1)  # тихоходная глухая крышка
    cover_bolt(51, -108.5, -1)
    cover_bolt(99 - 43, -96.5, -1)  # быстроходная проходная крышка
    cover_bolt(99 + 43, -96.5, -1)
    cover_bolt(99 - 43, 96.5, 1)    # быстроходная глухая крышка
    cover_bolt(99 + 43, 96.5, 1)

    # шпоночные пазы: на выходных концах — открытые к торцу, с полукруглым
    # дном; у колеса — шпонка с торцевыми линиями и паз ступицы
    def slot_open(cx_model, z_tip, z_center, half_w):
        """Паз от торца z_tip до полукруглого дна с центром в z_center."""
        inward = 1 if z_center > z_tip else -1
        pts = [(CX(cx_model - half_w), CY(z_tip)),
               (CX(cx_model - half_w), CY(z_center))]
        for k in range(1, 8):
            if inward > 0:
                a = math.radians(180 - k * 180 / 8)
            else:
                a = math.radians(180 + k * 180 / 8)
            pts.append((CX(cx_model + half_w * math.cos(a)),
                        CY(z_center + half_w * math.sin(a))))
        pts.append((CX(cx_model + half_w), CY(z_center)))
        pts.append((CX(cx_model + half_w), CY(z_tip)))
        cv.poly(pts, w=0.35, close=False)
    slot_open(0, 151, 113.5, 5)      # тихоходный выход ⌀32, шпонка 10x8x45
    slot_open(99, -139, -104, 4)     # быстроходный выход ⌀25, шпонка 8x7x40
    # шпонка колеса 14x9x50 и паз ступицы (линии паза до торцов ступицы)
    cv.rect(CX(-7), CY(-25), CX(7), CY(25), w=0.35, fill="white")
    for sx in (-7, 7):
        cv.line(CX(sx), CY(-35), CX(sx), CY(-25), w=0.3)
        cv.line(CX(sx), CY(25), CX(sx), CY(35), w=0.3)

    # --- осевые линии ---
    cv.line(CX(0), CY(-118), CX(0), CY(168), w=0.3, dash=DASH_CENTER)
    cv.line(CX(99), CY(-152), CX(99), CY(108), w=0.3, dash=DASH_CENTER)

    # --- размеры разреза ---
    # расстояние между подшипниками тихоходного вала 160 (справа)
    cv.rect(337.5, CY(0) - 7, 346, CY(0) + 7, w=0.1, fill="white", stroke=False)
    dim_v(cv, 345, CY(-80), CY(80), "160", CX(45), CX(45))
    # расстояние между подшипниками быстроходного вала 140
    cv.rect(354.5, CY(0) - 7, 363, CY(0) + 7, w=0.1, fill="white", stroke=False)
    dim_v(cv, 362, CY(-70), CY(70), "140", CX(135), CX(135))
    # ширина шестерни b1 = 75 (у венца справа, внутри разреза)
    cv.line(CX(133), CY(-37.5), 312, CY(-37.5), w=0.22)
    cv.line(CX(133), CY(37.5), 312, CY(37.5), w=0.22)
    cv.line(310, CY(-37.5), 310, CY(37.5), w=0.3)
    cv.arrow(310, CY(-37.5), 90)
    cv.arrow(310, CY(37.5), 270)
    cv.rect(300.5, CY(0) - 5, 311, CY(0) + 5, w=0.1, fill="white", stroke=False)
    cv.text("75", 305.5, CY(0), size=5, align="center", rot=90)
    # ширина колеса b2 = 70 (слева от колеса)
    cv.line(CX(-69), CY(-35), 78, CY(-35), w=0.22)
    cv.line(CX(-69), CY(35), 78, CY(35), w=0.22)
    cv.line(80, CY(-35), 80, CY(35), w=0.3)
    cv.arrow(80, CY(-35), 90)
    cv.arrow(80, CY(35), 270)
    cv.rect(70, CY(0) - 5, 81, CY(0) + 5, w=0.1, fill="white", stroke=False)
    cv.text("70", 75.5, CY(0), size=5, align="center", rot=90)
    # ширина корпуса по z (220) — слева
    dim_v(cv, 29, CY(-110), CY(110), "220", CX(-118), CX(-118))

    # --- посадки и диаметры (подписи с выносками) ---
    def fit_label(txt, tx, ty, px, py):
        wtxt = cv.text_w(txt, 4.6)
        cv.rect(tx - 1.5, ty - 4.4, tx + wtxt + 1.5, ty + 1.6, w=0.1,
                fill="white", stroke=False)
        cv.text(txt, tx, ty, size=4.6)
        leader(cv, px, py, [(tx + wtxt + 1.5, ty - 1.4)], w=0.25)
    fit_label("⌀25", 292, 288, CX(99 + 8), CY(-128))
    fit_label("⌀28d9", 296, 322, CX(99 + 14), CY(-88))
    fit_label("⌀30k6", 302, 356, CX(99 + 22), CY(-70))
    fit_label("⌀72", 306, 382, CX(99 + 36), CY(-62))
    fit_label("⌀40k6", 196, 506, CX(24), CY(80))
    fit_label("⌀90", 216, 472, CX(45), CY(72))
    fit_label("⌀36d9", 196, 540, CX(18), CY(102))
    fit_label("⌀32", 196, 568, CX(16), CY(132))
    fit_label("⌀45H7/p6", 84, 434, CX(-22), CY(18))

    # --- выноски разреза ---
    # правая колонка
    balloon(cv, 13, CX(130), CY(-92), 382, 308, side="r")   # крышка 306 проходная
    balloon(cv, 16, CX(99 - 19), CY(-92), 382, 331, side="r")  # манжета 28
    balloon(cv, 6, CX(118), CY(-70), 382, 354, side="r")     # подшипник 306
    balloon(cv, 5, CX(120), CY(-14), 382, 398, side="r")    # вал-шестерня
    balloon(cv, 4, CX(52), CY(24), 382, 438, side="r")      # колесо
    balloon(cv, 3, CX(20), CY(52), 382, 472, side="r")      # вал тихоходный
    balloon(cv, 7, CX(34), CY(80), 382, 506, side="r")      # подшипник 308
    balloon(cv, 14, CX(140), CY(90), 382, 536, side="r")    # крышка 306 глухая
    balloon(cv, 11, CX(44), CY(102), 382, 566, side="r")    # крышка 308 с манжетой
    # левая сторона
    balloon(cv, 12, CX(-40), CY(-102), 52, 296, side="l")   # крышка 308 глухая
    leader(cv, CX(-22), CY(104), [(118, 542), (52, 548)])  # манжета 36 (в обход болта)
    cv.line(30, 548, 52, 548, w=0.35)
    cv.text("15", 31.5, 546.6, size=DIM_SIZE)
    # 29 шпонка колеса — полка в полости слева вверху
    balloon(cv, 29, CX(-6), CY(8), 104, 368, side="r")

# CHUNK5-MARKER

# ----------------------------------------------------------------------------
# СПЕЦИФИКАЦИЯ (формат А4, ГОСТ 2.106)
# ----------------------------------------------------------------------------

SPEC_ROWS = [
    ("section", "Детали"),
    ("row", 3, "ТМСМ01.05.03.00", "Вал тихоходный", 1, "Сталь 45"),
    ("row", 4, "ТМСМ01.05.04.00", "Колесо зубчатое", 1, "Сталь 40ХН"),
    ("row", 5, "ТМСМ01.05.05.00", "Вал-шестерня", 1, "Сталь 40ХН"),
    ("row", 8, "ТМСМ01.05.01.00", "Корпус", 1, "СЧ15"),
    ("row", 9, "ТМСМ01.05.02.00", "Крышка корпуса", 1, "СЧ15"),
    ("row", 11, "ТМСМ01.05.06.00", "Крышка подшипника 308 с манжетой", 1, "СЧ15"),
    ("row", 12, "ТМСМ01.05.07.00", "Крышка подшипника 308 глухая", 1, "СЧ15"),
    ("row", 13, "ТМСМ01.05.08.00", "Крышка подшипника 306 с манжетой", 1, "СЧ15"),
    ("row", 14, "ТМСМ01.05.09.00", "Крышка подшипника 306 глухая", 1, "СЧ15"),
    ("row", 30, "ТМСМ01.05.10.00", "Люк смотровой", 1, "СЧ15"),
    ("section", "Стандартные изделия"),
    ("row", 6, "ГОСТ 8338-75", "Подшипник 308", 2, ""),
    ("row", 7, "ГОСТ 8338-75", "Подшипник 306", 2, ""),
    ("row", 15, "ГОСТ 8752-79", "Манжета 1-36x52x10", 1, ""),
    ("row", 16, "ГОСТ 8752-79", "Манжета 1-28x47x10", 1, ""),
    ("row", 17, "ГОСТ 7798-70", "Болт М12x30", 24, ""),
    ("row", 18, "ГОСТ 5915-70", "Гайка М12", 24, ""),
    ("row", 19, "ГОСТ 11371-78", "Шайба 12", 24, ""),
    ("row", 20, "ГОСТ 7798-70", "Болт М10x40", 4, ""),
    ("row", 21, "ГОСТ 5915-70", "Гайка М10", 4, ""),
    ("row", 22, "ГОСТ 11371-78", "Шайба 10", 4, ""),
    ("row", 23, "ГОСТ 3128-70", "Штифт 8x30", 2, ""),
    ("row", 24, "ГОСТ 7798-70", "Болт фундаментный М16x140", 4, ""),
    ("row", 25, "ГОСТ 5915-70", "Гайка М16", 4, ""),
    ("row", 26, "ГОСТ 11371-78", "Шайба 16", 4, ""),
    ("row", 27, "ГОСТ 23360-78", "Шпонка 8x7x40", 1, ""),
    ("row", 28, "ГОСТ 23360-78", "Шпонка 10x8x45", 1, ""),
    ("row", 29, "ГОСТ 23360-78", "Шпонка 14x9x50", 1, ""),
    ("section", "Прочие изделия"),
    ("row", 1, "", "Маслоуказатель", 1, "Покупное"),
    ("row", 2, "", "Пробка маслоналивного отверстия", 1, "Покупное"),
    ("row", 10, "", "Пробка сливного отверстия", 1, "Покупное"),
    ("section", "Материалы"),
    ("row", "", "", "Масло индустриальное И-Г-А-68", "", "3 л"),
]


def draw_spec_table(cv, x0, y0):
    """Таблица спецификации (ГОСТ 2.106, форма 1) шириной 185 мм.
    (x0, y0) — левый верхний угол. Возвращает нижнюю границу таблицы."""
    cols = [x0 + o for o in (0, 6, 10, 19, 61, 141, 150, 185)]
    rh = 6.0
    y = y0
    cv.line(cols[0], y, cols[-1], y, w=0.7)
    heads = ["", "", "Поз", "Обозначение", "Наименование",
             "Кол.", "Примечание"]
    for i, htxt in enumerate(heads):
        if htxt:
            cv.text(htxt, (cols[i] + cols[i + 1]) / 2, y + 5, size=4.2,
                    align="center")
    y += 7
    for item in SPEC_ROWS:
        if item[0] == "section":
            cv.line(cols[0], y + rh, cols[-1], y + rh, w=0.5)
            cv.text(item[1], (cols[0] + cols[-1]) / 2, y + rh - 1.6, size=5,
                    align="center")
            y += rh
            continue
        _, pos, desig, name, qty, note = item
        cv.line(cols[0], y + rh, cols[-1], y + rh, w=0.35)
        base = y + rh - 1.7
        if pos != "":
            cv.text(str(pos), (cols[2] + cols[3]) / 2, base, size=4.6,
                    align="center")
        if desig:
            cv.text(desig, cols[3] + 1.5, base, size=4.3)
        cv.text(name, cols[4] + 1.5, base, size=4.5)
        if qty != "":
            cv.text(str(qty), (cols[5] + cols[6]) / 2, base, size=4.6,
                    align="center")
        if note:
            cv.text(note, cols[6] + 1.5, base, size=4.3)
        y += rh
    for cx in cols:
        cv.line(cx, y0, cx, y, w=0.5 if cx in (cols[0], cols[-1]) else 0.25)
    return y


def draw_spec(cv):
    # рамка А4: слева 20, остальные 5
    cv.rect(20, 5, 205, 292, w=0.7)
    # основная надпись внизу
    draw_title_block(cv, 20, 237, "ТМСМ01.05.00.00", "Редуктор",
                     "Спецификация", "УдГАУ 32155", "")
    draw_spec_table(cv, 20, 14)


# ----------------------------------------------------------------------------
# Сборка
# ----------------------------------------------------------------------------

def build_assembly():
    cv = Canvas(841, 594, title="ТМСМ01.05.00.00 СБ Редуктор. Сборочный чертеж")
    draw_frame(cv, 841, 594)
    draw_main(cv)
    draw_side(cv)
    draw_section(cv)
    draw_tech(cv, 468, 350)
    # спецификация, совмещённая с чертежом (ГОСТ 2.106) — над основной надписью
    spec_h = 7.0 + 6.0 * len(SPEC_ROWS)
    draw_spec_table(cv, 836 - 185, 530 - spec_h)
    draw_title_block(cv, 836 - 185, 589 - 55, DESIGNATION, "Редуктор",
                     "Сборочный чертеж", "УдГАУ 32155", "1:1")
    # подписи под рамкой (как в примере)
    cv.text("Копировал", 540, 592.5, size=4)
    cv.text("Формат А1", 800, 592.5, size=4)
    pdf = os.path.join(OUT_DIR, "ТМСМ01.05.00.00_СБ_Редуктор.pdf")
    svg = os.path.join(OUT_DIR, "ТМСМ01.05.00.00_СБ_Редуктор.svg")
    cv.save(pdf, svg)
    print("written:", pdf)


def build_spec():
    cv = Canvas(210, 297, title="ТМСМ01.05.00.00 Редуктор. Спецификация")
    draw_spec(cv)
    pdf = os.path.join(OUT_DIR, "ТМСМ01.05.00.00_Спецификация.pdf")
    svg = os.path.join(OUT_DIR, "ТМСМ01.05.00.00_Спецификация.svg")
    cv.save(pdf, svg)
    print("written:", pdf)


if __name__ == "__main__":
    build_assembly()
    build_spec()
