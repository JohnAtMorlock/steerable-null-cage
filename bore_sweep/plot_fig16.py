#!/usr/bin/env python3
"""Render fig16: 4-wall cage, all-inward cusp (Mode 1) vs left-to-right push-pull (Mode 2)."""
import os, sys, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import FancyArrowPatch
import matplotlib.patheffects as pe
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = '/workspace/weekly-john/drafts/figures/steerable-nulls/fig16-4wall-cusp-vs-pushpull.png'
F = np.load(os.path.join(HERE, 'cusp_pushpull_fields.npz'))
from bore_sweep import NI_MAX, P_COIL

STOPS = ["#02060F", "#071A45", "#0B2C6B", "#1B66D1", "#3E9BEA", "#86CDF9", "#DDF6FF", "#FFFFFF", "#FFE3A1", "#FFB84D"]
cmap = LinearSegmentedColormap.from_list('hotspot_blue_amber', STOPS)
B_LO, B_HI = 0.05, 15.0
LEVELS = [0.1, 0.3, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0]
WALL_MM = 110.0
DPI = 300
plt.rcParams['font.family'] = 'DejaVu Sans'

gx = F['gx'] * 1e3; gy = F['gy'] * 1e3
modes = {}
for m in ('mode1', 'mode2'):
    ni = F['ni_' + m]
    modes[m] = dict(ni=ni,
                    Bxz=(F['C_xz'] @ ni).reshape(len(gx), len(gx), 3) * 1e3,
                    Bxy=(F['C_xy'] @ ni).reshape(len(gy), len(gx), 3) * 1e3,
                    P=(F['Cp'] @ ni) * 1e3,
                    ball=np.linalg.norm(F['Cb'] @ ni, axis=1) * 1e3,
                    driven=int(np.sum(ni != 0)))

# ---------------- metrics ----------------
S = dict(geometry=dict(pitch_mm=55.0, coil_od_mm=48.0, coil_id_mm=13.5, turns=60,
                       coil_plane_mm=WALL_MM, coil_centers_mm=[-82.5, -27.5, 27.5, 82.5],
                       NI_per_driven_coil_At=float(NI_MAX), P_per_driven_coil_W=P_COIL,
                       backing='air (none)', model='exact square-spiral Biot-Savart, 40 straight segments x 6 layers per coil'),
         modes={})
h = 2.0  # mm probe offset
for m, d in modes.items():
    P = d['P']   # rows: 0, +x, -x, +y, -y, +z, -z
    Bc = float(np.linalg.norm(P[0]))
    gxx = -(P[1, 0] - P[2, 0]) / (2 * h) * 1e3   # -dBx/dx  [mT/m]
    gyy = (P[3, 1] - P[4, 1]) / (2 * h) * 1e3
    gzz = -(P[5, 2] - P[6, 2]) / (2 * h) * 1e3
    Mxz = np.linalg.norm(d['Bxz'], axis=2); Mxy = np.linalg.norm(d['Bxy'], axis=2)
    ixz = np.unravel_index(Mxz.argmax(), Mxz.shape); ixy = np.unravel_index(Mxy.argmax(), Mxy.shape)
    ball = d['ball']
    X, Z = np.meshgrid(gx, gx); disk = X**2 + Z**2 <= 40.0**2
    S['modes'][m] = dict(
        driven_coils=d['driven'], P_total_W=P_COIL * d['driven'],
        B_center_vec_mT=P[0].tolist(), B_center_mT=Bc,
        grad_neg_dBx_dx_mT_per_m=float(gxx), grad_dBy_dy_mT_per_m=float(gyy), grad_neg_dBz_dz_mT_per_m=float(gzz),
        Bxz_slice_max_mT=float(Mxz.max()), Bxz_slice_max_at_xz_mm=[float(gx[ixz[1]]), float(gx[ixz[0]])],
        Bxy_slice_max_mT=float(Mxy.max()), Bxy_slice_max_at_xy_mm=[float(gx[ixy[1]]), float(gy[ixy[0]])],
        wall_slice_max_mT=float(max(Mxz.max(), Mxy.max())),
        ball80_min_mT=float(ball.min()), ball80_max_mT=float(ball.max()), ball80_mean_mT=float(ball.mean()),
        ball80_pkpk_over_center=float((ball.max() - ball.min()) / Bc) if Bc > 0 else None,
        ball80_max_dev_over_center=float(max(ball.max() - Bc, Bc - ball.min()) / Bc) if Bc > 0 else None,
        xz_disk80_min_mT=float(Mxz[disk].min()), xz_disk80_max_mT=float(Mxz[disk].max()),
        symmetry_xz_mirror_x=float(np.abs(Mxz - Mxz[:, ::-1]).max()),
        symmetry_xz_mirror_z=float(np.abs(Mxz - Mxz[::-1, :]).max()),
        symmetry_xz_transpose=float(np.abs(Mxz - Mxz.T).max()),
        symmetry_xy_mirror_y=float(np.abs(Mxy - Mxy[::-1, :]).max()),
        profiles=dict(
            xz_along_x_axis_z0={str(x): float(Mxz[len(gx)//2, np.argmin(abs(gx - x))]) for x in (0, 10, 20, 30, 40, 60, 80, 97)},
            xz_along_diagonal={str(x): float(Mxz[np.argmin(abs(gx - x)), np.argmin(abs(gx - x))]) for x in (0, 10, 20, 30, 40, 60, 80, 97)},
            xy_along_y_axis_x0={str(y): float(Mxy[np.argmin(abs(gy - y)), len(gx)//2]) for y in (0, 27.5, 55, 82.5, 110, 125, 140)},
        ))
m1 = S['modes']['mode1']
m1['central_gradient_dB_dr_mT_per_m'] = m1['grad_neg_dBx_dx_mT_per_m']
m1['axial_gradient_dBy_dy_mT_per_m'] = m1['grad_dBy_dy_mT_per_m']
json.dump(S, open(os.path.join(HERE, 'cusp_pushpull_summary.json'), 'w'), indent=1)
print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != 'profiles'} for k, v in S['modes'].items()}, indent=1))

# ---------------- figure ----------------
FW, FH = 8.0, 3100 / DPI
fig = plt.figure(figsize=(FW, FH), dpi=DPI, facecolor='white')

pw = 2.15
ph1 = pw * 1.0
ph2 = pw * (280.0 / 194.0)
gap_x = 1.15
left = (FW - (2 * pw + gap_x)) / 2 + 0.30
left /= FW
pwf, gapf = pw / FW, gap_x / FW
top = 0.855
row_gap = 0.118
y1 = top - ph1 / FH
y2 = y1 - row_gap - ph2 / FH

SL_HALO = [pe.Stroke(linewidth=1.5, foreground='#02060F', alpha=0.55), pe.Normal()]
CT_HALO = [pe.Stroke(linewidth=1.0, foreground='#02060F', alpha=0.55), pe.Normal()]

def draw(ax, H, V, B, comp, lv_extra=()):
    Bm = np.linalg.norm(B, axis=2)
    Bmc = np.clip(Bm, B_LO, None)
    ax.pcolormesh(H, V, Bmc, cmap=cmap, norm=LogNorm(B_LO, B_HI), shading='gouraud', rasterized=True)
    lv = [l for l in LEVELS if Bm.min() < l < Bm.max()]
    if lv:
        cs = ax.contour(H, V, Bmc, levels=lv, colors='white', linewidths=0.45, alpha=0.9)
        cs.set_path_effects(CT_HALO)
    U = B[:, :, comp[0]]; W = B[:, :, comp[1]]
    st = ax.streamplot(H, V, U, W, color='white', linewidth=0.55, density=(1.0, 1.25), arrowsize=0.55,
                       arrowstyle='->', minlength=0.12, broken_streamlines=True, zorder=4)
    st.lines.set_alpha(0.85); st.lines.set_path_effects(SL_HALO)
    st.arrows.set_alpha(0.9); st.arrows.set_path_effects(SL_HALO)
    return Bm

SHOW_YLAB = False
def style_axes(ax, xlab, ylab, xticks, yticks, show_x, show_y):
    ax.set_aspect('equal')
    ax.set_xticks(xticks); ax.set_yticks(yticks)
    ax.tick_params(labelsize=5.5, length=2, pad=1.5, colors='#333333')
    if show_x: ax.set_xlabel(xlab, fontsize=6.5, labelpad=1.5)
    else: ax.set_xticklabels([])
    if show_y: ax.set_ylabel(ylab, fontsize=6.5, labelpad=1.5)
    else: ax.set_yticklabels([])
    if not SHOW_YLAB:
        ax.set_ylabel('')
    for sp in ax.spines.values():
        sp.set_linewidth(0.6); sp.set_color('#222222')

ARR = dict(arrowstyle='-|>', mutation_scale=9, lw=1.4, color='#0B2C6B', shrinkA=0, shrinkB=0)
OFFBB = dict(boxstyle='round,pad=0.2', fc='#E6E6E6', ec='#777777', lw=0.4)

def border_arrows(ax, mode, row):
    """Polarity arrows + horizontal labels, placed in inches relative to the panel edges."""
    pos = ax.get_position()
    x0, y0 = pos.x0 * FW, pos.y0 * FH
    x1, y1_ = pos.x1 * FW, pos.y1 * FH
    def arrow(p0, p1):
        ax.add_patch(FancyArrowPatch((p0[0] / FW, p0[1] / FH), (p1[0] / FW, p1[1] / FH), transform=fig.transFigure, clip_on=False, zorder=6, **ARR))
    def lab(x, y, t, **kw):
        fig.text(x / FW, y / FH, t, color='#0B2C6B', fontweight='bold', clip_on=False, **{'fontsize': 5.4, **kw})
    gap_side = 0.07
    alen = 0.22
    fr = (0.25, 0.5, 0.75) if row == 1 else (0.2, 0.35, 0.5, 0.65, 0.8)
    ys = [y0 + f * (y1_ - y0) for f in fr]
    lx_tail, lx_head = x0 - gap_side - alen, x0 - gap_side
    rx_tail, rx_head = x1 + gap_side + alen, x1 + gap_side
    yc = (y0 + y1_) / 2
    if mode == 'mode1':
        for yy in ys:
            arrow((lx_tail, yy), (lx_head, yy)); arrow((rx_tail, yy), (rx_head, yy))
        lab(x0 - 0.60, yc, '−X wall\ninward (+x̂)', ha='right', va='center', linespacing=1.25)
        lab(x1 + 0.34, yc - 0.20, '+X wall\ninward (−x̂)', ha='left', va='center', linespacing=1.25)
    else:
        for yy in ys:
            arrow((lx_tail, yy), (lx_head, yy)); arrow((rx_head, yy), (rx_tail, yy))
        lab(x0 - 0.34, yc + 0.20, '−X wall (left)\npushing +x̂', ha='right', va='center', linespacing=1.25)
        lab(x1 + 0.31, yc - 0.20, '+X wall\npulling +x̂', ha='left', va='center', linespacing=1.25)
    if row == 1:
        xc = (x0 + x1) / 2
        xs = [x0 + f * (x1 - x0) for f in (0.25, 0.5, 0.75)]
        if mode == 'mode1':
            for xx in xs:
                arrow((xx, y1_ + gap_side + alen), (xx, y1_ + gap_side)); arrow((xx, y0 - gap_side - alen), (xx, y0 - gap_side))
            lab(xc, y1_ + gap_side + alen + 0.04, '+Z wall · inward (−ẑ)', ha='center', va='bottom')
            lab(xc, y0 - gap_side - alen - 0.04, '−Z wall · inward (+ẑ)', ha='center', va='top')
        else:
            for f in (0.3, 0.7):
                xx = x0 + f * (x1 - x0)
                fig.text(xx / FW, (y1_ + 0.06) / FH, '+Z wall OFF', ha='center', va='bottom', fontsize=5.4, color='#444444', bbox=OFFBB)
                fig.text(xx / FW, (y0 - 0.06) / FH, '−Z wall OFF', ha='center', va='top', fontsize=5.4, color='#444444', bbox=OFFBB)

badge_kw = dict(boxstyle='round,pad=0.35', fc='#02060F', ec='#FFB84D', lw=0.5, alpha=0.84)

def badge_text(mode, row):
    s = S['modes'][mode]
    wall = s['Bxz_slice_max_mT'] if row == 1 else s['Bxy_slice_max_mT']
    if mode == 'mode1':
        l1 = "|B|center = 0 (exact cusp null by symmetry)"
        l3 = f"Central gradient d|B|/dr = {s['central_gradient_dB_dr_mT_per_m']:.2f} mT/m"
    else:
        l1 = f"|B|center = {s['B_center_mT']:.3f} mT (+x̂)"
        l3 = f"Ø80 mm uniformity: {s['ball80_pkpk_over_center']*100:.1f}% pk-pk ({s['ball80_min_mT']:.3f}–{s['ball80_max_mT']:.3f} mT)"
    l2 = f"|B|wall,max (this slice) = {wall:.2f} mT"
    l4 = f"{s['driven_coils']} coils driven at {NI_MAX:.0f} A·t · P = {s['P_total_W']:.1f} W"
    return "\n".join([l1, l2, l3, l4])

axes = {}
for j, mode in enumerate(('mode1', 'mode2')):
    d = modes[mode]
    x0 = left + j * (pwf + gapf)
    # Row 1: X-Z
    ax = fig.add_axes([x0, y1, pwf, ph1 / FH]); axes[(1, j)] = ax
    draw(ax, gx, gx, d['Bxz'], (0, 2))
    ax.set_xlim(-97, 97); ax.set_ylim(-97, 97)
    style_axes(ax, 'x [mm]', 'z [mm]', [-80, -40, 0, 40, 80], [-80, -40, 0, 40, 80], False, j == 0)
    border_arrows(ax, mode, 1)
    fig.text(x0, y1 - 0.048, badge_text(mode, 1), ha='left', va='top', fontsize=5.0,
             color='white', linespacing=1.35, bbox=badge_kw, zorder=7)
    if mode == 'mode1':
        mk, = ax.plot([0], [0], marker='o', ms=4.5, mfc='none', mec='#FFB000', mew=0.9, zorder=6)
        mk.set_path_effects([pe.Stroke(linewidth=2.0, foreground='#02060F', alpha=0.7), pe.Normal()])
    # Row 2: X-Y
    ax = fig.add_axes([x0, y2, pwf, ph2 / FH]); axes[(2, j)] = ax
    draw(ax, gx, gy, d['Bxy'], (0, 1))
    for yy in (-110, 110):
        ax.plot([-97, 97], [yy, yy], ls=(0, (4, 3)), lw=0.6, color='white', alpha=0.85, zorder=3,
                path_effects=[pe.Stroke(linewidth=1.2, foreground='#02060F', alpha=0.6), pe.Normal()])
    ax.annotate('cage end\ny = +110', xy=(97, 110), xytext=(103, 110), xycoords='data', textcoords='data',
                ha='left', va='center', fontsize=4.6, color='#333333', annotation_clip=False,
                arrowprops=dict(arrowstyle='-', color='#555555', lw=0.6))
    ax.annotate('cage end\ny = −110', xy=(97, -110), xytext=(103, -110), xycoords='data', textcoords='data',
                ha='left', va='center', fontsize=4.6, color='#333333', annotation_clip=False,
                arrowprops=dict(arrowstyle='-', color='#555555', lw=0.6))
    ax.set_xlim(-97, 97); ax.set_ylim(-140, 140)
    style_axes(ax, 'x [mm]', 'y [mm]', [-80, -40, 0, 40, 80], [-120, -80, -40, 0, 40, 80, 120], True, j == 0)
    border_arrows(ax, mode, 2)
    fig.text(x0, y2 - 0.030, badge_text(mode, 2), ha='left', va='top', fontsize=5.0,
            color='white', linespacing=1.35, bbox=badge_kw, zorder=7)
    if mode == 'mode1':
        mk, = ax.plot([0], [0], marker='o', ms=4.5, mfc='none', mec='#FFB000', mew=0.9, zorder=6)
        mk.set_path_effects([pe.Stroke(linewidth=2.0, foreground='#02060F', alpha=0.7), pe.Normal()])

# column headers and row labels
for j, t in enumerate(("Mode 1: All-Inward Compression\n4-wall cusp · all 64 coils at 180 A·t",
                       "Mode 2: Left-to-Right Push-Pull\n−X pushes, +X pulls · 32 coils at 180 A·t, ±Z off")):
    fig.text(left + j * (pwf + gapf) + pwf / 2, top + 0.050, t, ha='center', va='bottom', fontsize=8.0,
             fontweight='bold', color='#111111', linespacing=1.3)
for (row, yc, t) in ((1, y1 + 0.5 * ph1 / FH, "FRONT VIEW"),
                     (2, y2 + 0.5 * ph2 / FH, "TOP VIEW")):
    fig.text(0.024, yc, t, ha='center', va='center', rotation=90, fontsize=7.6, fontweight='bold',
             color='#111111', linespacing=1.3)

fig.text(0.5, 0.972, "Four-Wall Cage Fields: All-Inward Cusp vs. Left-to-Right Push-Pull", ha='center', va='center',
         fontsize=13, fontweight='bold', color='#0B1B3A')
fig.text(0.5, 0.950, "Single 4×4 square-coil four-wall cage · 16 coils/wall, 64 coils total · 55 mm pitch · 48 mm 6-layer 2 oz square spirals · air-backed",
         ha='center', va='center', fontsize=7.2, color='#333333')
fig.text(0.5, 0.934, "Full power = 3.0 A = 180 A·t per driven coil (11.1 W/coil) · 3D Biot-Savart, square-spiral coils · log-scale |B|",
         ha='center', va='center', fontsize=6.6, color='#333333')

cax = fig.add_axes([0.30, 0.0980, 0.40, 0.010])
sm = plt.cm.ScalarMappable(cmap=cmap, norm=LogNorm(B_LO, B_HI))
cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
tk = [0.05, 0.1, 0.3, 1, 3, 10, 15]
cb.set_ticks(tk); cb.set_ticklabels(["≤0.05", "0.1", "0.3", "1", "3", "10", "15"])
cb.ax.tick_params(labelsize=6, length=2)
cb.outline.set_linewidth(0.5)
fig.text(0.5, 0.1125, "Magnetic Field |B| [mT] (log scale, shared by all 4 panels)", ha='center', va='bottom', fontsize=7)

s1, s2 = S['modes']['mode1'], S['modes']['mode2']
foot = ("Mode 1 (all-inward cusp): every coil on all four walls is driven at 180 A·t with its moment pointing into the bore. By symmetry the centre is an exact 3D null\n"
        f"(|B|center = {s1['B_center_mT']:.0e} mT); |B| rises linearly from it at {s1['central_gradient_dB_dr_mT_per_m']:.2f} mT/m in the X–Z plane, while the axial gradient dBy/dy = {s1['axial_gradient_dBy_dy_mT_per_m']:.2f} mT/m carries the flux out through the open ±Y ends.\n"
        f"Mode 2 (push-pull): the left (−X) and right (+X) walls are both driven at 180 A·t in the +x̂ direction, so flux crosses the bore from left to right; |B|center = {s2['B_center_mT']:.3f} mT,\n"
        f"varying by {s2['ball80_pkpk_over_center']*100:.1f}% peak-to-peak inside the central Ø80 mm sphere.   Streamlines: in-plane field direction (Bx, Bz in Row 1; Bx, By in Row 2).\n"
        "White contours: iso-|B| = 0.1, 0.3, 0.5, 1, 2, 3, 5 mT.   Dashed lines: open cage ends at y = ±110 mm (220 mm active window).   Coil midplanes lie at x, z = ±110 mm, outside the ±97 mm window.\n"
        "Geometry: real consolidated 8-layer 2 oz board, 55.0 mm pitch, 48 mm coils, 220 × 220 mm active window, air-backed.   P = coil dissipation at 11.1 W per driven coil.")
fig.text(0.5, 0.0800, foot, ha='center', va='top', fontsize=5.6, color='#333333', linespacing=1.5)
fig.text(0.5, 0.008, "SIMULATED · Biot-Savart 3D coil solve", ha='center', va='bottom', fontsize=5.2, color='#666666')
print('layout', left, top, y1, y2, pwf, ph1/FH, ph2/FH)
fig.savefig(FIG, dpi=DPI, facecolor='white')
print('saved', FIG)
