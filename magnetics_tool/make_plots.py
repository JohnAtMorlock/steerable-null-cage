#!/usr/bin/env python3
"""Generate the 3 visual verification PNGs for the optimized 6L 2 oz planar coil."""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

OUT_DIR = Path("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")

plt.rcParams.update({
    "font.size": 9.5,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "legend.fontsize": 8.5,
    "figure.dpi": 150,
    "axes.grid": True,
    "grid.alpha": 0.25,
})


def plot_pareto_and_comparison():
    sweep = json.loads((OUT_DIR / "pareto_sweep.json").read_text())
    val = json.loads((OUT_DIR / "validation_results.json").read_text())
    base = sweep["baseline"]
    cands = sweep["all_candidates"]
    rect_c = [c for c in cands if c["shape"] == "rectangular" and c["s_mm"] >= 0.25 and c["d_in_mm"] >= 11.0]
    oct_c = [c for c in cands if c["shape"] == "octagonal" and c["s_mm"] >= 0.25 and c["d_in_mm"] >= 11.0]

    opt = next(c for c in sweep["exact_shortlist"] if c["name"] == "rect_10T_w1.50_s0.25")
    max_eff = next(c for c in sweep["exact_shortlist"] if c["name"] == "rect_8T_w1.85_s0.25")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.4), constrained_layout=True)

    # Panel A: Pareto scatter (L vs Bore-Center Field Efficiency)
    sc_oct = ax1.scatter(
        [c["L_uH"] for c in oct_c], [c["eta_B_110_uT_per_rtW"] for c in oct_c],
        c="#9aa5b1", s=16, alpha=0.45, marker="^", label="Octagonal candidates (s >= 0.25 mm)"
    )
    sc_rect = ax1.scatter(
        [c["L_uH"] for c in rect_c], [c["eta_B_110_uT_per_rtW"] for c in rect_c],
        c=[c["R_dc_25C_ohm"] for c in rect_c], cmap="viridis_r", s=26, alpha=0.80,
        vmin=0.75, vmax=2.2, label="Rectangular candidates (color = R_dc)"
    )
    cb = fig.colorbar(sc_rect, ax=ax1, pad=0.02)
    cb.set_label("R_dc @ 25 C [Ohm]")

    # Highlight Baseline, Max-Eff, and Recommended Optimum
    ax1.scatter([base["L_uH"]], [base["eta_B_110_uT_per_rtW"]], c="#d62728", s=130, marker="X", zorder=6, edgecolor="black", linewidth=0.8, label="Baseline (11T, w=1.20, s=0.40)")
    ax1.scatter([opt["L_uH"]], [opt["eta_B_110_uT_per_rtW"]], c="#00b4d8", s=170, marker="*", zorder=7, edgecolor="black", linewidth=0.8, label="Recommended Opt (10T, w=1.50, s=0.25)")
    ax1.scatter([max_eff["L_uH"]], [max_eff["eta_B_110_uT_per_rtW"]], c="#ff9f1c", s=100, marker="D", zorder=6, edgecolor="black", linewidth=0.8, label="Max-Eff Corner (8T, w=1.85, s=0.25)")

    ax1.annotate(
        f"Baseline\n145.4 uH, 1.70 Ohm\n7.40 uT/sqrt(W)",
        xy=(base["L_uH"], base["eta_B_110_uT_per_rtW"]),
        xytext=(base["L_uH"] + 16, base["eta_B_110_uT_per_rtW"] - 0.35),
        arrowprops=dict(arrowstyle="->", color="#d62728", lw=1.1),
        fontsize=8.2, bbox=dict(boxstyle="round,pad=0.25", fc="#fff5f5", ec="#d62728", alpha=0.92),
    )
    ax1.annotate(
        f"Recommended Opt\n120.4 uH, 1.24 Ohm\n7.86 uT/sqrt(W) (+6.3%)",
        xy=(opt["L_uH"], opt["eta_B_110_uT_per_rtW"]),
        xytext=(opt["L_uH"] + 18, opt["eta_B_110_uT_per_rtW"] + 0.14),
        arrowprops=dict(arrowstyle="->", color="#0077b6", lw=1.1),
        fontsize=8.2, bbox=dict(boxstyle="round,pad=0.25", fc="#f0faff", ec="#0077b6", alpha=0.95),
    )
    ax1.axvline(80.0, color="#666", ls="--", lw=1.0, alpha=0.7)
    ax1.text(82.0, 6.25, "Min L = 80 uH\n(dI_pp <= 0.30 A @ 500 kHz)", fontsize=7.8, color="#444")
    ax1.set_xlabel("Free-Space Inductance L [uH]")
    ax1.set_ylabel("Bore-Center Field Efficiency eta_B(110 mm) [uT / sqrt(W)]")
    ax1.set_title("A. 6L 2 oz Planar Coil Pareto Sweep (OD = 48.0 mm, 1,208 Designs)")
    ax1.set_xlim(50, 240)
    ax1.set_ylim(6.1, 8.25)
    ax1.legend(loc="lower right", framealpha=0.92)

    # Panel B: Normalized Baseline vs Recommended Optimum bar comparison
    metrics = [
        ("R_dc (25 C)\n[Ohm]", base["R_dc_25C_ohm"], opt["R_dc_25C_ohm"], "-27.4%"),
        ("P_coil @ 3 A\n[W]", base["P_3A_25C_W"], opt["P_3A_25C_W"], "-27.4%"),
        ("Trace J @ 3 A\n[A/mm^2]", base["J_3A_A_mm2"], opt["J_3A_A_mm2"], "-20.0%"),
        ("eta_B (110 mm)\n[uT/sqrt(W)]", base["eta_B_110_uT_per_rtW"], opt["eta_B_110_uT_per_rtW"], "+6.3%"),
        ("SRF\n[MHz]", base["SRF_MHz"], opt["SRF_MHz"], "+4.8%"),
        ("L (free-space)\n[uH]", base["L_uH"], opt["L_uH"], "-17.2%"),
    ]
    x = np.arange(len(metrics))
    w_bar = 0.36
    b_norm = [100.0] * len(metrics)
    o_norm = [100.0 * m[2] / m[1] for m in metrics]

    bars1 = ax2.bar(x - w_bar / 2, b_norm, w_bar, color="#c85a53", edgecolor="black", lw=0.6, label="Baseline (11T x 6L, 1.20/0.40 mm)")
    bars2 = ax2.bar(x + w_bar / 2, o_norm, w_bar, color="#1d7874", edgecolor="black", lw=0.6, label="Optimized (10T x 6L, 1.50/0.25 mm)")

    for i, (lbl, bv, ov, pct) in enumerate(metrics):
        ax2.text(x[i] - w_bar / 2, 102.5, f"{bv:.2f}", ha="center", va="bottom", fontsize=7.8, color="#8b2c25", fontweight="bold")
        ax2.text(x[i] + w_bar / 2, o_norm[i] + 2.5, f"{ov:.2f}\n({pct})", ha="center", va="bottom", fontsize=7.6, color="#104e4b", fontweight="bold")

    ax2.axhline(100.0, color="#444", ls=":", lw=1.0)
    ax2.set_xticks(x)
    ax2.set_xticklabels([m[0] for m in metrics], fontsize=8.3)
    ax2.set_ylabel("Relative to Baseline [%]")
    ax2.set_ylim(0, 130)
    ax2.set_title("B. Baseline vs. Recommended Optimum (IEC 60028 100% IACS)")
    ax2.legend(loc="upper right", framealpha=0.92)

    fig.savefig(OUT_DIR / "coil_6l_pareto_and_comparison.png", dpi=150)
    plt.close(fig)


def plot_layer_stack_and_vias():
    geom = json.loads((OUT_DIR / "coil_6l_2oz_opt_geometry.json").read_text())
    fvm = json.loads((OUT_DIR / "fvm_results.json").read_text())["3.0A"]

    layers = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu"]
    colors = ["#c1121f", "#e07a5f", "#2a9d8f", "#264653", "#6a4c93", "#1982c4"]
    titles = [
        "L1 (F.Cu): CW Inward + Entry",
        "L2 (In1.Cu): CW Outward -> L2-L3",
        "L3 (In2.Cu): CW Inward -> L3-L4",
        "L4 (In3.Cu): CW Outward -> L4-L5",
        "L5 (In4.Cu): CW Inward -> L5-L6",
        "L6 (In5.Cu): CW Outward + Exit",
    ]

    fig = plt.figure(figsize=(14.5, 8.8), constrained_layout=True)
    gs = fig.add_gridspec(2, 4, width_ratios=[1, 1, 1, 1.35])

    for idx, (ln, col, ttl) in enumerate(zip(layers, colors, titles)):
        r, c = divmod(idx, 3)
        ax = fig.add_subplot(gs[r, c])
        for t in geom["tracks"]:
            if t["layer"] == ln:
                ax.plot([t["x1"], t["x2"]], [t["y1"], t["y2"]], color=col, lw=1.45, solid_capstyle="round")
        for v in geom["vias"]:
            connected = ln in v["connected_layers"]
            ax.scatter(
                [v["x"]], [v["y"]],
                s=22 if connected else 10,
                c="#ffb703" if connected else "none",
                edgecolors="black" if connected else "#888",
                linewidths=0.8 if connected else 0.5,
                zorder=5,
            )
        ax.set_title(ttl, fontsize=9.5)
        ax.set_aspect("equal")
        ax.set_xlim(-28.5, 28.5)
        ax.set_ylim(28.0, -28.0)  # KiCad screen Y-down
        ax.set_xlabel("x [mm]", fontsize=8.5)
        ax.set_ylabel("y [mm]", fontsize=8.5)
        ax.tick_params(labelsize=7.8)

    # Right panel spanning both rows: Composite via map + bank current & clearance table
    ax_v = fig.add_subplot(gs[:, 3])
    # Faint coil outline & inner window
    ax_v.add_patch(Rectangle((-24.0, -24.0), 48.0, 48.0, fc="#f8f9fa", ec="#333", lw=1.2, ls="-"))
    ax_v.add_patch(Rectangle((-6.75, -6.75), 13.5, 13.5, fc="#ffffff", ec="#666", lw=1.0, ls="--"))
    ax_v.text(0, -19.2, "48.0 x 48.0 mm Active Winding Aperture (10T x 6L = 60T)", ha="center", va="center", fontsize=8.0, color="#444")
    ax_v.text(13.5, 13.5, "13.5 x 13.5 mm\nInner Window", ha="center", va="center", fontsize=7.5, color="#555")

    role_style = {
        "inner_L1_L2": ("#c1121f", (-22.8, -11.5)),
        "inner_L3_L4": ("#2a9d8f", (6.5, -1.5)),
        "inner_L5_L6": ("#6a4c93", (-22.8, 12.5)),
        "outer_L2_L3": ("#e07a5f", (6.5, -28.0)),
        "outer_L4_L5": ("#264653", (-27.8, -28.0)),
        "term_in_L1_L8": ("#d62828", (-27.8, 28.5)),
        "term_out_L6_L8": ("#1982c4", (4.5, 28.5)),
    }
    banks = fvm["via_banks"]
    for role, (rc, lbl_xy) in role_style.items():
        vs = [v for v in geom["vias"] if v["role"] == role]
        xs = [v["x"] for v in vs]
        ys = [v["y"] for v in vs]
        ax_v.scatter(xs, ys, s=42, c=rc, edgecolor="black", lw=0.7, zorder=6)
        bk = banks[role]
        short = role.replace("_", " ")
        ax_v.annotate(
            f"{short}\n3.00 A | Jmax={bk['max_J_A_mm2']:.0f} A/mm2",
            xy=(np.mean(xs), np.mean(ys)),
            xytext=lbl_xy,
            fontsize=7.3,
            fontweight="bold",
            color=rc,
            arrowprops=dict(arrowstyle="->", color=rc, lw=0.9),
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=rc, alpha=0.92),
        )

    ax_v.set_title("Non-Overlapping Through-Via Map (3.0 A FVM)\nMin Non-Connected Clearance = 0.30 mm | 0 Bypass Shorts", fontsize=9.8)
    ax_v.set_aspect("equal")
    ax_v.set_xlim(-29.5, 29.5)
    ax_v.set_ylim(31.5, -31.5)
    ax_v.set_xlabel("x [mm]")
    ax_v.set_ylabel("y [mm]")

    fig.suptitle("Optimized 6L 2 oz Planar Coil — Layer-by-Layer CW Winding & Non-Overlapping Through-Via Array", fontsize=12.5, fontweight="bold")
    fig.savefig(OUT_DIR / "coil_6l_layer_stack_and_vias.png", dpi=150)
    plt.close(fig)


def plot_fvm_and_mutual():
    fields = np.load(OUT_DIR / "fvm_3a_fields.npz")
    mut = json.loads((OUT_DIR / "mutual_matrix_4x4.json").read_text())
    fvm3 = json.loads((OUT_DIR / "fvm_results.json").read_text())["3.0A"]

    x0, y0, h = float(fields["x0"]), float(fields["y0"]), float(fields["h"])
    j_f = fields["j_F_Cu"]
    j_5 = fields["j_In5_Cu"]
    ny, nx = j_f.shape
    extent = [x0, x0 + nx * h, y0 + ny * h, y0]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15.5, 5.0), constrained_layout=True)

    # Panel A: F.Cu 2.5D FVM |J| at 3.0 A
    jm1 = np.ma.masked_where(j_f < 0.5, j_f)
    im1 = ax1.imshow(jm1, extent=extent, cmap="inferno", vmin=0, vmax=60, aspect="equal")
    cb1 = fig.colorbar(im1, ax=ax1, fraction=0.046, pad=0.03)
    cb1.set_label("|J| [A/mm^2]")
    ax1.set_title(f"A. F.Cu (L1) FVM |J| @ 3.0 A\nJ_med = {fvm3['layers']['F.Cu']['j_median_A_mm2']:.2f} A/mm^2 | R_fvm = {fvm3['R_fvm_25C_ohm']:.4f} Ohm", fontsize=9.5)
    ax1.set_xlabel("x [mm]")
    ax1.set_ylabel("y [mm]")
    ax1.set_xlim(7, 63)
    ax1.set_ylim(63, 7)

    # Panel B: In5.Cu (L6) 2.5D FVM |J| at 3.0 A
    jm2 = np.ma.masked_where(j_5 < 0.5, j_5)
    im2 = ax2.imshow(jm2, extent=extent, cmap="inferno", vmin=0, vmax=60, aspect="equal")
    cb2 = fig.colorbar(im2, ax=ax2, fraction=0.046, pad=0.03)
    cb2.set_label("|J| [A/mm^2]")
    ax2.set_title(f"B. In5.Cu (L6) FVM |J| @ 3.0 A\nJ_med = {fvm3['layers']['In5.Cu']['j_median_A_mm2']:.2f} A/mm^2 (100% Series Continuity)", fontsize=9.5)
    ax2.set_xlabel("x [mm]")
    ax2.set_ylabel("y [mm]")
    ax2.set_xlim(7, 63)
    ax2.set_ylim(63, 7)

    # Panel C: 4x4 (16x16) Mutual Inductance Heatmap (off-diagonal in uH)
    m_mat = np.array(mut["M_matrix_uH"], dtype=float)
    m_off = m_mat.copy()
    np.fill_diagonal(m_off, np.nan)
    im3 = ax3.imshow(m_off, cmap="coolwarm", vmin=-4.5, vmax=0.5, aspect="equal")
    cb3 = fig.colorbar(im3, ax=ax3, fraction=0.046, pad=0.03)
    cb3.set_label("Off-Diagonal M_ij [uH]")
    ax3.set_xticks(range(0, 16, 2))
    ax3.set_xticklabels([f"C{i+1}" for i in range(0, 16, 2)], fontsize=7.8)
    ax3.set_yticks(range(0, 16, 2))
    ax3.set_yticklabels([f"C{i+1}" for i in range(0, 16, 2)], fontsize=7.8)
    s = mut["summary"]
    ax3.set_title(
        f"C. 4x4 Array Off-Diag M_ij (55 mm Pitch)\nL_self = {s['L_self_uH']:.1f} uH | M_adj = {s['M_adj_x_uH']:.2f}/{s['M_adj_y_uH']:.2f} uH (|k|<=3.36%)",
        fontsize=9.3,
    )
    ax3.set_xlabel("Coil Index")
    ax3.set_ylabel("Coil Index")

    fig.savefig(OUT_DIR / "coil_6l_current_density_and_mutual.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    plot_pareto_and_comparison()
    plot_layer_stack_and_vias()
    plot_fvm_and_mutual()
    print("Generated all 3 verification PNGs successfully.")
