#!/usr/bin/env python3
"""Render fig15: 12-panel hot-spot (maximum |B| at target) sweep, sibling of fig14."""
import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
import matplotlib.patheffects as pe

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = '/workspace/weekly-john/drafts/figures/steerable-nulls/fig15-bore-coilcount-backing-hotspot-sweep.png'
S = json.load(open(os.path.join(HERE, 'hotspot_summary.json')))
F = np.load(os.path.join(HERE, 'hotspot_fields.npz'))

STOPS = ["#02060F", "#071A45", "#0B2C6B", "#1B66D1", "#3E9BEA", "#86CDF9", "#DDF6FF", "#FFFFFF", "#FFE3A1", "#FFB84D"]
cmap = LinearSegmentedColormap.from_list('hotspot_blue_amber', STOPS)
B_LO = 0.05
gmax = max(c['B_wall_slice_max_mT'] for c in S['cases'])
B_HI = float(np.ceil(gmax))
LEVELS = [0.1, 0.3, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 20.0]

def case(L, n, bk):
    return [c for c in S['cases'] if c['bore_mm'] == L and c['nside'] == n and c['backing'] == bk][0]

DPI = 300
fig = plt.figure(figsize=(8.0, 3100/DPI), dpi=DPI, facecolor='white')
plt.rcParams['font.family'] = 'DejaVu Sans'

top, bottom = 0.875, 0.165
nc, nr = 3, 4
gx, gy = 0.020, 0.034
FH = 3100/DPI
ph = (top - bottom - (nr-1)*gy) / nr
pw = ph * FH / 8.0
left = (1.0 - (nc*pw + (nc-1)*gx)) / 2 + 0.028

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
        lv = [l for l in LEVELS if Bm.min() < l < Bm.max()]
        cs = ax.contour(g, g, Bmc, levels=lv, colors='white', linewidths=0.45, alpha=0.9)
        for coll in [cs]:
            coll.set_path_effects([pe.Stroke(linewidth=1.0, foreground='#02060F', alpha=0.55), pe.Normal()])
        fx, _, fz = c['target_mm']
        rr = 0.025 * L
        halo = [pe.Stroke(linewidth=2.2, foreground='#02060F', alpha=0.7), pe.Normal()]
        for xs, ys in (([fx-rr, fx+rr], [fz, fz]), ([fx, fx], [fz-rr, fz+rr])):
            ln, = ax.plot(xs, ys, color='#FFB000', lw=1.1, zorder=5)
            ln.set_path_effects(halo)
        ci = plt.Circle((fx, fz), rr*0.55, fill=False, ec='#FFB000', lw=0.9, zorder=5)
        ci.set_path_effects(halo)
        ax.add_patch(ci)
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
        gain = f"  (backing gain {c['backing_gain_target']:.2f}×)" if bk else ''
        txt = (f"|B|target = {c['B_target_mT']:.2f} mT{gain}\n"
               f"|B|wall = {c['B_wall_slice_max_mT']:.1f} mT,  target/wall = {c['ratio_target_to_wall']:.2f}\n"
               f"P = {c['P_total_actual_W']/1e3:.2f} kW,  {c['heat_flux_cap_W_cm2']:.2f} W/cm²")
        ax.text(0.025, 0.975, txt, transform=ax.transAxes, ha='left', va='top', fontsize=5.3, color='white',
                linespacing=1.35,
                bbox=dict(boxstyle='round,pad=0.35', fc='#02060F', ec='#FFB84D', lw=0.5, alpha=0.84))
        zs = f"{fz:+.1f}".replace('.0', '') if L == 200 else f"{fz:+.1f}"
        ax.text(0.975, 0.025, f"Target ({fx:+.0f}, 0, {zs}) mm", transform=ax.transAxes,
                ha='right', va='bottom', fontsize=5.4, color='white',
                bbox=dict(boxstyle='round,pad=0.3', fc='#02060F', ec='none', alpha=0.7))
        if i == 0:
            fig.text(x0 + pw/2, top + 0.008, f"{n}×{n} grid\n{n*n} coils/wall · {4*n*n} total",
                     ha='center', va='bottom', fontsize=8.0, fontweight='bold', color='#111111', linespacing=1.3)
    lab = f"{L} × {L} mm bore\n" + ("Soft-magnetic backing" if bk else "Air-backed (no backing)")
    yc = top - (i+0.5)*ph - i*gy
    fig.text(left - 0.078, yc, lab, ha='center', va='center', rotation=90, fontsize=8.0, fontweight='bold', color='#111111')

fig.text(0.5, 0.972, "Hot-Spot Field vs. Bore Size, Coil Density and Magnetic Backing", ha='center', va='center',
         fontsize=13, fontweight='bold', color='#0B1B3A')
fig.text(0.5, 0.950, "Four-wall PCB coil cage · |B| on the vertical X–Z slice (y = 0) · log scale · 3D Biot-Savart, square-spiral coils",
         ha='center', va='center', fontsize=7.2, color='#333333')
fig.text(0.5, 0.934, "Target (+0.20 L, 0, +0.125 L) · same 11.1 W per-coil cap as Fig. 14 (|NI| ≤ 180 A·t) · currents maximise |B| at the target",
         ha='center', va='center', fontsize=6.6, color='#333333')

cax = fig.add_axes([0.30, 0.092, 0.40, 0.010])
sm = plt.cm.ScalarMappable(cmap=cmap, norm=LogNorm(B_LO, B_HI))
cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
tk = [t for t in [0.05, 0.1, 0.3, 1, 3, 10, 20] if t <= B_HI]
cb.set_ticks(tk); cb.set_ticklabels(["≤0.05"] + [f"{t:g}" for t in tk[1:]])
cb.ax.tick_params(labelsize=6, length=2)
cb.outline.set_linewidth(0.5)
fig.text(0.5, 0.107, "Magnetic Field |B| [mT] (log scale, shared by all 12 panels)", ha='center', va='bottom', fontsize=7)

foot = ("Objective: |B| at the target is maximised under |NI| ≤ 180 A·t; the optimum drives every coil to ±180 A·t, each with the polarity that reinforces the target field.\n"
        "Earnshaw trade-off: |B| has no interior maximum, so the target sits on a slope that keeps rising into the bright wall hot spots; target/wall = |B|target / |B|wall.\n"
        "White contours: iso-|B| = 0.1, 0.3, 0.5, 1, 2, 3, 5, 10, 20 mT.   Amber crosshair + ring: target point.   Backing gain = |B|target backed / air-backed.\n"
        "P = actual total coil dissipation of the four-wall cage.   W/cm² = wall heat flux.   Backing: ideal high-µ planar yoke 2.0 mm behind each coil midplane (method of images).\n"
        "Coils: 6-layer 2 oz square spirals, OD = 0.96 × pitch, 60 turns, scaled with pitch.")
fig.text(0.5, 0.0745, foot, ha='center', va='top', fontsize=5.6, color='#333333', linespacing=1.5)
fig.text(0.985, 0.012, "SIMULATED · Biot-Savart 3D coil solve", ha='right', va='bottom', fontsize=5.2, color='#666666')
fig.savefig(FIG, dpi=DPI, facecolor='white')
print('saved', FIG, 'B_HI', B_HI, 'gmax', gmax)
