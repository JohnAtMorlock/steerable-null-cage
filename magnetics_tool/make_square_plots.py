#!/usr/bin/env python3
"""Generate publication-quality verification plots for the rounded-square 6L 2 oz planar coil."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

OUT_DIR = Path("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9.5,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.5,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "figure.dpi": 180,
})

def make_comparison_plot():
    sweep = json.loads((OUT_DIR / "square_pareto_sweep.json").read_text())
    val = json.loads((OUT_DIR / "square_validation_results.json").read_text())

    ana_c = val["three_way_analytical"]["circular_10T"]
    ana_s = val["three_way_analytical"]["sharp_square_opt"]
    ana_r = val["three_way_analytical"]["rounded_square_opt"]

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 9.6), constrained_layout=True)
    fig.suptitle(
        "6L 2 oz Planar Coil 3-Way Optimization (OD = 48.0 mm, 55 mm Pitch, JLCPCB 8L 2.0 mm, IEC 60028)",
        fontsize=13, fontweight="bold",
    )

    # Panel A: Pareto front (eta_B vs R_dc @ 25 C)
    ax = axes[0, 0]
    circ_pts = sweep["circular_sweep_sample"]
    rsq_pts = sweep["rounded_square_sweep_sample"]
    ax.scatter(
        [p["R_dc_25_ohm"] for p in circ_pts],
        [p["eta_B_110mm_uT_per_rtW"] for p in circ_pts],
        c="#6b7280", alpha=0.55, s=26, label="True Circular sweep (OD=48 mm)", zorder=2,
    )
    ax.scatter(
        [p["R_dc_25_ohm"] for p in rsq_pts],
        [p["eta_B_110mm_uT_per_rtW"] for p in rsq_pts],
        c="#3b82f6", alpha=0.45, s=26, label="Rounded-Square sweep (OD=48 mm)", zorder=3,
    )
    ax.scatter([ana_c["R_dc_25C_ohm"]], [ana_c["eta_B_110mm_uT_per_rtW"]],
               c="#374151", marker="o", s=110, edgecolors="black", linewidths=1.2, zorder=5,
               label=f"Circular 10T ({ana_c['eta_B_110mm_uT_per_rtW']:.3f} uT/rtW)")
    ax.scatter([ana_s["R_dc_25C_ohm"]], [ana_s["eta_B_110mm_uT_per_rtW"]],
               c="#f59e0b", marker="s", s=115, edgecolors="black", linewidths=1.2, zorder=6,
               label=f"Sharp-Square Opt ({ana_s['eta_B_110mm_uT_per_rtW']:.3f} uT/rtW)")
    ax.scatter([ana_r["R_dc_25C_ohm"]], [ana_r["eta_B_110mm_uT_per_rtW"]],
               c="#10b981", marker="*", s=240, edgecolors="black", linewidths=1.2, zorder=7,
               label=f"Rounded-Sq Opt r=5mm ({ana_r['eta_B_110mm_uT_per_rtW']:.3f} uT/rtW)")

    ax.annotate(
        "+13.5% vs Circular\n(-22.4% heat at equal B)",
        xy=(ana_r["R_dc_25C_ohm"], ana_r["eta_B_110mm_uT_per_rtW"]),
        xytext=(ana_r["R_dc_25C_ohm"] - 0.34, ana_r["eta_B_110mm_uT_per_rtW"] - 0.44),
        fontsize=8.5, fontweight="bold", color="#065f46",
        bbox=dict(boxstyle="round,pad=0.3", fc="#ecfdf5", ec="#10b981", lw=1.0),
        arrowprops=dict(arrowstyle="->", color="#065f46", lw=1.2),
    )
    ax.set_xlabel("DC Resistance R_dc @ 25 C [Ohm]")
    ax.set_ylabel("Bore-Center Efficiency eta_B(110 mm) [uT/sqrt(W)]")
    ax.set_title("A. Pareto Design Space: Circular vs. Rounded-Square")
    ax.set_ylim(6.75, 8.20)
    ax.legend(loc="lower right", fontsize=8.0, framealpha=0.92)

    # Panel B: Corner Radius Sweep (10T x 6L, w=1.50, s=0.25)
    ax = axes[0, 1]
    rc = sweep["radius_curve_10T_1p50_0p25"]
    rs = [p["r_corner_mm"] for p in rc]
    etas = [p["eta_B_110mm_uT_per_rtW"] for p in rc]
    rdcs = [p["R_dc_25_ohm"] for p in rc]

    l1, = ax.plot(rs, etas, "o-", color="#10b981", lw=2.2, ms=6, label="eta_B(110 mm) [uT/sqrt(W)]")
    ax.axvline(5.0, color="#059669", ls="--", lw=1.3, alpha=0.8)
    ax.annotate(
        "Chosen r_out = 5.0 mm\n(r_min = 1.50 mm -> 7.916 uT/rtW,\nSRF = 2.01 MHz, -7.6% peak J)",
        xy=(5.0, 7.899), xytext=(5.4, 7.862),
        fontsize=8.0, fontweight="bold", color="#065f46",
        bbox=dict(boxstyle="round,pad=0.3", fc="#ecfdf5", ec="#10b981", lw=0.9),
        arrowprops=dict(arrowstyle="->", color="#065f46", lw=1.1),
    )
    ax.set_xlabel("Outer Copper Corner Radius r_out [mm]")
    ax.set_ylabel("Bore Efficiency eta_B(110 mm) [uT/sqrt(W)]", color="#047857")
    ax.tick_params(axis="y", labelcolor="#047857")
    ax.set_ylim(7.850, 7.925)
    ax.set_title("B. Concentric Fillet Radius Sweep (10T x 6L, w=1.50, s=0.25)")

    ax2 = ax.twinx()
    l2, = ax2.plot(rs, rdcs, "s--", color="#2563eb", lw=1.8, ms=5, label="R_dc @ 25 C [Ohm]")
    ax2.set_ylabel("R_dc @ 25 C [Ohm]", color="#1d4ed8")
    ax2.tick_params(axis="y", labelcolor="#1d4ed8")
    ax2.grid(False)
    ax2.set_ylim(1.155, 1.250)
    ax.legend([l1, l2], [l1.get_label(), l2.get_label()], loc="lower left", fontsize=8.0, framealpha=0.92)

    # Panel C: 3-Way Key Metrics Bar Comparison
    ax = axes[1, 0]
    metrics = ["eta_B (110mm)\n[uT/rtW]", "L (Greenhouse)\n[x10 uH]", "R_dc @ 25 C\n[Ohm]", "SRF\n[MHz]"]
    vals_c = [ana_c["eta_B_110mm_uT_per_rtW"], ana_c["L_uH"] / 10.0, ana_c["R_dc_25C_ohm"], ana_c["SRF_MHz"]]
    vals_s = [ana_s["eta_B_110mm_uT_per_rtW"], ana_s["L_uH"] / 10.0, ana_s["R_dc_25C_ohm"], ana_s["SRF_MHz"]]
    vals_r = [ana_r["eta_B_110mm_uT_per_rtW"], ana_r["L_uH"] / 10.0, ana_r["R_dc_25C_ohm"], ana_r["SRF_MHz"]]

    x = np.arange(len(metrics))
    bw = 0.25
    b1 = ax.bar(x - bw, vals_c, bw, color="#6b7280", label="True Circular (10T)")
    b2 = ax.bar(x, vals_s, bw, color="#f59e0b", label="Sharp-Square (coil_6l_2oz_opt)")
    b3 = ax.bar(x + bw, vals_r, bw, color="#10b981", label="Rounded-Square Opt (r=5mm)")

    for bars, raw_fmt in [(b1, [f"{ana_c['eta_B_110mm_uT_per_rtW']:.2f}", f"{ana_c['L_uH']:.1f}", f"{ana_c['R_dc_25C_ohm']:.2f}", f"{ana_c['SRF_MHz']:.2f}"]),
                          (b2, [f"{ana_s['eta_B_110mm_uT_per_rtW']:.2f}", f"{ana_s['L_uH']:.1f}", f"{ana_s['R_dc_25C_ohm']:.2f}", f"{ana_s['SRF_MHz']:.2f}"]),
                          (b3, [f"{ana_r['eta_B_110mm_uT_per_rtW']:.2f}", f"{ana_r['L_uH']:.1f}", f"{ana_r['R_dc_25C_ohm']:.2f}", f"{ana_r['SRF_MHz']:.2f}"])]:
        for bar, txt in zip(bars, raw_fmt):
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2.0, h + 0.22, txt, ha="center", va="bottom", fontsize=7.6, fontweight="bold")

    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylim(0, 14.5)
    ax.set_ylabel("Scaled Metric Value (labels show exact units)")
    ax.set_title("C. 3-Way Apples-to-Apples Metrics (10T x 6L, w=1.50, s=0.25)")
    ax.legend(loc="upper right", fontsize=8.0, framealpha=0.92)

    # Panel D: Equal-Field Wall Power Loss
    ax = axes[1, 1]
    b_target = 3.0 * ana_s["Bz_110mm_uT_per_A"]
    r50x32 = sweep["rect_50x32_island_ref"]
    designs = [
        ("50x32 mm Island\nOnly (7T Ref)", r50x32["eta_B_110mm_uT_per_rtW"], "#ef4444"),
        ("True Circular\n48 mm (10T)", ana_c["eta_B_110mm_uT_per_rtW"], "#6b7280"),
        ("Sharp-Square\n48 mm (10T)", ana_s["eta_B_110mm_uT_per_rtW"], "#f59e0b"),
        ("Rounded-Square\n48 mm (r=5 mm)", ana_r["eta_B_110mm_uT_per_rtW"], "#10b981"),
    ]
    p_wall = [16.0 * (b_target / eta) ** 2 for _, eta, _ in designs]
    p_circ = p_wall[1]
    y_pos = np.arange(len(designs))
    bars = ax.barh(y_pos, p_wall, color=[c for _, _, c in designs], height=0.55, edgecolor="black", linewidth=0.8)
    for bar, pw in zip(bars, p_wall):
        delta = (pw / p_circ - 1.0) * 100.0
        sign = "+" if delta > 0 else ""
        ax.text(pw + 6.0, bar.get_y() + bar.get_height() / 2.0,
                f"{pw:.1f} W ({sign}{delta:.1f}% vs Circ)", va="center", ha="left", fontsize=8.3, fontweight="bold")
    ax.set_yticks(y_pos)
    ax.set_yticklabels([d[0] for d in designs])
    ax.set_xlim(0, max(p_wall) * 1.42)
    ax.set_xlabel("16-Coil Wall Copper Loss @ 25 C for Identical Bore Field [W]")
    ax.set_title(f"D. Equal-Field Wall Heat (B_z = {b_target:.1f} uT/coil @ 110 mm)")

    fig.savefig(OUT_DIR / "coil_6l_square_comparison.png", dpi=180)
    plt.close(fig)
    print("Wrote coil_6l_square_comparison.png")

def make_layout_and_fvm_plot():
    geom = json.loads((OUT_DIR / "coil_6l_2oz_square_opt_geometry.json").read_text())
    val = json.loads((OUT_DIR / "square_validation_results.json").read_text())
    mut = json.loads((OUT_DIR / "square_mutual_matrix_4x4.json").read_text())
    fvm_npz = np.load(OUT_DIR / "square_fvm_3a_fields.npz")

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.5), constrained_layout=True)
    fig.suptitle(
        "Rounded-Square 6L 2 oz Optimum (coil_6l_2oz_square_opt): Geometry, 2.5D FVM (3.0 A) & 4x4 Mutual Matrix",
        fontsize=12.5, fontweight="bold",
    )

    # Panel A: Layer / Via map + B.Cu heatsink island & FET pocket overlay
    ax = axes[0]
    for t in geom["tracks"]:
        if t["layer"] == "F.Cu":
            ax.plot([t["x1"], t["x2"]], [t["y1"], t["y2"]], color="#dc2626", lw=1.1, alpha=0.85)
        elif t["layer"] == "In1.Cu":
            ax.plot([t["x1"], t["x2"]], [t["y1"], t["y2"]], color="#2563eb", lw=0.7, alpha=0.45)

    role_colors = {
        "inner_L1_L2": "#16a34a", "inner_L3_L4": "#0d9488", "inner_L5_L6": "#7c3aed",
        "outer_L2_L3": "#ea580c", "outer_L4_L5": "#db2777",
        "term_in_L1_L8": "#111827", "term_out_L6_L8": "#111827",
    }
    plotted_roles = set()
    for v in geom["vias"]:
        r = v["role"]
        lbl = r if r not in plotted_roles else None
        plotted_roles.add(r)
        ax.scatter([v["x"]], [v["y"]], c=role_colors.get(r, "black"), s=28, edgecolors="white", linewidths=0.5, zorder=6, label=lbl)

    island = patches.Rectangle((-25.5, -25.5), 50.0, 32.0, fill=False, ec="#059669", ls="--", lw=1.5, label="B.Cu 50x32mm Island")
    pocket = patches.Rectangle((-12.5, 7.5), 24.0, 18.0, fill=False, ec="#d97706", ls="-.", lw=1.5, label="B.Cu 24x18mm FET Pocket")
    ax.add_patch(island)
    ax.add_patch(pocket)

    ax.set_aspect("equal")
    ax.set_xlim(-28.5, 28.5)
    ax.set_ylim(31.0, -28.5)
    ax.set_xlabel("X relative to coil center [mm]")
    ax.set_ylabel("Y relative to coil center [mm] (+Y down)")
    ax.set_title("A. L1/L2 Winding, 7 Via Banks & B.Cu Zones")
    ax.legend(loc="lower center", fontsize=6.4, ncol=3, framealpha=0.92)

    # Panel B: 2.5D FVM Current-Density Map on F.Cu @ 3.0 A (0.08 mm grid)
    ax = axes[1]
    J = fvm_npz["J_F_Cu"]
    x0, y0, h = float(fvm_npz["x0"]), float(fvm_npz["y0"]), float(fvm_npz["h"])
    ny, nx = J.shape
    extent = [x0 - 35.0, x0 + nx * h - 35.0, y0 + ny * h - 35.0, y0 - 35.0]
    J_plot = np.where(np.isfinite(J) & (J > 0.5), J, np.nan)
    cmap = plt.cm.inferno.copy()
    cmap.set_bad("#f3f4f6")
    im = ax.imshow(J_plot, extent=extent, origin="upper", cmap=cmap, vmin=0.0, vmax=55.0, interpolation="nearest")
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label("|J| [A/mm^2]")
    f3 = val["fvm_2_5d"]["3.0A"]
    ax.set_xlim(-27.5, 27.5)
    ax.set_ylim(27.5, -27.5)
    ax.set_aspect("equal")
    ax.set_xlabel("X relative to coil center [mm]")
    ax.set_ylabel("Y relative to coil center [mm]")
    ax.set_title(f"B. 2.5D FVM |J| (F.Cu, 3.0 A, h=0.08 mm)\nJ_med={f3['coil_j_med_A_mm2']:.1f}, J_disc={f3['coil_j_disc_0p5mm_A_mm2']:.1f} A/mm^2, R={f3['R_eff_ohm']:.3f} Ohm")

    # Panel C: 4x4 Mutual Inductance Matrix Heatmap
    ax = axes[2]
    m_mat = np.array(mut["M_matrix_uH"], dtype=float)
    m_off = m_mat.copy()
    np.fill_diagonal(m_off, np.nan)
    cmap_m = plt.cm.coolwarm_r.copy()
    cmap_m.set_bad("#1e293b")
    im2 = ax.imshow(m_off, cmap=cmap_m, vmin=-4.2, vmax=0.0, interpolation="nearest")
    cb2 = fig.colorbar(im2, ax=ax, fraction=0.046, pad=0.03)
    cb2.set_label("Off-diagonal M_ij [uH]")
    ax.set_xticks(range(0, 16, 2))
    ax.set_xticklabels([f"C{i+1}" for i in range(0, 16, 2)], fontsize=7.5)
    ax.set_yticks(range(0, 16, 2))
    ax.set_yticklabels([f"C{i+1}" for i in range(0, 16, 2)], fontsize=7.5)
    ms = mut["summary"]
    ax.set_xlabel("Channel Index (4x4 Array, 55 mm Pitch)")
    ax.set_ylabel("Channel Index")
    ax.set_title(f"C. 4x4 Mutual Matrix (L_self={ms['L_self_uH']:.1f} uH)\n|k|_max={ms['max_offdiag_abs_k']*100:.2f}%, eig=[{ms['eigenvalues_L_uH_min_max'][0]:.1f}, {ms['eigenvalues_L_uH_min_max'][1]:.1f}] uH")

    fig.savefig(OUT_DIR / "coil_6l_square_layout_and_fvm.png", dpi=180)
    plt.close(fig)
    print("Wrote coil_6l_square_layout_and_fvm.png")

if __name__ == "__main__":
    make_comparison_plot()
    make_layout_and_fvm_plot()
