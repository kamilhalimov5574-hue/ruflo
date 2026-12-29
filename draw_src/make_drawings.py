# -*- coding: utf-8 -*-
"""Чертежи привода (вариант 2): схемы нагружения валов, реакции опор,
эпюры изгибающих и крутящих моментов, уточнённая компоновка редуктора.
Данные взяты из курсовой работы «Привод ленточного транспортера для зерна».
"""
import math
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle, FancyArrowPatch

OUT = '/home/user/ruflo/chertezhi'

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'font.size': 11,
    'axes.linewidth': 1.1,
    'svg.fonttype': 'none',
})

C_FORCE = '#B22222'   # внешние силы
C_REACT = '#1F4E9C'   # реакции опор
C_TORQ  = '#1F7A33'   # моменты (T)
C_MOM   = '#000000'
MINUS = '\u2212'

# ------------------------------------------------------------------ данные
# Вал II (быстроходный): шкив на консоли слева (eрем=60), шестерня посередине
F = dict(
    T=40.07, e=60.0, L=180.0, xg=90.0,
    Fp=963.9, Ft=1311.9, Fr=486.2, Fa=251.3,
    RAy=1941.2, RBy=334.7, RAz=243.1, RBz=243.1,
    FrA=1956.4, FrB=413.7,
)
# Вал III (тихоходный): звёздочка на консоли слева (eц=70), колесо посередине
S = dict(
    T=136.61, e=70.0, L=200.0, xg=100.0,
    Fp=1850.5, Ft=1311.9, Fr=486.2, Fa=251.3,
    RAy=3154.1, RBy=8.3, RAz=243.1, RBz=243.1,
    FrA=3163.5, FrB=243.2,
)

def fmt(v, nd=1):
    return f'{v:.{nd}f}'.replace('-', MINUS).replace('.', ',')

# точные функции моментов (x в мм, моменты в Н·м)
def My_fast(x):
    if x <= -60: return 0.0
    if x <= 0:   return -963.9 * (x + 60) / 1000.0
    if x <= 90:  return -57.834 + 977.25 * x / 1000.0
    return 334.65 * (180.0 - x) / 1000.0

def Mz_fast(x):
    if x < 0 or x > 180: return 0.0
    if x <= 90: return 243.1 * x / 1000.0
    return 243.1 * (180.0 - x) / 1000.0

def My_slow(x):
    if x <= -70: return 0.0
    if x <= 0:   return -1850.5 * (x + 70) / 1000.0
    if x <= 100: return -129.535 + 1303.625 * x / 1000.0
    return 8.275 * (200.0 - x) / 1000.0

def Mz_slow(x):
    if x < 0 or x > 200: return 0.0
    if x <= 100: return 243.1 * x / 1000.0
    return 243.1 * (200.0 - x) / 1000.0

# контрольные значения (печать для проверки)
print('--- контроль моментов ---')
print('fast: My(A)=%.2f  My(G)=%.2f  Mz(G)=%.2f  Msum(A)=%.2f  Msum(G)=%.2f' % (
    My_fast(0), My_fast(90), Mz_fast(90),
    math.hypot(My_fast(0), Mz_fast(0)), math.hypot(My_fast(90), Mz_fast(90))))
print('fast: My(B)=%.4f  RAy+RBy-Fp-Ft=%.2f' % (My_fast(180), F['RAy']+F['RBy']-F['Fp']-F['Ft']))
print('slow: My(A)=%.2f  My(G)=%.2f  Mz(G)=%.2f  Msum(A)=%.2f  Msum(G)=%.2f' % (
    My_slow(0), My_slow(100), Mz_slow(100),
    math.hypot(My_slow(0), Mz_slow(0)), math.hypot(My_slow(100), Mz_slow(100))))
print('slow: My(B)=%.4f  RAy+RBy-Fp-Ft=%.2f' % (My_slow(200), S['RAy']+S['RBy']-S['Fp']-S['Ft']))

# ------------------------------------------------------------- примитивы
def arrow(ax, p0, p1, color, lw=2.2, ms=17, ls='-'):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=ms,
                 color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0, zorder=8))

def dim(ax, x0, x1, y, text, fs=10, dy=1.2):
    ax.annotate('', (x0, y), (x1, y),
                arrowprops=dict(arrowstyle='<|-|>', mutation_scale=10, color='k', lw=1.0),
                zorder=8)
    ax.text((x0 + x1) / 2, y + dy, text, ha='center', va='bottom', fontsize=fs, zorder=9)

def vdim(ax, y0, y1, x, text, fs=10, dx=1.2, rot=90):
    ax.annotate('', (x, y0), (x, y1),
                arrowprops=dict(arrowstyle='<|-|>', mutation_scale=10, color='k', lw=1.0),
                zorder=8)
    ax.text(x + dx, (y0 + y1) / 2, text, ha='left', va='center', fontsize=fs,
            rotation=rot, zorder=9)

def support(ax, x, y, s=7.0, roller=False):
    """Шарнирная опора: треугольник (roller=True — на катках), штриховка."""
    base = y - 1.5 * s
    ax.add_patch(Polygon([[x, y], [x - s, base], [x + s, base]], fill=False,
                         lw=1.5, color='k', zorder=7))
    if roller:
        r = 0.45 * s
        ax.add_patch(Circle((x, base - r), r, fill=False, lw=1.5, color='k', zorder=7))
        base = base - 2 * r
    for xx in np.arange(x - s - 3, x + s + 1, 3.6):
        ax.plot([xx + 3.2, xx], [base - 3.2, base], color='k', lw=0.9, zorder=7)

def torque_arrow(ax, cx, cy, r, rad=0.55):
    """Стрелка момента вокруг оси вала (дуга сверху)."""
    p0 = (cx - 0.71 * r, cy + 0.71 * r)
    p1 = (cx + 0.71 * r, cy + 0.71 * r)
    ax.add_patch(FancyArrowPatch(p0, p1, connectionstyle=f'arc3,rad={rad}',
                 arrowstyle='-|>', mutation_scale=15, color=C_TORQ, lw=1.9,
                 shrinkA=0, shrinkB=0, zorder=8))

def leader(ax, xy_from, xy_to, text, fs=10, ha='left', va='center'):
    ax.plot([xy_from[0], xy_to[0]], [xy_from[1], xy_to[1]], color='0.35', lw=0.9, zorder=6)
    ax.text(xy_to[0] + (2 if ha == 'left' else -2), xy_to[1], text, fontsize=fs,
            ha=ha, va=va, zorder=9)

def triad(ax, x, y):
    arrow(ax, (x, y), (x + 26, y), 'k', lw=1.3, ms=11)
    arrow(ax, (x, y), (x, y + 26), 'k', lw=1.3, ms=11)
    arrow(ax, (x, y), (x - 18, y - 18), 'k', lw=1.3, ms=11)
    ax.text(x + 27, y - 1, 'x', fontsize=11, style='italic', ha='left', va='center')
    ax.text(x - 2, y + 28, 'y', fontsize=11, style='italic', ha='center', va='bottom')
    ax.text(x - 21, y - 21, 'z', fontsize=11, style='italic', ha='right', va='top')

# ===================================================== СХЕМА НАГРУЖЕНИЯ ВАЛА
def support2(ax, x, y, s=8.0, roller=False):
    """Опора на схеме: флажок под валом (треугольник или каток)."""
    base = y - 1.4 * s
    ax.plot([x - s, x, x + s], [base, y, base], color='k', lw=1.4, zorder=7)
    ax.plot([x - s, x + s], [base, base], color='k', lw=1.4, zorder=7)
    if roller:
        r = 0.4 * s
        ax.add_patch(Circle((x, base - r), r, fill=False, lw=1.3, color='k', zorder=7))
        base = base - 2 * r
    for xx in np.arange(x - s - 3.5, x + s - 0.5, 3.5):
        ax.plot([xx + 3.0, xx], [base - 3.0, base], color='k', lw=0.8, zorder=7)

def scheme_figure(d, shaft, fname, caption):
    """shaft: 'fast' | 'slow'"""
    e, L, xg = d['e'], d['L'], d['xg']
    is_fast = shaft == 'fast'
    el_name = 'Ш' if is_fast else 'З'
    gear_label = 'шестерня z=24' if is_fast else 'колесо z=86'
    label_force = 'Fрем' if is_fast else 'Fц'
    xmin, xmax = -e - 40, L + 62

    fig = plt.figure(figsize=(11.5, 11.6))
    gs = fig.add_gridspec(4, 1, height_ratios=[1.55, 1.22, 1.22, 0.16],
                          left=0.10, right=0.92, top=0.968, bottom=0.048,
                          hspace=0.13)
    axA = fig.add_subplot(gs[0]); axB = fig.add_subplot(gs[1])
    axC = fig.add_subplot(gs[2]); axD = fig.add_subplot(gs[3])
    for ax in (axA, axB, axC):
        ax.set_xlim(xmin, xmax)
        ax.set_xticks([]); ax.set_yticks([])
        for s_ in ax.spines.values():
            s_.set_visible(False)

    # ---------------- панель А: пространственная схема
    axA.set_ylim(-92, 118)
    axA.plot([xmin + 6, xmax - 4], [0, 0], color='k', lw=2.8, zorder=4)
    # консольный элемент (шкив / звёздочка)
    axA.add_patch(Circle((-e, 0), 16, fc='white', ec='k', lw=1.4, zorder=5))
    axA.add_patch(Circle((-e, 0), 5.5, fc='white', ec='k', lw=1.0, zorder=6))
    axA.plot([-e - 16, -e + 16], [0, 0], color='k', lw=0.7, zorder=6)
    axA.plot([-e, -e], [-16, 16], color='k', lw=0.7, zorder=6)
    axA.text(-e, -40, el_name, ha='center', fontsize=12, style='italic', zorder=9)
    # зубчатое колесо
    axA.add_patch(Rectangle((xg - 10.5, -22), 21, 44, fc='white', ec='k', lw=1.4, zorder=5))
    axA.text(xg + 14, 30, gear_label, ha='left', fontsize=10.5, zorder=9)
    # опоры
    support2(axA, 0, -6, roller=False)
    support2(axA, L, -6, roller=True)
    axA.text(0, -33, 'A', ha='center', fontsize=12, style='italic')
    axA.text(L, -33, 'B', ha='center', fontsize=12, style='italic')
    # силы вертикальной плоскости
    arrow(axA, (-e, 62), (-e, 20), C_FORCE)
    axA.text(-e, 68, f'{label_force} = {fmt(d["Fp"])} Н', ha='center', fontsize=10.5, color=C_FORCE)
    arrow(axA, (xg, 62), (xg, 26), C_FORCE)
    axA.text(xg + 5, 68, f'Ft = {fmt(d["Ft"])} Н', ha='left', fontsize=10.5, color=C_FORCE)
    # горизонтальная плоскость: Fr (из шестерни в сторону +z)
    arrow(axA, (xg + 2, 0), (xg + 30, 0), C_FORCE)
    axA.text(xg + 32, 10, f'Fr = {fmt(d["Fr"])} Н', ha='left', va='center',
             fontsize=10.5, color=C_FORCE)
    # осевая сила Fa (в сторону −x вдоль вала)
    arrow(axA, (xg - 2, -34), (xg - 34, -34), C_FORCE)
    axA.text(xg - 36, -34, f'Fa = {fmt(d["Fa"])} Н', ha='right', va='center',
             fontsize=10.5, color=C_FORCE)
    # реакции вертикальной плоскости
    arrow(axA, (0, -56), (0, -9), C_REACT)
    axA.text(5, -50, f'RAy = {fmt(d["RAy"])} Н', ha='left', fontsize=10.5, color=C_REACT)
    arrow(axA, (L, -56), (L, -9), C_REACT)
    axA.text(L + 5, -50, f'RBy = {fmt(d["RBy"])} Н', ha='left', fontsize=10.5, color=C_REACT)
    # моменты T
    torque_arrow(axA, -e, 1, 23, rad=0.55)
    axA.text(-e - 24, 44, f'T = {fmt(d["T"], 2)} Н·м', ha='right', fontsize=10.5, color=C_TORQ)
    torque_arrow(axA, xg, 1, 18, rad=0.55)
    axA.text(xg - 34, 52, f'T = {fmt(d["T"], 2)} Н·м', ha='right', fontsize=10.5, color=C_TORQ)
    # оси координат
    triad(axA, L + 4, 88)
    # размеры
    yd = -76
    dim(axA, -e, 0, yd, f'e{"рем" if is_fast else "ц"}={fmt(e, 0)}')
    dim(axA, 0, xg, yd, fmt(xg, 0))
    dim(axA, xg, L, yd, fmt(L - xg, 0))

    # ---------------- панель B: вертикальная плоскость yOx
    axB.set_ylim(-86, 92)
    axB.plot([xmin + 6, xmax - 4], [0, 0], color='k', lw=2.4, zorder=4)
    support2(axB, 0, -5, roller=False); support2(axB, L, -5, roller=True)
    axB.text(0, -33, 'A', ha='center', fontsize=12, style='italic')
    axB.text(L, -33, 'B', ha='center', fontsize=12, style='italic')
    axB.text(xmin + 2, 78, 'а) вертикальная плоскость yOx', ha='left',
             fontsize=12, fontweight='bold')
    arrow(axB, (-e, 52), (-e, 8), C_FORCE)
    axB.text(-e - 6, 58, f'{label_force} = {fmt(d["Fp"])} Н', ha='right', fontsize=10.5, color=C_FORCE)
    arrow(axB, (xg, 52), (xg, 8), C_FORCE)
    axB.text(xg + 6, 58, f'Ft = {fmt(d["Ft"])} Н', ha='left', fontsize=10.5, color=C_FORCE)
    arrow(axB, (0, -52), (0, -8), C_REACT)
    axB.text(5, -46, f'RAy = {fmt(d["RAy"])} Н', ha='left', fontsize=10.5, color=C_REACT)
    arrow(axB, (L, -52), (L, -8), C_REACT)
    axB.text(L + 5, -46, f'RBy = {fmt(d["RBy"])} Н', ha='left', fontsize=10.5, color=C_REACT)
    eq = (f'RBy = (Ft·xG {MINUS} {label_force}·e)/L = {fmt(d["RBy"])} Н\n'
          f'RAy = {label_force} + Ft {MINUS} RBy = {fmt(d["RAy"])} Н')
    axB.text(xmax - 2, 88, eq, ha='right', va='top', fontsize=10, color='0.15',
             bbox=dict(fc='#F2F2F2', ec='0.6', lw=0.8, boxstyle='round,pad=0.4'))

    # ---------------- панель C: горизонтальная плоскость zOx
    axC.set_ylim(-96, 92)
    axC.plot([xmin + 6, xmax - 4], [0, 0], color='k', lw=2.4, zorder=4)
    support2(axC, 0, -5, roller=False); support2(axC, L, -5, roller=True)
    axC.text(0, -33, 'A', ha='center', fontsize=12, style='italic')
    axC.text(L, -33, 'B', ha='center', fontsize=12, style='italic')
    axC.text(xmin + 2, 78, 'б) горизонтальная плоскость zOx', ha='left',
             fontsize=12, fontweight='bold')
    axC.plot([xg, xg], [0, 14], color=C_FORCE, lw=1.2, zorder=6)
    arrow(axC, (xg, 14), (xg + 30, 14), C_FORCE)
    axC.text(xg + 32, 14, f'Fr = {fmt(d["Fr"])} Н', ha='left', va='center',
             fontsize=10.5, color=C_FORCE)
    axC.plot([0, 0], [0, -14], color=C_REACT, lw=1.2, zorder=6)
    arrow(axC, (30, -14), (2, -14), C_REACT)
    axC.text(32, -14, f'RAz = {fmt(d["RAz"])} Н', ha='left', va='center',
             fontsize=10.5, color=C_REACT)
    axC.plot([L, L], [0, -14], color=C_REACT, lw=1.2, zorder=6)
    arrow(axC, (L + 28, -14), (L + 2, -14), C_REACT)
    axC.text(L + 30, -14, f'RBz = {fmt(d["RBz"])} Н', ha='left', va='center',
             fontsize=10.5, color=C_REACT)
    note = (f'Полные реакции опор:\n'
            f'FrA = √(RAy² + RAz²) = √({fmt(d["RAy"], 1)}² + {fmt(d["RAz"], 1)}²) = {fmt(d["FrA"])} Н\n'
            f'FrB = √(RBy² + RBz²) = √({fmt(d["RBy"], 1)}² + {fmt(d["RBz"], 1)}²) = {fmt(d["FrB"])} Н')
    axC.text(xmin + 2, -44, note, ha='left', va='top', fontsize=10, color='0.15',
             bbox=dict(fc='#F2F2F2', ec='0.6', lw=0.8, boxstyle='round,pad=0.4'))

    # ---------------- панель D: точки и размеры
    axD.set_ylim(0, 1)
    stations = [(-e, el_name), (0, 'A'), (xg, 'G'), (L, 'B')]
    for (sx, lbl) in stations:
        axD.plot([sx, sx], [0.80, 0.92], color='0.45', lw=0.9)
        axD.text(sx, 0.94, lbl, ha='center', va='bottom', fontsize=12, style='italic')
    y_dim = 0.30
    pairs = [(-e, 0, fmt(e, 0)), (0, xg, fmt(xg, 0)), (xg, L, fmt(L - xg, 0))]
    for (a, b, t) in pairs:
        axD.annotate('', (a, y_dim), (b, y_dim),
                     arrowprops=dict(arrowstyle='<|-|>', mutation_scale=9, color='k', lw=1.0))
        axD.text((a + b) / 2, y_dim + 0.13, t, ha='center', va='bottom', fontsize=10)
    axD.axis('off')

    fig.text(0.5, 0.988, f'Вал {"II (быстроходный)" if is_fast else "III (тихоходный)"} — схема нагружения и реакции опор',
             ha='center', fontsize=13.5, fontweight='bold')
    fig.text(0.5, 0.012, caption, ha='center', fontsize=11.5)
    fig.savefig(f'{OUT}/{fname}', dpi=200, facecolor='white')
    plt.close(fig)
    print('saved', fname)

# ============================================================== ЭПЮРЫ
def epyury_figure(My, Mz, T, x0, stations, fname, caption, shaft_name, T_val):
    """stations: [(x, 'метка'), ...]; My/Mz — функции"""
    x1 = stations[-1][0]
    xs = np.linspace(x0 - 4, x1 + 4, 1200)
    Myv = np.array([My(x) for x in xs])
    Mzv = np.array([Mz(x) for x in xs])
    Msv = np.hypot(Myv, Mzv)
    Tv = np.where((xs >= x0) & (xs <= stations[2][0]), T_val, 0.0)

    fig, axes = plt.subplots(5, 1, figsize=(11.8, 12.2), sharex=True,
                             gridspec_kw=dict(height_ratios=[1.6, 1.3, 1.5, 1.0, 0.42],
                                              hspace=0.16))
    axMy, axMz, axMs, axT, axD = axes

    def style(ax):
        ax.axhline(0, color='k', lw=1.0)
        for (sx, _lbl) in stations:
            ax.axvline(sx, color='0.55', lw=0.8, ls=(0, (4, 3)), zorder=1)
        ax.spines[['top', 'right', 'left', 'bottom']].set_visible(False)
        ax.set_yticks([])
        ax.set_xlim(stations[0][0] - 30, stations[-1][0] + 30)

    # --- My
    style(axMy)
    axMy.plot(xs, Myv, color='k', lw=1.8, zorder=5)
    axMy.fill_between(xs, Myv, 0, color='0.82', alpha=0.75, zorder=2)
    yA = My(0.0); yG = My(stations[2][0])
    axMy.annotate(fmt(yA), (0, yA), textcoords='offset points', xytext=(10, -14),
                  fontsize=11, color='k')
    axMy.annotate('+' + fmt(yG), (stations[2][0], yG), textcoords='offset points',
                  xytext=(6, 8), fontsize=11, color='k')
    axMy.text(0.008, 0.90, 'My, Н·м  (вертикальная плоскость)', transform=axMy.transAxes,
              fontsize=11.5, fontweight='bold', va='top')
    m = max(abs(Myv.min()), abs(Myv.max()))
    axMy.set_ylim(-m * 1.32, m * 1.5)

    # --- Mz
    style(axMz)
    axMz.plot(xs, Mzv, color='k', lw=1.8, zorder=5)
    axMz.fill_between(xs, Mzv, 0, color='0.82', alpha=0.75, zorder=2)
    zG = Mz(stations[2][0])
    axMz.annotate('+' + fmt(zG), (stations[2][0], zG), textcoords='offset points',
                  xytext=(6, 8), fontsize=11, color='k')
    axMz.text(0.008, 0.90, 'Mz, Н·м  (горизонтальная плоскость)', transform=axMz.transAxes,
              fontsize=11.5, fontweight='bold', va='top')
    axMz.set_ylim(-zG * 0.5, zG * 1.55)

    # --- Msum
    style(axMs)
    axMs.plot(xs, Msv, color='k', lw=1.8, zorder=5)
    axMs.fill_between(xs, Msv, 0, color='0.82', alpha=0.75, zorder=2)
    sA = math.hypot(My(0.0), Mz(0.0)); sG = math.hypot(My(stations[2][0]), Mz(stations[2][0]))
    axMs.annotate(fmt(sA), (0, sA), textcoords='offset points', xytext=(8, 8),
                  fontsize=11, color='k')
    axMs.annotate(fmt(sG), (stations[2][0], sG), textcoords='offset points',
                  xytext=(8, 8), fontsize=11, color='k')
    axMs.text(0.008, 0.92, 'MΣ = √(My² + Mz²), Н·м', transform=axMs.transAxes,
              fontsize=11.5, fontweight='bold', va='top')
    axMs.set_ylim(0, Msv.max() * 1.45)

    # --- T
    style(axT)
    axT.plot(xs, Tv, color='k', lw=1.8, zorder=5)
    axT.fill_between(xs, Tv, 0, color='0.82', alpha=0.75, zorder=2)
    axT.plot([stations[2][0], stations[2][0]], [T_val, 0], color='k', lw=1.4, zorder=5)
    xm = (stations[0][0] + stations[2][0]) / 2
    axT.text(xm, T_val / 2, f'T = {fmt(T_val, 2)} Н·м', ha='center', va='center', fontsize=11)
    axT.text(0.008, 0.90, 'T, Н·м  (крутящий момент)', transform=axT.transAxes,
             fontsize=11.5, fontweight='bold', va='top')
    axT.set_ylim(-T_val * 0.55, T_val * 1.45)

    # --- станции и размеры
    axD.set_ylim(0, 1)
    for (sx, lbl) in stations:
        axD.axvline(sx, color='0.55', lw=0.8, ls=(0, (4, 3)))
        axD.text(sx, 0.86, lbl, ha='center', va='top', fontsize=11.5, style='italic')
    y_dim = 0.30
    pairs = [(stations[0][0], stations[1][0], f'{fmt(stations[1][0]-stations[0][0],0)}'),
             (stations[1][0], stations[2][0], fmt(stations[2][0]-stations[1][0], 0)),
             (stations[2][0], stations[3][0], fmt(stations[3][0]-stations[2][0], 0))]
    for (a, b, t) in pairs:
        axD.annotate('', (a, y_dim), (b, y_dim),
                     arrowprops=dict(arrowstyle='<|-|>', mutation_scale=9, color='k', lw=1.0))
        axD.text((a + b) / 2, y_dim + 0.10, t, ha='center', va='bottom', fontsize=10)
    axD.axis('off')

    axes[0].text(0.5, 1.10, f'Эпюры изгибающих и крутящих моментов — {shaft_name}',
                 transform=axes[0].transAxes, ha='center', fontsize=13.5, fontweight='bold')
    fig.text(0.5, 0.006, caption, ha='center', fontsize=12.5)
    fig.savefig(f'{OUT}/{fname}', dpi=200, facecolor='white')
    plt.close(fig)
    print('saved', fname)

# ======================================================== КОМПОНОВКА
def komponovka_figure():
    fig, ax = plt.subplots(figsize=(13.0, 9.3))
    fig.subplots_adjust(left=0.008, right=0.992, top=0.975, bottom=0.055)
    ax.set_xlim(-415, 280)
    ax.set_ylim(-246, 165)
    ax.set_aspect('equal')
    ax.axis('off')

    HATCH = '////'

    # осевые линии
    for y in (70, -70):
        ax.plot([-215, 205], [y, y], color='k', lw=0.7, ls=(0, (9, 3, 1.5, 3)), zorder=2)
    ax.plot([0, 0], [-215, 150], color='k', lw=0.7, ls=(0, (9, 3, 1.5, 3)), zorder=2)

    # --- корпус (наружный контур, внутренняя полость, штриховка стен)
    ax.add_patch(Rectangle((-128, -198), 256, 317, fc='white', ec='k', lw=1.7, zorder=3))
    ax.add_patch(Rectangle((-120, -190), 240, 301, fc='white', ec='k', lw=1.2, zorder=4))
    walls = [
        Rectangle((-120, 111), 240, 8, fc='white', ec='none', hatch=HATCH, zorder=4),
        Rectangle((-120, -198), 240, 8, fc='white', ec='none', hatch=HATCH, zorder=4),
        Rectangle((-128, -190), 8, 301, fc='white', ec='none', hatch=HATCH, zorder=4),
        Rectangle((120, -190), 8, 301, fc='white', ec='none', hatch=HATCH, zorder=4),
    ]
    for w in walls:
        ax.add_patch(w)
    # линия разъёма
    ax.plot([-140, 140], [0, 0], color='k', lw=0.8, ls=(0, (9, 3, 1.5, 3)), zorder=5)
    # фланец пояса (b=12)
    ax.add_patch(Rectangle((-140, -6), 280, 12, fc='white', ec='k', lw=1.4, hatch=HATCH, zorder=5))
    # фундаментные лапы (p=20)
    ax.add_patch(Rectangle((-160, -218), 320, 20, fc='white', ec='k', lw=1.4, hatch=HATCH, zorder=5))

    # --- колесо (z=86) на тихоходном валу
    ax.add_patch(Rectangle((-22, -181.95), 44, 223.91, fc='white', ec='k', lw=1.4, zorder=6))
    ax.add_patch(Rectangle((-15, -104), 30, 68, fc='white', ec='k', lw=1.2, zorder=7))  # ступица
    # --- шестерня (z=24, вал-шестерня)
    ax.add_patch(Rectangle((-24.5, 36.95), 49, 66.1, fc='white', ec='k', lw=1.4, zorder=8))

    # --- тихоходный вал (d=40, посадка колеса d=45)
    ax.add_patch(Rectangle((-160, -90), 145, 40, fc='white', ec='k', lw=1.2, zorder=8))
    ax.add_patch(Rectangle((-24, -92.5), 48, 45, fc='white', ec='k', lw=1.2, zorder=9))
    ax.add_patch(Rectangle((24, -90), 96, 40, fc='white', ec='k', lw=1.2, zorder=8))
    # --- быстроходный вал (d=22 выход, шейки d=35, вал-шестерня)
    ax.add_patch(Rectangle((-165, 59), 45, 22, fc='white', ec='k', lw=1.2, zorder=8))
    ax.add_patch(Rectangle((-120, 52.5), 95.5, 35, fc='white', ec='k', lw=1.2, zorder=8))
    ax.add_patch(Rectangle((24.5, 52.5), 95.5, 35, fc='white', ec='k', lw=1.2, zorder=8))

    # --- подшипники (коробки с диагоналями)
    def bearing(x, y, w, h):
        ax.add_patch(Rectangle((x - w / 2, y - h / 2), w, h, fc='white', ec='k', lw=1.4, zorder=9))
        ax.plot([x - w / 2, x + w / 2], [y - h / 2, y + h / 2], color='k', lw=0.9, zorder=10)
        ax.plot([x - w / 2, x + w / 2], [y + h / 2, y - h / 2], color='k', lw=0.9, zorder=10)
    bearing(-90, 70, 17, 72)   # 207
    bearing(90, 70, 17, 72)    # 207
    bearing(-100, -70, 18, 80) # 208
    bearing(100, -70, 18, 80)  # 208

    # --- шкив на консоли быстроходного вала (eрем=60 → центр при x=-150)
    ax.add_patch(Rectangle((-165, 12), 30, 116, fc='white', ec='k', lw=1.5, zorder=10))
    ax.plot([-160, -160], [12, 128], color='k', lw=0.8, zorder=11)
    ax.plot([-140, -140], [12, 128], color='k', lw=0.8, zorder=11)
    # --- звёздочка на консоли тихоходного вала (eц=70 → центр при x=-170)
    ax.add_patch(Rectangle((-187, -154), 34, 168, fc='white', ec='k', lw=1.5, zorder=9))
    ax.plot([-182, -182], [-154, 14], color='k', lw=0.8, zorder=10)
    ax.plot([-158, -158], [-154, 14], color='k', lw=0.8, zorder=10)
    # зубья звёздочки
    for yy in np.arange(-154 + 6, 14 - 3, 12.7):
        ax.plot([-187, -190], [yy, yy + 4], color='k', lw=1.0, zorder=10)

    # --- болты
    for bx in (-124, 124):
        ax.add_patch(Circle((bx, 0), 6, fc='white', ec='k', lw=1.3, zorder=11))
        ax.plot([bx - 6, bx + 6], [0, 0], color='k', lw=0.8, zorder=12)
        ax.plot([bx, bx], [-6, 6], color='k', lw=0.8, zorder=12)
    for bx in (-148, 148):
        ax.add_patch(Rectangle((bx - 7, -215), 14, 14, fc='white', ec='k', lw=1.3, zorder=11))
        ax.plot([bx - 7, bx + 7], [-215, -201], color='k', lw=0.8, zorder=12)
        ax.plot([bx - 7, bx + 7], [-201, -215], color='k', lw=0.8, zorder=12)

    # --- размеры (верх — быстроходный вал, низ — тихоходный)
    yd1 = 138
    dim(ax, -150, -90, yd1, 'eрем=60')
    dim(ax, -90, 0, yd1, '90')
    dim(ax, 0, 90, yd1, '90')
    yd2 = -236
    dim(ax, -170, -100, yd2, 'eц=70')
    dim(ax, -100, 0, yd2, '100')
    dim(ax, 0, 100, yd2, '100')
    vdim(ax, 70, -70, 236, 'aw=140', dx=4)

    # --- выноски и малые размеры
    leader(ax, (-165, 55), (-300, 55), 'Шкив ременной\nпередачи (шпонка\n6×6×36)', fs=9.5, ha='right')
    leader(ax, (-187, -100), (-300, -150), 'Звёздочка цепной\nпередачи (шпонка\n12×8×50)', fs=9.5, ha='right')
    leader(ax, (5, 95), (158, 148), 'Шестерня z=24, b₁=49\n(вал-шестерня)', fs=9.5, ha='left')
    leader(ax, (14, -150), (145, -170), 'Колесо z=86, b₂=44\n(шпонка 14×9×40)', fs=9.5, ha='left')
    leader(ax, (98, 70), (196, 62), 'Подшипник 207\n(35×72×17)', fs=9.5, ha='left')
    leader(ax, (108, -70), (196, -80), 'Подшипник 208\n(40×80×18)', fs=9.5, ha='left')
    leader(ax, (130, 0), (185, 24), 'Болт M12', fs=9.5, ha='left')
    leader(ax, (155, -208), (193, -196), 'Болт M16\n(фундаментный)', fs=9.5, ha='left')
    leader(ax, (120, 115), (170, 122), 'δ=8', fs=9.5, ha='left')
    leader(ax, (140, 0), (188, -18), 'b=12', fs=9.5, ha='left')
    leader(ax, (168, -208), (190, -224), 'p=20', fs=9.5, ha='left')

    fig.suptitle('Уточнённая компоновка редуктора (разрез по осям валов)',
                 fontsize=15, fontweight='bold', y=0.993)
    fig.text(0.5, 0.030, 'Рисунок 5 — Уточнённая компоновка редуктора: δ=8 мм; δ₁=6 мм; '
             'фланец пояса b=12 мм; лапы p=20 мм;\nболты M16 (фундаментные), M12 (у разъёма); '
             'межосевое расстояние aw=140 мм', ha='center', fontsize=11)
    fig.savefig(f'{OUT}/fig5_komponovka.png', dpi=200, facecolor='white')
    plt.close(fig)
    print('saved fig5')

# =================================================================== запуск
scheme_figure(F, 'fast', 'fig1_val2_shema_nagruzheniya.png',
              'Рисунок 1 — Схема нагружения быстроходного вала (вал II) и реакции опор')
epyury_figure(My_fast, Mz_fast, None, -60,
              [(-60, 'Ш'), (0, 'A'), (90, 'G'), (180, 'B')],
              'fig2_val2_epyury.png',
              'Рисунок 2 — Эпюры изгибающих и крутящих моментов быстроходного вала (вал II)',
              'вал II (быстроходный)', 40.07)
scheme_figure(S, 'slow', 'fig3_val3_shema_nagruzheniya.png',
              'Рисунок 3 — Схема нагружения тихоходного вала (вал III) и реакции опор')
epyury_figure(My_slow, Mz_slow, None, -70,
              [(-70, 'З'), (0, 'A'), (100, 'G'), (200, 'B')],
              'fig4_val3_epyury.png',
              'Рисунок 4 — Эпюры изгибающих и крутящих моментов тихоходного вала (вал III)',
              'вал III (тихоходный)', 136.61)
komponovka_figure()
print('ALL DONE')
