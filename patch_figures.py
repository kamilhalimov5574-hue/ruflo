#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Патч картинок var3 под значения v15 (calc2).
Метод: позиционные ROI (по просмотренным картинкам) → кластер тёмных пикселей
в ROI с отношением сторон ≈ числу знаков → white-out → отрисовка новых
(Liberation Sans, калибровка по ШИРИНЕ бокса). Для x2842 — перерисовка эпюры."""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_R = "fonts/LiberationSans-Regular.ttf"
OUT_DIR = "figures/patched"
THR = 150
PAD = 3

# ---------- базовые утилиты ----------

def clusters(mask, min_h=5, max_h=90, gap=6):
    H, W = mask.shape
    runs = []
    for y in range(H):
        row = mask[y]
        if not row.any(): continue
        d = np.diff(row.astype(np.int8))
        starts = np.where(d == 1)[0] + 1
        ends = np.where(d == -1)[0] + 1
        if row[0]: starts = np.r_[0, starts]
        if row[-1]: ends = np.r_[ends, W]
        for x0, x1 in zip(starts, ends):
            runs.append((y, int(x0), int(x1)))
    parent = list(range(len(runs)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra
    by_row = {}
    for i, (y, x0, x1) in enumerate(runs):
        by_row.setdefault(y, []).append(i)
    for y in sorted(by_row):
        for i in by_row[y]:
            for yy in (y - 1, y - 2, y - 3):
                if yy in by_row:
                    for j in by_row[yy]:
                        a0, a1 = runs[i][1], runs[i][2]
                        b0, b1 = runs[j][1], runs[j][2]
                        if a0 - gap <= b1 and b0 - gap <= a1:
                            union(i, j)
    groups = {}
    for i in range(len(runs)):
        groups.setdefault(find(i), []).append(i)
    boxes = []
    for g in groups.values():
        ys = [runs[i][0] for i in g]
        x0 = min(runs[i][1] for i in g); x1 = max(runs[i][2] for i in g)
        y0, y1 = min(ys), max(ys) + 1
        h = y1 - y0; w = x1 - x0
        if min_h <= h <= max_h and 2 <= w <= h * 16:
            boxes.append((x0, y0, x1, y1))
    # пост-слияние: цифры одного числа often разрывом до 0.4×h
    merged = True
    while merged:
        merged = False
        boxes2 = []
        for b in boxes:
            hit = None
            for i, a in enumerate(boxes2):
                ha = a[3]-a[1]; hb = b[3]-b[1]
                gap = b[0]-a[2] if b[0] >= a[2] else a[0]-b[2]
                yo = min(a[3], b[3]) - max(a[1], b[1])
                if gap <= 0.40*min(ha, hb) and yo >= 0.5*min(ha, hb):
                    hit = i; break
            if hit is None:
                boxes2.append(list(b))
            else:
                a = boxes2[hit]
                boxes2[hit] = [min(a[0], b[0]), min(a[1], b[1]),
                               max(a[2], b[2]), max(a[3], b[3])]
                merged = True
        boxes = [tuple(b) for b in boxes2]
    boxes.sort(key=lambda b: (b[1], b[0]))
    return boxes

def frac_roi(roi, W, H):
    return (int(roi[0]*W), int(roi[1]*H), int(roi[2]*W), int(roi[3]*H))

def fit_size(text, box_w, box_h, base=None):
    lo, hi = 6, 130
    for _ in range(20):
        mid = (lo + hi) // 2
        f = ImageFont.truetype(FONT_R, mid)
        tmp = ImageDraw.Draw(Image.new("L", (4, 4)))
        bb = tmp.textbbox((0, 0), text, font=f)
        if bb[2] - bb[0] < box_w: lo = mid
        else: hi = mid
    s = lo
    s_h = max(8, int(round(box_h / 0.70)))
    s = min(s, int(s_h * 1.18))
    s = max(s, int(s_h * 0.70))
    # финально — не шире бокса существенно
    f = ImageFont.truetype(FONT_R, s)
    tmp = ImageDraw.Draw(Image.new("L", (4, 4)))
    bb = tmp.textbbox((0, 0), text, font=f)
    if bb[2] - bb[0] > box_w * 1.22:
        lo, hi = 6, s
        for _ in range(20):
            mid = (lo + hi) // 2
            f = ImageFont.truetype(FONT_R, mid)
            bb = tmp.textbbox((0, 0), text, font=f)
            if bb[2] - bb[0] <= box_w: lo = mid
            else: hi = mid
        s = lo
    return max(6, s)

def draw_text(d, text, x, y, size, center_x=None, halo=False):
    f = ImageFont.truetype(FONT_R, size)
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = x if center_x is None else center_x - tw // 2
    ty = y - bb[1]
    if halo:
        d.rectangle((tx - 3, ty + bb[1] - 2, tx + tw + 3, ty + bb[3] + 2), fill=(255, 255, 255))
    d.text((tx - bb[0], ty), text, font=f, fill=(0, 0, 0))
    return tw, th

# ---------- замена: шаблон старого числа в узком ROI ----------

def template_box(gray, cluster_box, text, size_lo, size_hi):
    """NCC-поиск text внутри кластера. Возвращает (box, V)."""
    cx0, cy0, cx1, cy1 = cluster_box
    sub = gray[cy0:cy1, cx0:cx1]
    if sub.size == 0: return None, 0.0
    sub_bin = (sub < THR).astype(np.float32)
    best, best_s = -1.0, None
    for size in range(max(6, size_lo), size_hi + 1):
        f = ImageFont.truetype(FONT_R, size)
        probe = ImageDraw.Draw(Image.new("L", (4, 4)))
        bb = probe.textbbox((0, 0), text, font=f)
        tw, th = bb[2]-bb[0], bb[3]-bb[1]
        if tw == 0 or tw > (cx1-cx0) + 2 or th > (cy1-cy0) + 2: continue
        tmp = Image.new("L", (max(1, tw), max(1, th)), 255)
        dd = ImageDraw.Draw(tmp)
        dd.text((-bb[0], -bb[1]), text, font=f, fill=0)
        t = (np.array(tmp) < THR).astype(np.float32)
        if t.sum() < 5: continue
        H, W = sub_bin.shape
        th2, tw2 = t.shape
        if th2 > H or tw2 > W: continue
        bv, bp = -1.0, None
        for y in range(0, H - th2 + 1):
            row = sub_bin[y:y+th2]
            for x in range(0, W - tw2 + 1):
                v = float((row[:, x:x+tw2] * t).sum()) / float(t.sum())
                if v > bv: bv, bp = v, (y, x)
        if bv > best:
            best, best_s = bv, (bp, tw, th)
    if best_s:
        (y, x), tw, th = best_s
        return (cx0+x, cy0+y, cx0+x+tw, cy0+y+th), best
    return None, 0.0

def iso_left(gray, box, cb):
    x0 = box[0]
    if x0 - cb[0] <= 2: return True
    strip = gray[box[1]:box[3], max(cb[0], x0-3):x0]
    return strip.size > 0 and bool((strip >= THR).all())

def iso_right(gray, box, cb):
    x1 = box[2]
    if cb[2] - x1 <= 2: return True
    strip = gray[box[1]:box[3], x1:min(cb[2], x1+3)]
    return strip.size > 0 and bool((strip >= THR).all())

def op_pos(im, gray, roi, old, new, add=False, label=""):
    """ROI (доли) → шаблон old по ROI → замена/добавление."""
    tb, v = template_box_roi(gray, roi, old)
    if tb is None:
        print(f"   ! {label or old}: не найден (V={v:.2f}) в ROI {roi}")
        return 0
    d = ImageDraw.Draw(im)
    d.rectangle((tb[0]-PAD, tb[1]-PAD, tb[2]+PAD, tb[3]+PAD), fill=(255, 255, 255))
    bw, bh = tb[2]-tb[0], tb[3]-tb[1]
    if add:
        size = max(9, int(bh/0.70))
        f = ImageFont.truetype(FONT_R, size)
        bb = d.textbbox((0, 0), new, font=f)
        d.text((tb[0]-bb[0], tb[1]-bb[1]), new, font=f, fill=(0, 0, 0))
    else:
        size = fit_size(new, bw, bh)
        f = ImageFont.truetype(FONT_R, size)
        bb = d.textbbox((0, 0), new, font=f)
        th = bb[3]-bb[1]
        ty = tb[1] + (bh-th)//2 - bb[1]
        d.text((tb[0], ty), new, font=f, fill=(0, 0, 0))
    print(f"   ✓ {label or old}→{new} @ {tb} V={v:.2f}")
    return 1

def op_box(im, box, new, add=False, label="", size=None, cx=None):
    """White-out нативного бокса + отрисовка new.
    size — явный кегль (иначе fit_size); cx — центр по x (иначе левый край бокса).
    new="" → только white-out (удаление подписи)."""
    d = ImageDraw.Draw(im)
    d.rectangle((box[0]-PAD, box[1]-PAD, box[2]+PAD, box[3]+PAD), fill=(255, 255, 255))
    bw, bh = box[2]-box[0], box[3]-box[1]
    if add:
        s = max(9, int(bh/0.70))
        f = ImageFont.truetype(FONT_R, s)
        bb = d.textbbox((0, 0), new, font=f)
        d.text((box[0]-bb[0], box[1]-bb[1]), new, font=f, fill=(0, 0, 0))
    else:
        s = size if size else fit_size(new, bw, bh)
        f = ImageFont.truetype(FONT_R, s)
        bb = d.textbbox((0, 0), new, font=f)
        th = bb[3] - bb[1]
        ty = box[1] + (bh-th)//2 - bb[1]
        tx = box[0] if cx is None else int(round(cx - (bb[0]+bb[2])/2))
        d.text((tx, ty), new, font=f, fill=(0, 0, 0))
    print(f"   ✓ {label} box={box} → {new}")
    return 1
def op_line(im, gray, roi, new):
    rx0, ry0, rx1, ry1 = frac_roi(roi, gray.shape[1], gray.shape[0])
    sub = gray[ry0:ry1, rx0:rx1] < THR
    rowsum = sub.sum(axis=1)
    if rowsum.max() < 20:
        print(f"   ! line: пусто в ROI {roi}"); return 0
    thr = max(8, rowsum.max() * 0.30)
    rows = np.where(rowsum > thr)[0]
    y0 = ry0 + int(rows.min()); y1 = ry0 + int(rows.max()) + 1
    band = gray[y0:y1, rx0:rx1] < THR
    cols = np.where(band.any(axis=0))[0]
    x0 = rx0 + int(cols.min()); x1 = rx0 + int(cols.max()) + 1
    d = ImageDraw.Draw(im)
    d.rectangle((x0-PAD, y0-PAD, x1+PAD, y1+PAD), fill=(255, 255, 255))
    bh = y1 - y0
    size = fit_size(new, x1-x0, bh)
    f = ImageFont.truetype(FONT_R, size)
    bb = d.textbbox((0, 0), new, font=f)
    d.text((x0 - bb[0], y0 - bb[1] + (bh - (bb[3]-bb[1]))//2), new, font=f, fill=(0, 0, 0))
    print(f"   ✓ line @ ({x0},{y0})-({x1},{y1})")
    return 1

# ---------- перерисовка эпюры x2842 (Рис4) ----------


def template_box_roi(gray, roi_frac, text, vmin=0.68):
    """Скольжение шаблона text по ROI с поиском сжатия по X (фигуры — узкий шрифт).
    Возвращает (box, V) или (None, V)."""
    H, W = gray.shape
    rx0, ry0, rx1, ry1 = frac_roi(roi_frac, W, H)
    sub = gray[ry0:ry1, rx0:rx1]
    if sub.size == 0: return None, 0.0
    sub_bin = (sub < THR).astype(np.float32)
    ch, cw = sub.shape
    best_v, best_box = 0.0, None
    for sx in (1.0, 0.9, 0.82, 0.74, 0.67):
        for size in range(max(8, int(ch*0.35)), int(ch*1.3)+1, 2):
            f = ImageFont.truetype(FONT_R, size)
            probe = ImageDraw.Draw(Image.new("L", (4, 4)))
            bb = probe.textbbox((0, 0), text, font=f)
            tw0, th = bb[2]-bb[0], bb[3]-bb[1]
            if tw0 == 0 or th == 0 or th > ch: continue
            tw = max(1, int(round(tw0 * sx)))
            if tw > cw: continue
            tmp = Image.new("L", (tw0, th), 255)
            dd = ImageDraw.Draw(tmp)
            dd.text((-bb[0], -bb[1]), text, font=f, fill=0)
            if sx != 1.0:
                tmp = tmp.resize((tw, th), Image.LANCZOS)
            t = (np.array(tmp) < THR).astype(np.float32)
            if t.sum() < 5: continue
            for y in range(0, ch-th+1):
                row = sub_bin[y:y+th]
                for x in range(0, cw-tw+1):
                    v = float((row[:, x:x+tw] * t).sum()) / float(t.sum())
                    if v > best_v:
                        best_v = v
                        best_box = (rx0+x, ry0+y, rx0+x+tw, ry0+y+th)
    if best_v >= vmin:
        return best_box, best_v
    return None, best_v

def find_number_cluster(gray, roi, ratio, tol=0.5):
    H, W = gray.shape
    rx0, ry0, rx1, ry1 = frac_roi(roi, W, H)
    boxes = clusters((gray[ry0:ry1, rx0:rx1] < THR))
    boxes = [(x0+rx0, y0+ry0, x1+rx0, y1+ry0) for x0, y0, x1, y1 in boxes]
    best, bs = None, 1e9
    for cb in boxes:
        h = cb[3]-cb[1]; w = cb[2]-cb[0]
        if h < 8 or h > 46: continue
        s = abs(w/h - ratio)
        if s < bs: best, bs = cb, s
    return best if bs <= tol else None

def find_text_in_region(gray, roi_frac, text, vmin=0.68):
    tb, v = template_box_roi(gray, roi_frac, text, vmin)
    return tb

def redraw_epure_x2842(im, gray):
    H, W = gray.shape
    # ось — ищем в нижних 2/3
    ry0, ry1 = int(H*0.35), int(H*0.95)
    reg = gray[ry0:ry1, :] < THR
    best_row, best_run = 0, 0
    for y in range(reg.shape[0]):
        row = reg[y]
        d1 = np.diff(np.r_[False, row, False].astype(np.int8))
        s = np.where(d1 == 1)[0]; e = np.where(d1 == -1)[0]
        if len(s) == 0: continue
        m = (e - s).max()
        if m > best_run: best_run, best_row = m, y
    axis_y = ry0 + best_row
    row = reg[best_row]
    cols = np.where(row)[0]
    ax0, ax1 = int(cols.min()), int(cols.max())
    # глубина профиля по столбцам → пики = позиции секций A и C
    depth = np.zeros(W, np.int32)
    for x in range(ax0, ax1+1):
        col = gray[axis_y+2:ry1, x] < THR
        idx = np.where(col)[0]
        if len(idx): depth[x] = idx.max() + 2
    sm = np.convolve(depth.astype(float), np.ones(15)/15, mode="same")
    sm[:ax0] = 0; sm[ax1+1:] = 0
    dmax = sm.max()
    if dmax < 10:
        print("   ! эпюра: профиль не найден"); return 0
    peaks = []
    for x in range(ax0+10, ax1-9):
        if sm[x] >= sm[x-1] and sm[x] > sm[x+1] and sm[x] > 0.35*dmax:
            if not peaks or x - peaks[-1] > 80: peaks.append(x)
            elif sm[x] > sm[peaks[-1]]: peaks[-1] = x
    if len(peaks) >= 2:
        x1s, x2s = peaks[0], peaks[1]
    elif len(peaks) == 1:
        x1s = peaks[0]; x2s = min(ax1-20, x1s + (ax1-ax0)//3)
    else:
        x1s = ax0 + (ax1-ax0)//3; x2s = ax0 + 2*(ax1-ax0)//3
    y_a_old = axis_y + int(depth[x1s]); y_c_old = axis_y + int(depth[x2s])
    depth_a = max(20, y_a_old - axis_y)
    # подписи старых значений — шаблонный поиск около пиков
    lab1 = find_text_in_region(gray, ((x1s-150)/W, (axis_y-170)/H, (x1s+150)/W, (axis_y+30)/H), "164,5", 0.70)
    lab2 = find_text_in_region(gray, ((x2s-150)/W, (axis_y-300)/H, (x2s+150)/W, (axis_y-30)/H), "315,1", 0.70)
    # белый: полоса оси+профиль + боксы подписей
    d = ImageDraw.Draw(im)
    y0w = axis_y - 24
    y1w = max(y_a_old, y_c_old) + 46
    d.rectangle((ax0-12, y0w, ax1+12, y1w), fill=(255, 255, 255))
    for lb in (lab1, lab2):
        if lb:
            d.rectangle((lb[0]-PAD, lb[1]-PAD, lb[2]+PAD, lb[3]+PAD), fill=(255, 255, 255))
    BLACK = (0, 0, 0)
    # ось
    d.line([(ax0, axis_y), (ax1, axis_y)], fill=BLACK, width=3)
    # новая форма: A — максимум (87,2), C — 22,1/87,2
    depth_c = int(depth_a * (22.1/87.2))
    pD = (ax0, axis_y); pA = (x1s, axis_y + depth_a)
    pC = (x2s, axis_y + depth_c); pB = (ax1, axis_y)
    d.line([pD, pA, pC, pB], fill=BLACK, width=4, joint="curve")
    def prof_new(x):
        pts = [pD, pA, pC, pB]
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb and xb > xa:
                t = (x-xa)/(xb-xa)
                return int(ya + t*(yb-ya))
        return axis_y
    for x in range(ax0+3, ax1-2, 5):
        yy = prof_new(x)
        if yy > axis_y+2:
            d.line([(x, axis_y+1), (x, yy)], fill=BLACK, width=1)
    # штриховые линии секций (оси→профиль)
    for xs in (x1s, x2s):
        yy = axis_y; target = prof_new(xs)
        while yy < target:
            d.line([(xs, yy), (xs, min(yy+5, target))], fill=BLACK, width=1)
            yy += 9
    # «0» на концах
    size0 = max(12, int((y1w-y0w)*0))
    size0 = 17
    f0 = ImageFont.truetype(FONT_R, size0)
    for x in (ax0, ax1):
        bb = d.textbbox((0, 0), "0", font=f0)
        d.text((x-(bb[2]-bb[0])//2, axis_y-(bb[3]-bb[1])-4), "0", font=f0, fill=BLACK)
    # значения под пиками
    for (px, py, txt) in ((pA[0], pA[1], "87,2"), (pC[0], pC[1], "22,1")):
        size = max(14, int(depth_a*0.16))
        f = ImageFont.truetype(FONT_R, size)
        bb = d.textbbox((0, 0), txt, font=f)
        tw, th = bb[2]-bb[0], bb[3]-bb[1]
        tx = px - tw//2; ty = py + 8
        d.rectangle((tx-4, ty-2, tx+tw+4, ty+th+2), fill=(255, 255, 255))
        d.text((tx-bb[0], ty-bb[1]), txt, font=f, fill=BLACK)
    print(f"   ✓ эпюра: ось y={axis_y}, пики {x1s},{x2s}, подписи {bool(lab1)},{bool(lab2)}")
    return 1

# ---------- конфиги (ROI-доли по просмотренным картинкам) ----------

def patch_x2564(im, gray):
    """x2564 → v15 Рис3 «Редуктор в разрезе по осям валов» (calc2 p19):
    строка δ → «δ = 8 мм; подшипники 306 и 308» (ПЕРВОЙ), 408→306 ×2,
    309→308 ×2, 58→68, 59→65, 87→99, 124→138, 54→60. Нативные px-боксы."""
    n = 0
    n += op_box(im, (523, 1355, 1260, 1373), "δ = 8 мм; подшипники 306 и 308",
                label="δ-строка")
    for box, val, lb in [
        ((357, 18, 405, 38), "306", "408→306 TL"),
        ((1380, 18, 1428, 38), "306", "408→306 TR"),
        ((1494, 69, 1524, 88), "68", "58→68"),
        ((341, 449, 371, 468), "65", "59→65"),
        ((156, 594, 190, 615), "99", "87→99"),
        ((1495, 543, 1540, 562), "138", "124→138"),
        ((1482, 979, 1512, 998), "60", "54→60"),
        ((358, 1205, 403, 1224), "308", "309→308 BL"),
        ((1382, 1205, 1427, 1224), "308", "309→308 BR"),
    ]:
        n += op_box(im, box, val, label=lb)
    return n
def patch_x2842(im, gray):
    n = 0
    for box, new in [
        ((344, 81, 418, 104),  "1090"),     # Fрем 2350→1090
        ((878, 84, 951, 107),  "931"),      # F_г 2037→931
        ((565, 397, 639, 421), "932,6"),    # R_Ay 2546→932,6
        ((1215, 397, 1287, 421), "−157,4"), # R_By 1841→−157,4
    ]:
        n += op_box(im, box, new, label=new)
    n += redraw_epure_x2842(im, gray)
    n += op_box(im, (449, 820, 466, 848), "l1 = 80 мм", add=True, label="l1")
    n += op_box(im, (886, 820, 904, 848), "l2 = 140 мм", add=True, label="l2")
    return n

def patch_x2847(im, gray):
    n = 0
    for box, new in [
        ((878, 84, 951, 107),  "2557"),
        ((565, 397, 638, 421), "1278,5"),
        ((1213, 397, 1287, 421), "1278,5"),
        ((853, 738, 938, 764), "89,5"),
    ]:
        n += op_box(im, box, new, label=new)
    n += op_box(im, (449, 820, 466, 848), "l1 = 80 мм", add=True, label="l1")
    n += op_box(im, (886, 820, 904, 848), "l2 = 140 мм", add=True, label="l2")
    return n

def patch_x2861(im, gray):
    n = 0
    for box, new in [
        ((210, 130, 303, 159),  "1090"),
        ((522, 161, 615, 190),  "932,6"),
        ((798, 161, 890, 190),  "931"),
        ((1277, 132, 1369, 161), "2557"),
        ((1742, 161, 1833, 190), "−157,4"),
        ((524, 703, 568, 733),  "80"),    # l1 = 70
        ((1112, 701, 1181, 733), "140"),  # l2 = 200
        ((1175, 871, 1242, 901), "70"),   # l3 = 100
    ]:
        n += op_box(im, box, new, label=new)
    return n

def patch_x2968(im, gray):
    """x2968 (эпюра) → v15 Рис8 «Суммарный изгибающий момент» (calc2 p23):
    315,1→92,2 (пик C), 164,5→87,2 (точка A), l2/2 100→70 ×2.
    l1 = 80, «0», D/A/C/Б, ось — без изменений (v15 = 80)."""
    n = 0
    n += op_box(im, (973, 38, 1066, 65), "92,2", size=37, cx=1019,
                label="315,1→92,2")
    n += op_box(im, (523, 172, 615, 202), "87,2", size=37, cx=569,
                label="164,5→87,2")
    n += op_box(im, (522, 738, 557, 762), "80", size=33, cx=539,
                label="70→80 (l1)")
    n += op_box(im, (912, 738, 966, 762), "70", size=33, cx=939,
                label="100→70 #1")
    n += op_box(im, (1363, 738, 1417, 762), "70", size=33, cx=1390,
                label="100→70 #2")
    return n
def patch_x2925(im, gray):
    """x2925 (вал) → v15 Рис7 «Конструкция быстроходного вала» (calc2 p22):
    d₁ 35→25; «d₂ = d₃ = 40»→«d₂ = 30»; «d₄ = 45»→«dₐ₁ = 68»;
    «d₅ = 47»→«d₃ = 30»; отрезки 70→80, 47→30, 60→65, 27→30, 20→25;
    «10» ×2 — в v15 отсутствуют (white-out). Нативные px-боксы."""
    n = 0
    n += op_box(im, (399, 11, 437, 37), "25", label="35→25")
    n += op_box(im, (671, 11, 885, 42), "d₂ = 30", size=40, label="G2→d2=30")
    n += op_box(im, (1084, 11, 1210, 42), "dₐ₁ = 68", size=40, label="G3→da1=68")
    n += op_box(im, (1325, 11, 1452, 42), "d₃ = 30", size=40, label="G4→d3=30")
    for box, val in [
        ((355, 561, 395, 588), "80"),
        ((758, 562, 798, 588), "30"),
        ((1128, 561, 1168, 588), "65"),
        ((1497, 561, 1537, 588), "30"),
        ((1659, 561, 1700, 588), "25"),
    ]:
        n += op_box(im, box, val, label=val)
    for box in [(1374, 475, 1406, 498), (1767, 545, 1800, 568)]:
        n += op_box(im, box, "", label="удалить «10»")
    return n
def patch_x3289(im, gray):
    n = 0
    for box, new in [
        ((885, 84, 959, 107),   "2557"),
        ((575, 397, 649, 421),  "1278,5"),
        ((1217, 397, 1290, 421), "1278,5"),
        ((859, 738, 945, 764),  "102,3"),
    ]:
        n += op_box(im, box, new, label=new)
    n += op_box(im, (452, 820, 469, 848), "l1 = 90 мм", add=True, label="l1")
    n += op_box(im, (893, 820, 910, 848), "l2 = 160 мм", add=True, label="l2")
    return n

def patch_x3316(im, gray):
    n = 0
    for box, new in [
        ((184, 131, 276, 161),   "2470"),
        ((519, 161, 612, 190),   "−924"),
        ((795, 161, 887, 190),   "931"),
        ((1274, 132, 1366, 161), "2557"),
        ((1738, 161, 1831, 190), "4325"),
        ((510, 704, 552, 733),   "90"),    # l1 = 75
        ((1109, 701, 1177, 733), "160"),   # l2 = 200
        ((1172, 872, 1239, 901), "80"),    # l3 = 100
    ]:
        n += op_box(im, box, new, label=new)
    return n

def find_src(xref):
    for ext in ("png", "jpeg", "jpg"):
        p = f"figures/xref/x{xref}.{ext}"
        if os.path.exists(p): return p
    raise FileNotFoundError(xref)

JOBS = [
    (2564, patch_x2564), (2842, patch_x2842), (2847, patch_x2847),
    (2861, patch_x2861), (2968, patch_x2968), (2925, patch_x2925),
    (3289, patch_x3289), (3316, patch_x3316),
]

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    src = find_src(479)
    Image.open(src).convert("RGB").save(f"{OUT_DIR}/x479.png")
    print("x479 скопирован (без патча)")
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    for xref, fn in JOBS:
        if only and str(xref) not in only: continue
        src = find_src(xref)
        im = Image.open(src).convert("RGB")
        gray = np.array(im.convert("L"))
        print(f"x{xref} ({im.size}) → {fn.__name__}")
        n = fn(im, gray)
        out = f"{OUT_DIR}/x{xref}.png"
        im.save(out)
        print(f"   операций: {n} → {out}")

if __name__ == "__main__":
    main()
