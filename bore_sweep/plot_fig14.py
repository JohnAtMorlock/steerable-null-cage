#!/usr/bin/env python3
"""Render fig14: 4 rows x 3 columns full-page comparison of |B| on the y=0 X-Z slice."""
import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = '/workspace/weekly-john/drafts/figures/steerable-nulls/fig14-bore-coilcount-backing-sweep.png'
S = json.load(open(os.path.join(HERE, 'sweep_summary.json')))
F = np.load(os.path.join(HERE, 'sweep_fields.npz'))

STOPS = ["#02060F", "#071A45", "#0B2C6B", "#1B66D1", "#3E9BEA", "#86CDF9", "#DDF6FF"]
cmap = LinearSegmentedColormap.from_list('fig12_blue', STOPS)
B_LO = 0.05
gmax = max(c['Bmax_slice_mT'] for c in S['cases'])
B_HI = float(np.ceil(gmax))
LEVELS = [0.1, 0.3, 1.0, 3.0, 10.0]

def case(L, n, bk):
    return [c for c in S['cases'] if c['bore_mm'] == L and c['nside'] == n and c['backing'] == bk][0]

DPI = 300
fig = plt.figure(figsize=(8.0, 3100/DPI), dpi=DPI, facecolor='white')
plt.rcParams['font.family'] = 'DejaVu Sans'

left, right = 0.105, 0.985
top, bottom = 0.875, 0.165
nc, nr = 3, 4
gx, gy = 0.020, 0.034
FH = 3100/DPI
ph = (top - bottom - (nr-1)*gy) / nr
pw = ph * FH / 8.0                   # square panels
left = (1.0 - (nc*pw + (nc-1)*gx)) / 2 + 0.028
right = left + nc*pw + (nc-1)*gx

rows = [(200, False), (200, True), (100, False), (100, True)]
cols = [4, 8, 16]
for i, (L, bk) in enumerate(rows):
    for j, n in enumerate(cols):
        c = case(L, n, bk)
        key = f"L{L}_n{n}_{'back' if bk else 'air'}"
        Bm = F[key + '_B']; g = F[key + '_g'] * 1e3
        x0 = left + j*(pw + gx)
        y0 = top - (i+1)*ph - i*gy
        ax = fig.add_axes([x0, y0, pw, ph])
        Bmc = np.clip(Bm, B_LO, None)
        ax.pcolormesh(g, g, Bmc, cmap=cmap, norm=LogNorm(B_LO, B_HI), shading='gouraud', rasterized=True)
        cs = ax.contour(g, g, Bmc, levels=LEVELS, colors='white', linewidths=0.45, alpha=0.85)
        fx, _, fz = c['ffp_mm']
        rr = 0.025 * L
        ax.plot([fx-rr, fx+rr], [fz, fz], color='white', lw=0.9)
        ax.plot([fx, fx], [fz-rr, fz+rr], color='white', lw=0.9)
        ax.add_patch(plt.Circle((fx, fz), rr*0.55, fill=False, ec='white', lw=0.7))
        lim = 0.5 * L
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
        ax.set_aspect('equal')
        ticks = [-lim, -lim/2, 0, lim/2, lim]
        ax.set_xticks(ticks); ax.set_yticks(ticks)
        ax.tick_params(labelsize=5.5, length=2, pad=1.5, colors='#333333')
        if i == nr-1:
            ax.set_xlabel('x [mm]', fontsize=6.5, labelpad=1.5)
        else:
            ax.set_xticklabels([])
        if j == 0:
            ax.set_ylabel('z [mm]', fontsize=6.5, labelpad=1.5)
        else:
            ax.set_yticklabels([])
        for sp in ax.spines.values():
            sp.set_linewidth(0.6); sp.set_color('#222222')
        # metric badge top-left
        gain = f"   backing gain {c['backing_gain_G']:.2f}x" if bk else ''
        txt = (f"G = {c['G_mT_per_m']:.1f} mT/m{gain}\n"
               f"|B|max = {c['Bmax_slice_mT']:.1f} mT\n"
               f"P = {c['P_total_actual_W']/1e3:.2f} kW,  {c['heat_flux_cap_W_cm2']:.2f} W/cm²")
        ax.text(0.025, 0.975, txt, transform=ax.transAxes, ha='left', va='top', fontsize=5.6, color='white',
                linespacing=1.35,
                bbox=dict(boxstyle='round,pad=0.35', fc='#02060F', ec='#86CDF9', lw=0.5, alpha=0.82))
        # FFP label bottom-right
        ax.text(0.975, 0.025, f"FFP ({fx:+.0f}, 0, {fz:+.1f}) mm".replace('.0)', ')'), transform=ax.transAxes,
                ha='right', va='bottom', fontsize=5.4, color='white',
                bbox=dict(boxstyle='round,pad=0.3', fc='#02060F', ec='none', alpha=0.7))
        if i == 0:
            fig.text(x0 + pw/2, top + 0.008, f"{n}×{n} grid\n{n*n} coils/wall · {4*n*n} total",
                     ha='center', va='bottom', fontsize=8.0, fontweight='bold', color='#111111', linespacing=1.3)
    # row label
    lab = f"{L} × {L} mm bore\n" + ("Soft-magnetic backing" if bk else "Air-backed (no backing)")
    yc = top - (i+0.5)*ph - i*gy
    fig.text(left - 0.078, yc, lab, ha='center', va='center', rotation=90, fontsize=8.0, fontweight='bold', color='#111111')

# title
fig.text(0.5, 0.972, "Null Gradient vs. Bore Size, Coil Density and Magnetic Backing", ha='center', va='center',
         fontsize=13, fontweight='bold', color='#0B1B3A')
fig.text(0.5, 0.950, "Four-wall PCB coil cage · |B| on the vertical X–Z slice (y = 0) · log scale · 3D Biot-Savart, square-spiral coils",
         ha='center', va='center', fontsize=7.2, color='#333333')
fig.text(0.5, 0.934, "Steered field-free point at (+0.20 L, 0, +0.125 L) · identical power budget per coil: peak coil = 11.1 W (|NI| ≤ 180 A·t), G maximised under that cap",
         ha='center', va='center', fontsize=6.6, color='#333333')

# shared colorbar
cax = fig.add_axes([0.30, 0.092, 0.40, 0.010])
sm = plt.cm.ScalarMappable(cmap=cmap, norm=LogNorm(B_LO, B_HI))
cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
tk = [t for t in [0.05, 0.1, 0.3, 1, 3, 10, 20] if t <= B_HI]
cb.set_ticks(tk); cb.set_ticklabels(["≤0.05 (Null)"] + [f"{t:g}" for t in tk[1:]])
cb.ax.tick_params(labelsize=6, length=2)
cb.outline.set_linewidth(0.5)
fig.text(0.5, 0.107, "Magnetic Field |B| [mT] (log scale, shared by all 12 panels)", ha='center', va='bottom', fontsize=7)

foot = ("White contours: iso-|B| = 0.1, 0.3, 1, 3, 10 mT.   White crosshair + ring: steered field-free point (FFP).\n"
        "P = actual total coil dissipation of the four-wall cage.   W/cm² = wall heat flux with every coil at the 11.1 W cap.\n"
        "Backing: ideal high-µ planar yoke 2.0 mm behind each coil midplane, modelled by the method of images (same-polarity image 4.0 mm behind the wall).\n"
        "Coils: 6-layer 2 oz square spirals, OD = 0.96 × pitch, 60 turns; scaled with pitch, so NI per watt (180 A·t at 11.1 W) is constant.")
fig.text(0.5, 0.076, foot, ha='center', va='top', fontsize=5.8, color='#333333', linespacing=1.5)
fig.text(0.985, 0.012, "SIMULATED · Biot-Savart 3D coil solve", ha='right', va='bottom', fontsize=5.2, color='#666666')
fig.savefig(FIG, dpi=DPI, facecolor='white')
print('saved', FIG, 'B_HI', B_HI, 'gmax', gmax)
