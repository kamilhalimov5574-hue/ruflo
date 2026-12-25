#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Корректный рендер DXF -> PDF/PNG через matplotlib (учитывает halign/valign, linetype)."""
import ezdxf, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import os

OUT = os.path.dirname(os.path.abspath(__file__))

def render(dxf_path, pdf_path, png_path, W, H):
    doc = ezdxf.readfile(dxf_path)
    msp = doc.modelspace()
    fig_w_in = W / 25.4
    fig_h_in = H / 25.4
    fig = plt.figure(figsize=(fig_w_in, fig_h_in))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H)
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_facecolor("white"); fig.patch.set_facecolor("white")
    mm_to_pt = 72.0 / 25.4  # 1 mm in points at this figsize (axes fills figure)
    # Actually: figure width in points = fig_w_in*72, data width W mm => 1mm = fig_w_in*72/W pt = 72/25.4
    for e in msp:
        layer = e.dxf.get("layer", "0")
        lw_mm = e.dxf.get("lineweight", 25) / 100.0 if e.dxf.hasattr("lineweight") else 0.25
        lw = max(0.3, lw_mm * mm_to_pt * 0.6)
        ls = "-"
        if layer == "CENTER":
            ls = (0, (6, 2, 1, 2, 1, 2))
        elif layer == "HIDDEN":
            ls = (0, (3, 2))
        color = "black"
        if e.dxftype() == "LINE":
            s = e.dxf.start; en = e.dxf.end
            ax.plot([s.x, en.x], [s.y, en.y], color=color, lw=lw, linestyle=ls, solid_capstyle="round")
        elif e.dxftype() == "CIRCLE":
            c = e.dxf.center; r = e.dxf.radius
            circ = Circle((c.x, c.y), r, fill=False, edgecolor=color, lw=lw, linestyle=ls)
            ax.add_patch(circ)
        elif e.dxftype() == "TEXT":
            h = e.dxf.height
            halign = e.dxf.get("halign", 0)
            valign = e.dxf.get("valign", 0)
            ha = {0: "left", 1: "center", 2: "right"}.get(halign, "left")
            va = {0: "baseline", 1: "bottom", 2: "center", 3: "top"}.get(valign, "baseline")
            # align_point is the alignment point when halign/valign != 0
            try:
                ap = e.dxf.align_point
                x, y = ap.x, ap.y
            except Exception:
                x, y = e.dxf.insert.x, e.dxf.insert.y
            rot = e.dxf.get("rotation", 0)
            ax.text(x, y, e.dxf.text, fontsize=h * mm_to_pt, ha=ha, va=va,
                    rotation=rot, rotation_mode="anchor", color=color,
                    family="DejaVu Sans")
    fig.savefig(pdf_path)
    fig.savefig(png_path, dpi=200)
    plt.close(fig)
    print(f"rendered {pdf_path}")

if __name__ == "__main__":
    render(os.path.join(OUT, "01_Sborochny_chertezh_reduktora.dxf"),
           os.path.join(OUT, "01_Sborochny_chertezh_reduktora.pdf"),
           os.path.join(OUT, "preview_assembly.png"), 420, 297)
    render(os.path.join(OUT, "02_Spetsifikatsiya.dxf"),
           os.path.join(OUT, "02_Spetsifikatsiya.pdf"),
           os.path.join(OUT, "preview_spec.png"), 210, 297)
