#!/usr/bin/env python3
"""3-way Pareto optimization: True Circular vs Sharp-Square vs Rounded-Square 6L 2 oz coils (OD = 48.0 mm)."""
from __future__ import annotations

import json
import math
import sys
import time
from typing import Dict, List

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-planar-magnetics")
sys.path.insert(0, "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")

from planar_engine.models.geometry import PlanarSpiralInductor
from planar_engine.physics.analyzer import compute_spiral_ac_resistance, compute_spiral_capacitance
from planar_engine.physics.inductance import compute_spiral_inductance_greenhouse, compute_spiral_inductance_wheeler

from rounded_square_model import (
    RoundedSquareSpiralInductor,
    exact_biot_savart_bz_per_amp,
    make_8l_coil_stackup,
)

OUT_DIR = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool"


def eval_spiral(sp25: PlanarSpiralInductor, sp100: PlanarSpiralInductor, use_greenhouse: bool = True) -> Dict[str, object]:
    if use_greenhouse:
        l_h, _ = compute_spiral_inductance_greenhouse(sp25)
    else:
        l_h = compute_spiral_inductance_wheeler(sp25)

    r_dc_25, r_ac_3k, fr_3k = compute_spiral_ac_resistance(sp25, 3e3)
    _, r_ac_500k, fr_500k = compute_spiral_ac_resistance(sp25, 500e3)
    r_dc_100, _, _ = compute_spiral_ac_resistance(sp100, 3e3)
    c_par_f, srf_hz = compute_spiral_capacitance(sp25, l_h)

    bz_110, m_tot = exact_biot_savart_bz_per_amp(sp25, 0.110)
    eta_b = (bz_110 * 1e6) / math.sqrt(r_dc_25)  # uT / sqrt(W) @ 25 C
    p_3a_25 = (3.0**2) * r_dc_25
    p_3a_100 = (3.0**2) * r_dc_100
    di_pp_500k = 48.0 / (4.0 * 500e3 * max(l_h, 1e-12))
    q_3k = (2.0 * math.pi * 3e3 * l_h) / r_ac_3k
    q_500k = (2.0 * math.pi * 500e3 * l_h) / r_ac_500k

    d_in_mm = (sp25.outer_diameter_m - 2.0 * sp25.turns_per_layer * sp25.pitch_m + 2.0 * sp25.trace_spacing_m) * 1e3

    return {
        "name": sp25.name,
        "shape": getattr(sp25, "corner_radius_m", None) and "rounded_square" or sp25.shape,
        "od_mm": round(sp25.outer_diameter_m * 1e3, 2),
        "oh_mm": round((sp25.outer_height_m if sp25.outer_height_m is not None else sp25.outer_diameter_m) * 1e3, 2),
        "n_layer": int(sp25.turns_per_layer),
        "n_total": int(sp25.turns_per_layer * sp25.stackup.num_layers),
        "w_mm": round(sp25.trace_width_m * 1e3, 3),
        "s_mm": round(sp25.trace_spacing_m * 1e3, 3),
        "r_corner_mm": round(getattr(sp25, "corner_radius_m", 0.0) * 1e3, 2),
        "d_in_mm": round(d_in_mm, 2),
        "length_m": round(sum(math.hypot(b[0]-a[0], b[1]-a[1]) for li in range(sp25.stackup.num_layers) for a, b in sp25.centerline_segments_2d(li)), 4),
        "L_uH": round(l_h * 1e6, 3),
        "R_dc_25_ohm": round(r_dc_25, 4),
        "R_dc_100_ohm": round(r_dc_100, 4),
        "R_ac_3k_ohm": round(r_ac_3k, 4),
        "R_ac_500k_ohm": round(r_ac_500k, 4),
        "F_R_500k": round(fr_500k, 3),
        "Q_3k": round(q_3k, 3),
        "Q_500k": round(q_500k, 2),
        "C_par_pF": round(c_par_f * 1e12, 2),
        "SRF_MHz": round(srf_hz * 1e-6, 3),
        "P_dc_3A_25C_W": round(p_3a_25, 3),
        "P_dc_3A_100C_W": round(p_3a_100, 3),
        "dI_pp_500k_A": round(di_pp_500k, 4),
        "Bz_110mm_uT_per_A": round(bz_110 * 1e6, 4),
        "m_Am2_per_A": round(m_tot, 6),
        "eta_B_110mm_uT_per_rtW": round(eta_b, 4),
    }


def main():
    t0 = time.time()
    stackup = make_8l_coil_stackup(3)

    # 1. Existing sharp-corner square optimum (exact reference)
    sp_sharp_25 = PlanarSpiralInductor(
        name="SharpSquare_Opt_10T_1p50_0p25",
        shape="rectangular",
        outer_diameter_m=48.0e-3,
        turns_per_layer=10,
        trace_width_m=1.50e-3,
        trace_spacing_m=0.25e-3,
        stackup=stackup,
        layers_in_series=True,
        temp_c=25.0,
    )
    sp_sharp_100 = PlanarSpiralInductor(
        name="SharpSquare_Opt_10T_1p50_0p25_100C",
        shape="rectangular",
        outer_diameter_m=48.0e-3,
        turns_per_layer=10,
        trace_width_m=1.50e-3,
        trace_spacing_m=0.25e-3,
        stackup=stackup,
        layers_in_series=True,
        temp_c=100.0,
    )
    sharp_ref = eval_spiral(sp_sharp_25, sp_sharp_100, use_greenhouse=True)
    print(f"Sharp-Square ref: L={sharp_ref['L_uH']} uH, R25={sharp_ref['R_dc_25_ohm']} Ohm, eta={sharp_ref['eta_B_110mm_uT_per_rtW']} uT/rtW")

    # 2. True Circular sweep (OD = 48.0 mm) — fast pass with Wheeler + exact Biot-Savart, then Greenhouse on top 15
    circ_fast = []
    for n_l in range(7, 13):
        for w_i in range(110, 210, 5):
            w_mm = w_i / 100.0
            for s_mm in (0.20, 0.25, 0.30, 0.35):
                d_in = 48.0 - 2.0 * n_l * (w_mm + s_mm) + 2.0 * s_mm
                if d_in < 11.5:
                    continue
                sp25 = PlanarSpiralInductor(
                    name=f"Circ_{n_l}T_w{w_mm:.2f}_s{s_mm:.2f}",
                    shape="circular",
                    outer_diameter_m=48.0e-3,
                    turns_per_layer=n_l,
                    trace_width_m=w_mm * 1e-3,
                    trace_spacing_m=s_mm * 1e-3,
                    stackup=stackup,
                    layers_in_series=True,
                    temp_c=25.0,
                )
                sp100 = PlanarSpiralInductor(
                    name=sp25.name + "_100C",
                    shape="circular",
                    outer_diameter_m=48.0e-3,
                    turns_per_layer=n_l,
                    trace_width_m=w_mm * 1e-3,
                    trace_spacing_m=s_mm * 1e-3,
                    stackup=stackup,
                    layers_in_series=True,
                    temp_c=100.0,
                )
                rec = eval_spiral(sp25, sp100, use_greenhouse=False)
                if rec["L_uH"] >= 80.0 and rec["SRF_MHz"] >= 1.5:
                    circ_fast.append(rec)

    # Pick best circular at s>=0.25 and L>=100 uH (same practical constraints as sharp-square opt) + overall max-eta circular
    circ_practical = [c for c in circ_fast if c["s_mm"] >= 0.25 and c["L_uH"] >= 100.0]
    circ_practical.sort(key=lambda r: r["eta_B_110mm_uT_per_rtW"], reverse=True)
    circ_all_sorted = sorted(circ_fast, key=lambda r: r["eta_B_110mm_uT_per_rtW"], reverse=True)
    # Re-evaluate top circular candidates with exact Greenhouse (note: 32-gon circular Greenhouse takes ~2-3s each)
    circ_top_gh = []
    seen = set()
    for cand in (circ_practical[:3] + circ_all_sorted[:2] + [c for c in circ_fast if c["n_layer"] == 10 and c["w_mm"] == 1.50 and c["s_mm"] == 0.25]):
        key = (cand["n_layer"], cand["w_mm"], cand["s_mm"])
        if key in seen:
            continue
        seen.add(key)
        sp25 = PlanarSpiralInductor(
            name=cand["name"], shape="circular", outer_diameter_m=48.0e-3,
            turns_per_layer=cand["n_layer"], trace_width_m=cand["w_mm"]*1e-3,
            trace_spacing_m=cand["s_mm"]*1e-3, stackup=stackup, layers_in_series=True, temp_c=25.0,
        )
        sp100 = PlanarSpiralInductor(
            name=cand["name"]+"_100C", shape="circular", outer_diameter_m=48.0e-3,
            turns_per_layer=cand["n_layer"], trace_width_m=cand["w_mm"]*1e-3,
            trace_spacing_m=cand["s_mm"]*1e-3, stackup=stackup, layers_in_series=True, temp_c=100.0,
        )
        circ_top_gh.append(eval_spiral(sp25, sp100, use_greenhouse=True))

    circ_opt = max([c for c in circ_top_gh if c["s_mm"] >= 0.25 and c["n_layer"] == 10], key=lambda r: r["eta_B_110mm_uT_per_rtW"])
    circ_max_eta = max(circ_top_gh, key=lambda r: r["eta_B_110mm_uT_per_rtW"])
    print(f"Circular 10T opt: {circ_opt['name']} L={circ_opt['L_uH']} uH, R25={circ_opt['R_dc_25_ohm']} Ohm, eta={circ_opt['eta_B_110mm_uT_per_rtW']} uT/rtW")
    print(f"Circular max-eta: {circ_max_eta['name']} L={circ_max_eta['L_uH']} uH, R25={circ_max_eta['R_dc_25_ohm']} Ohm, eta={circ_max_eta['eta_B_110mm_uT_per_rtW']} uT/rtW")

    # 3. Rounded-Square sweep (OD = 48.0 mm): fast pass with Wheeler + exact Biot-Savart, then Greenhouse on finalists
    rsq_fast = []
    for n_l in range(8, 12):
        for w_i in range(120, 200, 5):
            w_mm = w_i / 100.0
            for s_mm in (0.25, 0.30):
                d_in = 48.0 - 2.0 * n_l * (w_mm + s_mm) + 2.0 * s_mm
                if d_in < 12.0:
                    continue
                for r_mm in (2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0):
                    sp25 = RoundedSquareSpiralInductor(
                        name=f"RSq_{n_l}T_w{w_mm:.2f}_s{s_mm:.2f}_r{r_mm:.1f}",
                        shape="rectangular",
                        outer_diameter_m=48.0e-3,
                        turns_per_layer=n_l,
                        trace_width_m=w_mm * 1e-3,
                        trace_spacing_m=s_mm * 1e-3,
                        stackup=stackup,
                        layers_in_series=True,
                        temp_c=25.0,
                        corner_radius_m=r_mm * 1e-3,
                        min_corner_radius_m=1.0e-3,
                        arc_segments=4,
                    )
                    sp100 = RoundedSquareSpiralInductor(
                        name=sp25.name + "_100C",
                        shape="rectangular",
                        outer_diameter_m=48.0e-3,
                        turns_per_layer=n_l,
                        trace_width_m=w_mm * 1e-3,
                        trace_spacing_m=s_mm * 1e-3,
                        stackup=stackup,
                        layers_in_series=True,
                        temp_c=100.0,
                        corner_radius_m=r_mm * 1e-3,
                        min_corner_radius_m=1.0e-3,
                        arc_segments=4,
                    )
                    rec = eval_spiral(sp25, sp100, use_greenhouse=False)
                    rsq_fast.append(rec)

    print(f"Evaluated {len(rsq_fast)} rounded-square candidates in {time.time()-t0:.1f}s")

    # Radius sweep at fixed 10T, w=1.50, s=0.25 with exact Greenhouse (shows r_opt curve!)
    radius_curve = []
    for r_mm in (0.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 10.0):
        if r_mm == 0.0:
            radius_curve.append(dict(sharp_ref, r_corner_mm=0.0))
            continue
        sp25 = RoundedSquareSpiralInductor(
            name=f"RSq_10T_w1.50_s0.25_r{r_mm:.1f}",
            shape="rectangular",
            outer_diameter_m=48.0e-3,
            turns_per_layer=10,
            trace_width_m=1.50e-3,
            trace_spacing_m=0.25e-3,
            stackup=stackup,
            layers_in_series=True,
            temp_c=25.0,
            corner_radius_m=r_mm * 1e-3,
            min_corner_radius_m=1.0e-3,
            arc_segments=4,
        )
        sp100 = RoundedSquareSpiralInductor(
            name=sp25.name + "_100C",
            shape="rectangular",
            outer_diameter_m=48.0e-3,
            turns_per_layer=10,
            trace_width_m=1.50e-3,
            trace_spacing_m=0.25e-3,
            stackup=stackup,
            layers_in_series=True,
            temp_c=100.0,
            corner_radius_m=r_mm * 1e-3,
            min_corner_radius_m=1.0e-3,
            arc_segments=4,
        )
        radius_curve.append(eval_spiral(sp25, sp100, use_greenhouse=True))

    print("\n=== CORNER RADIUS SWEEP (10T x 6L, w=1.50, s=0.25, exact Greenhouse) ===")
    for rc in radius_curve:
        print(f"  r={rc['r_corner_mm']:4.1f} mm: L={rc['L_uH']:7.2f} uH, R25={rc['R_dc_25_ohm']:.4f} Ohm, Bz={rc['Bz_110mm_uT_per_A']:.4f} uT/A, eta={rc['eta_B_110mm_uT_per_rtW']:.4f} uT/rtW, SRF={rc['SRF_MHz']:.3f} MHz")

    # Top rounded-square candidates per turn count (N=8,9,10,11) at s=0.25 -> Greenhouse
    rsq_finalists = []
    for n_l in (8, 9, 10, 11):
        sub = [c for c in rsq_fast if c["n_layer"] == n_l and c["s_mm"] == 0.25]
        if not sub:
            continue
        best = max(sub, key=lambda r: r["eta_B_110mm_uT_per_rtW"])
        sp25 = RoundedSquareSpiralInductor(
            name=best["name"], shape="rectangular", outer_diameter_m=48.0e-3,
            turns_per_layer=best["n_layer"], trace_width_m=best["w_mm"]*1e-3,
            trace_spacing_m=best["s_mm"]*1e-3, stackup=stackup, layers_in_series=True, temp_c=25.0,
            corner_radius_m=best["r_corner_mm"]*1e-3, min_corner_radius_m=1.0e-3, arc_segments=4,
        )
        sp100 = RoundedSquareSpiralInductor(
            name=best["name"]+"_100C", shape="rectangular", outer_diameter_m=48.0e-3,
            turns_per_layer=best["n_layer"], trace_width_m=best["w_mm"]*1e-3,
            trace_spacing_m=best["s_mm"]*1e-3, stackup=stackup, layers_in_series=True, temp_c=100.0,
            corner_radius_m=best["r_corner_mm"]*1e-3, min_corner_radius_m=1.0e-3, arc_segments=4,
        )
        rsq_finalists.append(eval_spiral(sp25, sp100, use_greenhouse=True))

    print("\n=== ROUNDED-SQUARE FINALISTS BY TURN COUNT (s=0.25, exact Greenhouse) ===")
    for rf in rsq_finalists:
        print(f"  {rf['name']}: d_in={rf['d_in_mm']} mm, L={rf['L_uH']:.2f} uH, R25={rf['R_dc_25_ohm']:.4f} Ohm, dI={rf['dI_pp_500k_A']:.3f} A, eta={rf['eta_B_110mm_uT_per_rtW']:.4f} uT/rtW, SRF={rf['SRF_MHz']:.3f} MHz")

    # 4. Also evaluate a 50 x 32 mm rounded-rectangle reference (to show why 48x48 on L1-L6 is far better!)
    sp_50x32_25 = RoundedSquareSpiralInductor(
        name="RoundedRect_50x32_7T_w1.30_s0.25_r5.0",
        shape="rectangular",
        outer_diameter_m=50.0e-3,
        outer_height_m=32.0e-3,
        turns_per_layer=7,
        trace_width_m=1.30e-3,
        trace_spacing_m=0.25e-3,
        stackup=stackup,
        layers_in_series=True,
        temp_c=25.0,
        corner_radius_m=5.0e-3,
        min_corner_radius_m=1.0e-3,
        arc_segments=4,
    )
    sp_50x32_100 = RoundedSquareSpiralInductor(
        name=sp_50x32_25.name + "_100C",
        shape="rectangular",
        outer_diameter_m=50.0e-3,
        outer_height_m=32.0e-3,
        turns_per_layer=7,
        trace_width_m=1.30e-3,
        trace_spacing_m=0.25e-3,
        stackup=stackup,
        layers_in_series=True,
        temp_c=100.0,
        corner_radius_m=5.0e-3,
        min_corner_radius_m=1.0e-3,
        arc_segments=4,
    )
    rect_50x32_ref = eval_spiral(sp_50x32_25, sp_50x32_100, use_greenhouse=True)
    print(f"\n50x32 mm island-only ref: L={rect_50x32_ref['L_uH']:.2f} uH, R25={rect_50x32_ref['R_dc_25_ohm']:.4f} Ohm, eta={rect_50x32_ref['eta_B_110mm_uT_per_rtW']:.4f} uT/rtW")

    out = {
        "sharp_square_ref": sharp_ref,
        "circular_10T_opt": circ_opt,
        "circular_max_eta": circ_max_eta,
        "circular_top_greenhouse": circ_top_gh,
        "circular_sweep_count": len(circ_fast),
        "rounded_square_sweep_count": len(rsq_fast),
        "radius_curve_10T_1p50_0p25": radius_curve,
        "rounded_square_finalists": rsq_finalists,
        "rect_50x32_island_ref": rect_50x32_ref,
        "circular_sweep_sample": circ_all_sorted[:60],
        "rounded_square_sweep_sample": sorted(rsq_fast, key=lambda r: r["eta_B_110mm_uT_per_rtW"], reverse=True)[:120],
    }
    with open(f"{OUT_DIR}/square_pareto_sweep.json", "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nSaved square_pareto_sweep.json in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
