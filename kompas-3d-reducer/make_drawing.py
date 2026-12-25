#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор сборочного чертежа редуктора и спецификации
по значениям из КР.МЕХ (Задание 2, вариант 2)
Формат: DXF (открывается в КОМПАС-3D: Файл -> Открыть -> DXF, затем Сохранить как .cdw)
        + PDF/PNG для проверки/печати
Лист 1: Сборочный чертёж, А3, М 1:2, ГОСТ 2.104-68 (основная надпись), ГОСТ 2.109-73
Лист 2: Спецификация, А4, ГОСТ 2.108-68
"""
import ezdxf
from ezdxf.enums import TextEntityAlignment
import math, os

OUT = os.path.dirname(os.path.abspath(__file__))

# ---------- helpers ----------
def setup_doc():
    doc = ezdxf.new("R2010", setup=True)
    doc.units = ezdxf.units.MM
    # layers
    layers = {
        "FRAME": 7, "OUTLINE": 7, "THIN": 8, "CENTER": 1, "HIDDEN": 2,
        "HATCH": 8, "DIM": 3, "TEXT": 7, "BALLOON": 7, "SPEC": 7,
    }
    for name, color in layers.items():
        if name not in doc.layers:
            doc.layers.add(name, color=color)
    # linetypes
    try:
        doc.linetypes.add("CENTER", pattern=[2.5, 0.5, 0.5, 0.5], description="Center")
    except Exception:
        pass
    try:
        doc.linetypes.add("HIDDEN", pattern=[1.0, 0.5], description="Hidden")
    except Exception:
        pass
    # text style - isocpeur-like; KOMPAS substitutes its own font on import
    if "GOST" not in doc.styles:
        doc.styles.add("GOST", font="isocpeur.ttf")
    return doc

def line(msp, p1, p2, layer="OUTLINE", lw=0.5):
    e = msp.add_line(p1, p2, dxfattribs={"layer": layer})
    try:
        e.dxf.lineweight = int(lw * 100)
    except Exception:
        pass
    return e

def rect(msp, x1, y1, x2, y2, layer="OUTLINE", lw=0.5):
    line(msp, (x1, y1), (x2, y1), layer, lw)
    line(msp, (x2, y1), (x2, y2), layer, lw)
    line(msp, (x2, y2), (x1, y2), layer, lw)
    line(msp, (x1, y2), (x1, y1), layer, lw)

def circle(msp, c, r, layer="OUTLINE", lw=0.5):
    e = msp.add_circle(c, r, dxfattribs={"layer": layer})
    try:
        e.dxf.lineweight = int(lw * 100)
    except Exception:
        pass
    return e

def text(msp, s, pos, h=3.5, layer="TEXT", align="LEFT", rotation=0):
    t = msp.add_text(s, dxfattribs={"layer": layer, "height": h, "style": "GOST"})
    t.set_placement(pos, align=TextEntityAlignment.LEFT if align=="LEFT" else TextEntityAlignment.MIDDLE_CENTER if align=="CENTER" else TextEntityAlignment.RIGHT)
    if rotation:
        t.dxf.rotation = rotation
    return t

def dim_h(msp, x1, x2, y, label, ext_y1, ext_y2, offset_text=2.0):
    """horizontal dimension line at y, between x1..x2, extension lines from ext points"""
    # extension lines (thin)
    line(msp, (x1, ext_y1), (x1, y), "DIM", 0.25)
    line(msp, (x2, ext_y2), (x2, y), "DIM", 0.25)
    line(msp, (x1, y), (x2, y), "DIM", 0.25)
    # arrows (filled triangles approx as small lines) - use solid arrow via polygon? simple: two short lines
    ah = 3.0
    # left arrow pointing left
    line(msp, (x1, y), (x1+ah, y+0.8), "DIM", 0.25)
    line(msp, (x1, y), (x1+ah, y-0.8), "DIM", 0.25)
    line(msp, (x2, y), (x2-ah, y+0.8), "DIM", 0.25)
    line(msp, (x2, y), (x2-ah, y-0.8), "DIM", 0.25)
    text(msp, label, ((x1+x2)/2, y+offset_text), h=3.0, layer="DIM", align="CENTER")

def dim_v(msp, y1, y2, x, label, ext_x1, ext_x2):
    line(msp, (ext_x1, y1), (x, y1), "DIM", 0.25)
    line(msp, (ext_x2, y2), (x, y2), "DIM", 0.25)
    line(msp, (x, y1), (x, y2), "DIM", 0.25)
    ah = 3.0
    line(msp, (x, y1), (x+0.8, y1+ah), "DIM", 0.25)
    line(msp, (x, y1), (x-0.8, y1+ah), "DIM", 0.25)
    line(msp, (x, y2), (x+0.8, y2-ah), "DIM", 0.25)
    line(msp, (x, y2), (x-0.8, y2-ah), "DIM", 0.25)
    t = text(msp, label, (x-2.0, (y1+y2)/2), h=3.0, layer="DIM", align="CENTER")
    t.dxf.rotation = 90

def balloon(msp, num, part_xy, balloon_xy):
    """leader from part to balloon circle"""
    line(msp, part_xy, balloon_xy, "BALLOON", 0.25)
    # small dot at part
    circle(msp, part_xy, 0.8, "BALLOON", 0.25)
    # balloon circle r=4
    circle(msp, balloon_xy, 4.0, "BALLOON", 0.5)
    text(msp, str(num), balloon_xy, h=3.5, layer="BALLOON", align="CENTER")

def hatch_rect(msp, x1, y1, x2, y2, angle=45):
    # simple hatch: diagonal thin lines clipped manually (draw lines inside rect)
    # spacing 3mm
    w = x2-x1; h = y2-y1
    # draw diagonals
    n = int((w+h)/3)
    for i in range(-n, n+1):
        # line with direction 45deg: param
        # start point on bottom or left edge
        # simplified: lines from (x1 + i*3, y1) to (x1 + i*3 + h, y2) clipped approx - just draw short segments inside
        sx = x1 + i*3
        # compute segment inside rect for 45deg line through (sx, y1)
        # line: X - Y = sx - y1
        # intersections: bottom y=y1 => X=sx ; top y=y2 => X=sx+h ; left x=x1 => Y=y1-(sx-x1); right x=x2 => Y=y1+(x2-sx)
        pts = []
        # bottom
        if x1 <= sx <= x2:
            pts.append((sx, y1))
        # top
        xt = sx + h
        if x1 <= xt <= x2:
            pts.append((xt, y2))
        # left
        yl = y1 - (sx - x1)
        if y1 <= yl <= y2:
            pts.append((x1, yl))
        # right
        yr = y1 + (x2 - sx)
        if y1 <= yr <= y2:
            pts.append((x2, yr))
        if len(pts) >= 2:
            line(msp, pts[0], pts[1], "HATCH", 0.25)

def frame_and_title(msp, W, H, title, designation, scale="1:2", sheet="1", sheets="2", material=""):
    # frame GOST: left 20, others 5
    rect(msp, 20, 5, W-5, H-5, "FRAME", 0.7)
    # title block GOST 2.104: 185x40 at bottom right (for A3/A4 width fits)
    tx1 = W-5-185; ty1 = 5; tx2 = W-5; ty2 = 45
    rect(msp, tx1, ty1, tx2, ty2, "FRAME", 0.7)
    # vertical divisions: from right: 70 (наименование), 10? Let's do standard approx:
    # columns from left of title block: 10 (изм?), 15, 15, 10, 70, 10, 15, 15, 10, 15? Simplify grid:
    # We'll draw: x divisions at tx1+10, +25, +40, +50, +120, +130, +145, +160, +170
    divs = [tx1+10, tx1+25, tx1+40, tx1+50, tx1+120, tx1+130, tx1+145, tx1+160, tx1+170]
    for dx in divs:
        line(msp, (dx, ty1), (dx, ty2), "FRAME", 0.25)
    # horizontal divisions: middle line y=25 (ty1+20), top small lines
    line(msp, (tx1, ty1+20), (tx2, ty1+20), "FRAME", 0.25)
    line(msp, (tx1+120, ty1+30), (tx2, ty1+30), "FRAME", 0.25)
    line(msp, (tx1+120, ty1+20), (tx2, ty1+20), "FRAME", 0.25)
    # texts in title block
    text(msp, "Изм.", (tx1+5, ty1+32), h=2.5, align="CENTER")
    text(msp, "Лист", (tx1+17.5, ty1+32), h=2.5, align="CENTER")
    text(msp, "№ докум.", (tx1+32.5, ty1+32), h=2.5, align="CENTER")
    text(msp, "Подп.", (tx1+45, ty1+32), h=2.5, align="CENTER")
    text(msp, "Разраб.", (tx1+5, ty1+12), h=2.5, align="CENTER")
    text(msp, "Пров.", (tx1+17.5, ty1+12), h=2.5, align="CENTER")
    text(msp, "Т.контр.", (tx1+32.5, ty1+12), h=2.5, align="CENTER")
    text(msp, "Н.контр.", (tx1+45, ty1+12), h=2.5, align="CENTER")
    # main fields
    text(msp, title, (tx1+85, ty1+25), h=3.2, align="CENTER")
    text(msp, designation, (tx1+85, ty1+10), h=4.0, align="CENTER")
    # right side: Лит., Масса, Масштаб, Лист, Листов
    text(msp, "Лит.", (tx1+125, ty1+35), h=2.5, align="CENTER")
    text(msp, "Масса", (tx1+137.5, ty1+35), h=2.5, align="CENTER")
    text(msp, "Масштаб", (tx1+152.5, ty1+35), h=2.5, align="CENTER")
    text(msp, scale, (tx1+152.5, ty1+25), h=4.0, align="CENTER")
    text(msp, "Лист", (tx1+165, ty1+35), h=2.5, align="CENTER")
    text(msp, sheet, (tx1+165, ty1+25), h=4.0, align="CENTER")
    text(msp, "Листов", (tx1+177.5, ty1+35), h=2.5, align="CENTER")
    text(msp, sheets, (tx1+177.5, ty1+25), h=4.0, align="CENTER")
    if material:
        text(msp, material, (tx1+125, ty1+12), h=3.0, align="CENTER")
    return tx1, ty1

# ============================================================
# SHEET 1: Assembly drawing A3 landscape 420x297, scale 1:2
# ============================================================
def make_assembly():
    doc = setup_doc()
    msp = doc.modelspace()
    W, H = 420, 297
    frame_and_title(msp, W, H,
        title="Редуктор цилиндрический одноступенчатый",
        designation="КР.МЕХ.000000.000 СБ",
        scale="1:2", sheet="1", sheets="2")

    S = 0.5  # scale 1:2
    # main view origin: sheet coords = (OX + X*S, OY + Y*S), X real along shaft, Y real vertical (slow axis Y=0)
    OX, OY = 55, 170  # slow axis sheet y=165, fast axis y=165+99*0.5=214.5
    def MX(X): return OX + X*S
    def MY(Y): return OY + Y*S

    # --- housing ---
    # housing real: X 65..265, Y -85..143 ; flange X45..285 Y-100..-85 ; split Y=49.5
    hx1, hx2 = MX(65), MX(265)
    hy1, hy2 = MY(-85), MY(143)
    # housing outline (lower part and upper cover slightly different? draw as one rect + split line)
    rect(msp, hx1, hy1, hx2, hy2, "OUTLINE", 0.5)
    # wall thickness indication: inner rect offset 8mm real =4 sheet
    rect(msp, hx1+4, hy1+4, hx2-4, hy2-4, "THIN", 0.25)
    # split plane (плоскость разъёма) at Y=49.5
    sy = MY(49.5)
    line(msp, (hx1-6, sy), (hx2+6, sy), "CENTER", 0.25)
    # flange belt at split: Y 43.5..55.5 (b=12)
    rect(msp, hx1-4, MY(43.5), hx2+4, MY(55.5), "OUTLINE", 0.5)
    # foundation flange
    fx1, fx2 = MX(45), MX(285)
    fy1, fy2 = MY(-100), MY(-85)
    rect(msp, fx1, fy1, fx2, fy2, "OUTLINE", 0.5)
    # ribs (рёбра) - small triangles/rects at flange
    for rx in [MX(80), MX(250)]:
        rect(msp, rx, fy2, rx+6, MY(-60), "THIN", 0.25)
    # bolt holes in foundation flange (M16) - 4 holes shown in main view as hidden? draw as rects
    for bx in [MX(60), MX(110), MX(220), MX(270)]:
        rect(msp, bx-2, fy1, bx+2, fy2, "THIN", 0.25)
    # oil drain plug at bottom
    rect(msp, MX(150), fy1-3, MX(160), fy1, "OUTLINE", 0.5)
    # inspection hatch on top cover
    rect(msp, MX(170), hy2, MX(200), hy2+4, "OUTLINE", 0.5)
    # oil level indicator on side (right wall)
    rect(msp, hx2, MY(-20), hx2+3, MY(10), "OUTLINE", 0.5)

    # --- shafts axes (center lines) ---
    line(msp, (MX(-15), MY(99)), (MX(275), MY(99)), "CENTER", 0.25)  # fast
    line(msp, (MX(35), MY(0)), (MX(350), MY(0)), "CENTER", 0.25)   # slow

    # --- fast shaft (Y=99) ---
    # segments: stub Ø25 X0..80, bearing Ø30 X80..110, mid Ø30 X110..132.5, gear X132.5..197.5, mid X197.5..225, bearing X225..255? wait bearing centers 95/235 seats 80..110 / 220..250, end X250..260? Let's use seats:
    # stub 0-80 Ø25, seatL 80-110 Ø30, spacer 110-132.5 Ø32, gear 132.5-197.5 Ø68, spacer 197.5-220 Ø32, seatR 220-250 Ø30, end 250-260 Ø25
    fy = MY(99)
    def shaft_seg(xa, xb, d):
        r = d/2*S
        rect(msp, MX(xa), fy-r, MX(xb), fy+r, "OUTLINE", 0.5)
    shaft_seg(0, 80, 25)
    shaft_seg(80, 110, 30)
    shaft_seg(110, 132.5, 32)
    shaft_seg(132.5, 197.5, 68)  # gear tip
    shaft_seg(197.5, 220, 32)
    shaft_seg(220, 250, 30)
    shaft_seg(250, 260, 25)
    # gear pitch circle (thin, dash) - draw as rect thin inside gear width
    rect(msp, MX(132.5), fy-64/2*S, MX(197.5), fy+64/2*S, "THIN", 0.25)
    # keyway on stub (шпонка 8x7) - small rect on top of stub
    rect(msp, MX(20), fy+25/2*S, MX(60), fy+25/2*S+2, "OUTLINE", 0.25)
    # chamfers at ends (small diagonal)
    line(msp, (MX(0), fy-25/2*S), (MX(3), fy-25/2*S+1.5), "OUTLINE", 0.5)
    line(msp, (MX(0), fy+25/2*S), (MX(3), fy+25/2*S-1.5), "OUTLINE", 0.5)

    # --- slow shaft (Y=0) ---
    sy0 = MY(0)
    def shaft_seg2(xa, xb, d):
        r = d/2*S
        rect(msp, MX(xa), sy0-r, MX(xb), sy0+r, "OUTLINE", 0.5)
    shaft_seg2(50, 70, 40)      # left end
    shaft_seg2(70, 100, 40)     # left bearing seat (center 85)
    shaft_seg2(100, 135, 45)    # spacer to wheel
    shaft_seg2(135, 195, 138)   # wheel tip (shaft under it 45, drawn as tip)
    shaft_seg2(195, 230, 45)
    shaft_seg2(230, 260, 40)    # right bearing seat (center 245)
    shaft_seg2(260, 335, 36)    # sprocket stub
    rect(msp, MX(135), sy0-134/2*S, MX(195), sy0+134/2*S, "THIN", 0.25)  # pitch
    # keyways: wheel 14x9, sprocket 10x8
    rect(msp, MX(150), sy0+45/2*S, MX(180), sy0+45/2*S+2.5, "OUTLINE", 0.25)
    rect(msp, MX(285), sy0+36/2*S, MX(320), sy0+36/2*S+2, "OUTLINE", 0.25)

    # --- bearings ---
    # fast 306: OD72 B19 centers 95,235
    for cx in [95, 235]:
        bx1, bx2 = MX(cx-9.5), MX(cx+9.5)
        by1, by2 = MY(99-36), MY(99+36)
        rect(msp, bx1, by1, bx2, by2, "OUTLINE", 0.5)
        rect(msp, bx1+1.5, by1+1.5, bx2-1.5, by2-1.5, "THIN", 0.25)
        # balls indication: two small circles
        circle(msp, ( (bx1+bx2)/2, fy), 3, "THIN", 0.25)
    # slow 308: OD90 B23 centers 85,245
    for cx in [85, 245]:
        bx1, bx2 = MX(cx-11.5), MX(cx+11.5)
        by1, by2 = MY(-45), MY(45)
        rect(msp, bx1, by1, bx2, by2, "OUTLINE", 0.5)
        rect(msp, bx1+1.5, by1+1.5, bx2-1.5, by2-1.5, "THIN", 0.25)
        circle(msp, ((bx1+bx2)/2, sy0), 3.5, "THIN", 0.25)

    # --- bearing covers + seals ---
    # fast covers at housing walls X65 and X265
    for cx, side in [(65, -1), (265, 1)]:
        rect(msp, MX(cx-4), MY(99-30), MX(cx+4), MY(99+30), "OUTLINE", 0.5)
    # slow covers
    for cx in [65, 265]:
        rect(msp, MX(cx-4), MY(-35), MX(cx+4), MY(35), "OUTLINE", 0.5)
    # seals (манжеты) at shaft exits: fast left exit (pulley side) X~70, slow right exit X~260
    rect(msp, MX(68), MY(99-26), MX(74), MY(99+26), "OUTLINE", 0.5)
    rect(msp, MX(258), MY(-31), MX(264), MY(31), "OUTLINE", 0.5)
    # cover bolts M12 (small rects on covers)
    for (bx, by) in [(MX(65), MY(99+22)), (MX(65), MY(99-22)), (MX(265), MY(99+22)), (MX(265), MY(99-22))]:
        rect(msp, bx-1.5, by-1.5, bx+1.5, by+1.5, "OUTLINE", 0.25)

    # --- hatching of housing/cover in section (thin diagonal in wall areas) ---
    # left wall and right wall strips (simplified: hatch small rects at walls)
    hatch_rect(msp, hx1, hy1, hx1+4, hy2)
    hatch_rect(msp, hx2-4, hy1, hx2, hy2)
    # cover top strip
    hatch_rect(msp, hx1, MY(135), hx2, hy2)

    # --- TOP VIEW (вид сверху) below main ---
    # top view: X same, Z horizontal in sheet Y. Housing width real 170 (Z -85..85), flange width 190
    TOY = 60  # center sheet y for top view
    def TY(Z): return TOY + Z*S
    # housing top view rect
    rect(msp, hx1, TY(-85), hx2, TY(85), "OUTLINE", 0.5)
    rect(msp, fx1, TY(-95), fx2, TY(95), "OUTLINE", 0.5)
    # shaft centerline in top view
    line(msp, (MX(-15), TOY), (MX(350), TOY), "CENTER", 0.25)
    # hidden lines for shafts (dashed)
    # fast shaft hidden: width 25/30
    line(msp, (MX(0), TY(-12.5)), (MX(260), TY(-12.5)), "HIDDEN", 0.25)
    line(msp, (MX(0), TY(12.5)), (MX(260), TY(12.5)), "HIDDEN", 0.25)
    # slow shaft hidden
    line(msp, (MX(50), TY(-18)), (MX(335), TY(-18)), "HIDDEN", 0.25)
    line(msp, (MX(50), TY(18)), (MX(335), TY(18)), "HIDDEN", 0.25)
    # foundation bolt holes M16 in top view (4 holes)
    for bx in [MX(60), MX(110), MX(220), MX(270)]:
        for bz in [-80, 80]:
            circle(msp, (bx, TY(bz)), 4, "OUTLINE", 0.5)
            circle(msp, (bx, TY(bz)), 2, "THIN", 0.25)
    # flange bolts M10 along split (hidden in top view as small circles on flange belt)
    for bx in [MX(80), MX(120), MX(160), MX(200), MX(240)]:
        circle(msp, (bx, TY(88)), 2.5, "THIN", 0.25)
        circle(msp, (bx, TY(-88)), 2.5, "THIN", 0.25)
    text(msp, "Вид сверху", (MX(165), 9), h=3.5, align="CENTER")
    text(msp, "Разрез А-А", (MX(65), 268), h=3.5, align="LEFT")

    # --- SIDE VIEW (вид слева) to the right ---
    SOX, SOY = 255, 170  # slow axis sheet coords for side view center
    # side view: horizontal = Z (width), vertical = Y (height, same as main)
    def SX(Z): return SOX + Z*S
    def SY(Y): return SOY + Y*S
    # housing side outline: Z -85..85, Y -100..143
    rect(msp, SX(-85), SY(-100), SX(85), SY(143), "OUTLINE", 0.5)
    rect(msp, SX(-95), SY(-100), SX(95), SY(-85), "OUTLINE", 0.5)  # flange
    # wheel circle da2=138 center (0,0)
    circle(msp, (SX(0), SY(0)), 138/2*S, "OUTLINE", 0.5)
    circle(msp, (SX(0), SY(0)), 134/2*S, "THIN", 0.25)
    circle(msp, (SX(0), SY(0)), 129/2*S, "HIDDEN", 0.25)
    # gear circle da1=68 center (0,99)
    circle(msp, (SX(0), SY(99)), 68/2*S, "OUTLINE", 0.5)
    circle(msp, (SX(0), SY(99)), 64/2*S, "THIN", 0.25)
    circle(msp, (SX(0), SY(99)), 59/2*S, "HIDDEN", 0.25)
    # bearing circles: fast OD72, slow OD90
    circle(msp, (SX(0), SY(99)), 72/2*S, "THIN", 0.25)
    circle(msp, (SX(0), SY(0)), 90/2*S, "THIN", 0.25)
    # shaft end circles: fast Ø25, slow Ø36
    circle(msp, (SX(0), SY(99)), 25/2*S, "OUTLINE", 0.5)
    circle(msp, (SX(0), SY(0)), 36/2*S, "OUTLINE", 0.5)
    # center lines cross
    line(msp, (SX(-100), SY(99)), (SX(100), SY(99)), "CENTER", 0.25)
    line(msp, (SX(-100), SY(0)), (SX(100), SY(0)), "CENTER", 0.25)
    line(msp, (SX(0), SY(-110)), (SX(0), SY(155)), "CENTER", 0.25)
    text(msp, "Вид слева", (SX(0), SY(160)), h=3.5, align="CENTER")

    # --- DIMENSIONS ---
    # aw=99 vertical left of main view
    dim_v(msp, MY(0), MY(99), MX(-25), "a_w=99", MX(0), MX(0))
    # overall length (fast pulley end to slow sprocket end) - top dimension
    dim_h(msp, MX(0), MX(335), MY(175), "335", MX(0), MX(335))
    # bearing span fast 140
    dim_h(msp, MX(95), MX(235), MY(135), "140", MX(95), MX(235))
    # bearing span slow 160
    dim_h(msp, MX(85), MX(245), MY(-25), "160", MX(85), MX(245))
    # gear width b1=65
    dim_h(msp, MX(132.5), MX(197.5), MY(112), "b1=65", MX(132.5), MX(197.5))
    # wheel width b2=60 (below wheel)
    dim_h(msp, MX(135), MX(195), MY(-55), "b2=60", MX(135), MX(195))
    # shaft diameters as leader texts (simple text with leader lines)
    text(msp, "Ø25", (MX(40), MY(115)), h=3.0, layer="DIM", align="CENTER")
    line(msp, (MX(40), MY(112)), (MX(40), MY(99+12.5)), "DIM", 0.25)
    text(msp, "Ø30", (MX(95), MY(125)), h=3.0, layer="DIM", align="CENTER")
    text(msp, "Ø36", (MX(300), MY(25)), h=3.0, layer="DIM", align="CENTER")
    line(msp, (MX(300), MY(22)), (MX(300), MY(18)), "DIM", 0.25)
    text(msp, "Ø40", (MX(85), MY(-30)), h=3.0, layer="DIM", align="CENTER")
    text(msp, "Ø45", (MX(165), MY(-35)), h=3.0, layer="DIM", align="CENTER")
    # side view diameters
    text(msp, "d_a1=68", (SX(45), SY(99+20)), h=3.0, layer="DIM", align="CENTER")
    line(msp, (SX(40), SY(99+18)), (SX(20), SY(99+12)), "DIM", 0.25)
    text(msp, "d_a2=138", (SX(55), SY(45)), h=3.0, layer="DIM", align="CENTER")
    line(msp, (SX(50), SY(42)), (SX(35), SY(30)), "DIM", 0.25)
    text(msp, "d1=64", (SX(-50), SY(99+20)), h=3.0, layer="DIM", align="CENTER")
    text(msp, "d2=134", (SX(-55), SY(-45)), h=3.0, layer="DIM", align="CENTER")
    # housing thickness delta=8
    text(msp, "δ=8", (hx1-12, MY(70)), h=3.0, layer="DIM", align="CENTER")
    # top view overall width
    dim_v(msp, TY(-95), TY(95), MX(-20), "190", MX(45), MX(45))
    # side view height overall
    dim_v(msp, SY(-100), SY(143), SX(110), "243", SX(85), SX(85))

    # --- BALLOONS (позиции) ---
    # (num, part point, balloon point)
    balloons = [
        (1, (hx1+2, MY(20)), (hx1-20, MY(20))),          # корпус
        (2, (MX(180), hy2-2), (MX(180), hy2+10)),         # крышка корпуса
        (3, (MX(165), MY(99+20)), (MX(165), MY(99+42))),  # вал-шестерня
        (4, (MX(165), MY(-40)), (MX(165), MY(-75))),      # колесо
        (5, (MX(300), MY(0)), (MX(315), MY(-50))),        # вал тихоходный
        (6, (MX(65), MY(99+25)), (MX(38), MY(99+48))),    # крышка глухая
        (7, (MX(265), MY(0+30)), (MX(290), MY(0+48))),    # крышка сквозная
        (8, (MX(95), MY(99+30)), (MX(95), MY(99+58))),    # подшипник 306
        (9, (MX(85), MY(40)), (MX(55), MY(60))),          # подшипник 308
        (10, (MX(71), MY(99+20)), (MX(30), MY(99+30))),   # манжета 30
        (11, (MX(261), MY(25)), (MX(290), MY(25))),       # манжета 40
        (12, (MX(40), MY(99+12)), (MX(25), MY(99+15))),   # шпонка 8
        (13, (MX(165), MY(22)), (MX(195), MY(-25))),      # шпонка 14
        (14, (MX(300), MY(18)), (MX(325), MY(40))),       # шпонка 10
        (15, (MX(60), fy1+5), (MX(60), fy1-14)),          # болт М16
        (16, (MX(65), MY(99+22)), (MX(30), MY(99+58))),   # болт М12
        (17, (MX(120), MY(49)), (MX(120), MY(30))),       # болт М10
        (18, (MX(200), MY(49)), (MX(205), MY(30))),       # штифт
        (19, (MX(155), fy1), (MX(155), fy1-14)),          # пробка сливная
        (20, (hx2+2, MY(-5)), (hx2+18, MY(-5))),          # маслоуказатель
        (21, (MX(185), hy2+2), (MX(215), hy2+10)),        # крышка люка
    ]
    for num, pp, bp in balloons:
        balloon(msp, num, pp, bp)

    # --- TECHNICAL REQUIREMENTS (технические требования) ---
    tx, ty = 322, 245
    text(msp, "Технические требования", (tx, ty), h=4.0)
    reqs = [
        "1. Редуктор цилиндрический одноступенчатый,",
        "   прямозубая передача, m=2, z1=32, z2=67,",
        "   a_w=99 мм, точность 9-8-8 по ГОСТ 1643-81.",
        "2. Шестерня и колесо — сталь 40ХН, улучшение,",
        "   HB 280 / HB 250. Валы — сталь 45 / 40ХН.",
        "3. Корпус и крышка — литьё СЧ15, δ=8 мм.",
        "   Плоскость разъёма притереть, прокладка —",
        "   картон 0,5 мм. Штифты Ø8 — 2 шт.",
        "4. Подшипники 306 (2 шт.) и 308 (2 шт.)",
        "   по ГОСТ 8338-75. Манжеты 1-30×52 и",
        "   1-40×62 по ГОСТ 8752-79.",
        "5. Шпонки по ГОСТ 23360-78: 8×7×40,",
        "   14×9×50, 10×8×40.",
        "6. Смазка — масло И-Г-А-68 по ГОСТ 17479.4-87,",
        "   объём ~3 л. Уровень — по маслоуказателю,",
        "   погружение колеса ≥10 мм.",
        "7. Болты: фундаментные М16 — 4 шт., крышек",
        "   подшипников М12 — 8 шт., фланца М10 — 8 шт.",
        "8. * Размеры для справок. Неуказанные",
        "   предельные отклонения — по ГОСТ 25670-83.",
        "9. Сборку производить согласно ПЗ",
        "   КР.МЕХ.000000.000 ПЗ. После сборки",
        "   проверить лёгкость вращения и отсутствие",
        "   течи масла.",
    ]
    yy = ty - 6
    for r in reqs:
        text(msp, r, (tx, yy), h=2.8)
        yy -= 4.2

    # notes under views
    text(msp, "m=2; z1=32; z2=67; u=2,094; b1=65; b2=60; подшипники 306 и 308", (MX(165), 115), h=3.0, align="CENTER")

    doc.saveas(os.path.join(OUT, "01_Sborochny_chertezh_reduktora.dxf"))
    print("saved assembly DXF")
    return doc

# ============================================================
# SHEET 2: Specification A4 portrait 210x297, GOST 2.108-68
# ============================================================
SPEC_ITEMS = [
    # (section, pos, designation, name, qty, note)  section!="" and pos=="" and desig=="" -> header row
    ("Документация", "", "", "", "", ""),
    ("", "", "КР.МЕХ.000000.000 СБ", "Сборочный чертёж", "1", ""),
    ("", "", "КР.МЕХ.000000.000 ПЗ", "Пояснительная записка", "1", ""),
    ("Сборочные единицы", "", "", "", "", ""),
    ("Детали", "", "", "", "", ""),
    ("", "1", "КР.МЕХ.000000.001", "Корпус", "1", "СЧ15"),
    ("", "2", "КР.МЕХ.000000.002", "Крышка корпуса", "1", "СЧ15"),
    ("", "3", "КР.МЕХ.000000.003", "Вал-шестерня", "1", "Сталь 40ХН"),
    ("", "4", "КР.МЕХ.000000.004", "Колесо зубчатое z=67", "1", "Сталь 40ХН"),
    ("", "5", "КР.МЕХ.000000.005", "Вал тихоходный", "1", "Сталь 45"),
    ("", "6", "КР.МЕХ.000000.006", "Крышка подшипника глухая", "2", "СЧ15"),
    ("", "7", "КР.МЕХ.000000.007", "Крышка подшипника сквозная", "2", "СЧ15"),
    ("", "19", "КР.МЕХ.000000.009", "Пробка сливная", "1", "Сталь 45"),
    ("", "20", "КР.МЕХ.000000.010", "Маслоуказатель", "1", ""),
    ("", "21", "КР.МЕХ.000000.008", "Крышка люка смотрового", "1", "СЧ15"),
    ("Стандартные изделия", "", "", "", "", ""),
    ("", "8", "Подшипник 306", "ГОСТ 8338-75", "2", "30×72×19"),
    ("", "9", "Подшипник 308", "ГОСТ 8338-75", "2", "40×90×23"),
    ("", "10", "Манжета 1-30×52", "ГОСТ 8752-79", "1", ""),
    ("", "11", "Манжета 1-40×62", "ГОСТ 8752-79", "1", ""),
    ("", "12", "Шпонка 8×7×40", "ГОСТ 23360-78", "1", ""),
    ("", "13", "Шпонка 14×9×50", "ГОСТ 23360-78", "1", ""),
    ("", "14", "Шпонка 10×8×40", "ГОСТ 23360-78", "1", ""),
    ("", "15", "Болт М16×50", "ГОСТ 7798-70", "4", "фундаментные"),
    ("", "16", "Болт М12×30", "ГОСТ 7798-70", "8", "крышки подшипников"),
    ("", "17", "Болт М10×30", "ГОСТ 7798-70", "8", "фланец разъёма"),
    ("", "18", "Штифт 8×30", "ГОСТ 3128-70", "2", ""),
    ("Материалы", "", "", "", "", ""),
    ("", "", "", "Масло И-Г-А-68", "3 л", "ГОСТ 17479.4-87"),
    ("", "", "", "Прокладка картонная 0,5 мм", "1", ""),
]

def make_spec():
    doc = setup_doc()
    msp = doc.modelspace()
    W, H = 210, 297  # A4 portrait
    frame_and_title(msp, W, H,
        title="Спецификация",
        designation="КР.МЕХ.000000.000 СБ",
        scale="1:2", sheet="2", sheets="2")
    # spec table: x from 20 to 205 (185 wide), top y=292-? header at top
    x1, x2 = 20, 205
    # columns: Формат 20, Зона 10, Поз 15, Обозначение 35, Наименование 70, Кол 15, Примечание 20
    cols = [20, 35, 43, 55, 95, 160, 172, 205]  # absolute x boundaries
    # header row at top: y 272..292? Actually spec header is at top of table
    top = 292
    header_h = 12
    row_h = 7
    # header
    rect(msp, x1, top-header_h, x2, top, "FRAME", 0.5)
    for cx in cols[1:-1]:
        line(msp, (cx, top-header_h), (cx, top), "FRAME", 0.25)
    headers = ["Формат", "Зона", "Поз.", "Обозначение", "Наименование", "Кол.", "Примечание"]
    for i, htxt in enumerate(headers):
        cx = (cols[i]+cols[i+1])/2
        text(msp, htxt, (cx, top-header_h/2), h=3.0, align="CENTER")
    y = top - header_h
    # rows
    for (section, pos, desig, name, qty, note) in SPEC_ITEMS:
        y -= row_h
        rect(msp, x1, y, x2, y+row_h, "FRAME", 0.25)
        for cx in cols[1:-1]:
            line(msp, (cx, y), (cx, y+row_h), "FRAME", 0.25)
        if section and not desig and not name and not pos:
            # section header row
            text(msp, section, ((cols[4]+cols[5])/2, y+row_h/2), h=3.5, align="CENTER")
        else:
            # Формат column: A4 for own parts, empty for standard
            fmt = "А4" if desig.startswith("КР.") else ""
            text(msp, fmt, ((cols[0]+cols[1])/2, y+row_h/2), h=2.8, align="CENTER")
            text(msp, pos, ((cols[2]+cols[3])/2, y+row_h/2), h=3.0, align="CENTER")
            text(msp, desig, ((cols[3]+cols[4])/2, y+row_h/2), h=2.8, align="CENTER")
            text(msp, name, ((cols[4]+cols[5])/2, y+row_h/2), h=2.8, align="CENTER")
            text(msp, qty, ((cols[5]+cols[6])/2, y+row_h/2), h=3.0, align="CENTER")
            text(msp, note, ((cols[6]+cols[7])/2, y+row_h/2), h=2.5, align="CENTER")
    # footer note
    text(msp, "Спецификация составлена по ГОСТ 2.108-68. Позиции соответствуют сборочному чертежу.", (x1, y-10), h=2.8)
    text(msp, "Материал корпуса — СЧ15, шестерни/колеса — сталь 40ХН, валы — сталь 45.", (x1, y-16), h=2.8)
    doc.saveas(os.path.join(OUT, "02_Spetsifikatsiya.dxf"))
    print("saved spec DXF")
    return doc

if __name__ == "__main__":
    make_assembly()
    make_spec()
