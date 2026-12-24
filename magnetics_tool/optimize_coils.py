#!/usr/bin/env python3
"""Pareto optimization of 6L 2 oz planar coils for the consolidated 8L Steerable-Null Wall+Driver PCB
using kicad-pcb-magnetics (planar_engine).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Dict, List, Tuple

import numpy as np

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-planar-magnetics")

from planar_engine.models.geometry import PCBStackup, PlanarSpiralInductor
from planar_engine.physics.analyzer import compute_spiral_ac_resistance, compute_spiral_capacitance
from planar_engine.physics.inductance import compute_spiral_inductance_greenhouse, compute_spiral_inductance_wheeler

OUT_DIR = "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool"

COIL_DIELECTRICS_M = [0.180e-3, 0.220e-3, 0.200e-3, 0.240e-3, 0.200e-3]
D_L6_L7_M = 0.220e-3
CU_THICK_M = 70.0e-6
MU_0 = 4.0e-7 * math.pi


def make_stackup(vias_per_transition: int = 3) -> PCBStackup:
    return PCBStackup(
        num_layers=6,
        copper_oz=2.0,
        dielectric_thickness_m=0.208e-3,
        layer_dielectric_m=list(COIL_DIELECTRICS_M),
        dielectric_er=4.2,
        dielectric_material="FR4-TG170",
        dielectric_loss_tangent=0.018,
        solder_mask_er=3.5,
        via_drill_m=0.30e-3,
        via_pad_m=0.60e-3,
        via_plating_m=25.0e-6,
        vias_per_transition=vias_per_transition,
        via_clearance_m=0.20e-3,
        via_min_annular_ring_m=0.10e-3,
        via_type="through",
        surface_finish="enig",
    )


def exact_biot_savart_bz_per_amp(spiral: PlanarSpiralInductor, z_eval_m: float) -> Tuple[float, float]:
    z_layers = spiral.stackup.layer_z_centers_m()
    bz_total = 0.0
    m_total = 0.0
    for li, z_l in enumerate(z_layers):
        segs = spiral.centerline_segments_2d(li)
        a = np.array([s[0] for s in segs], dtype=float)
        b = np.array([s[1] for s in segs], dtype=float)
        dl = b - a
        mid = 0.5 * (a + b)
        m_layer = 0.5 * np.sum(mid[:, 0] * dl[:, 1] - mid[:, 1] * dl[:, 0])
        m_total += abs(m_layer)
        dz = z_eval_m + z_l
        r1x, r1y, r1z = -a[:, 0], -a[:, 1], np.full(len(a), -dz)
        r2x, r2y, r2z = -b[:, 0], -b[:, 1], np.full(len(b), -dz)
        r1 = np.sqrt(r1x**2 + r1y**2 + r1z**2)
        r2 = np.sqrt(r2x**2 + r2y**2 + r2z**2)
        cz = r1x * r2y - r1y * r2x
        dot12 = r1x * r2x + r1y * r2y + r1z * r2z
        denom = r1 * r2 * (r1 * r2 + dot12)
        mask = denom > 1e-30
        bz_seg = (MU_0 / (4.0 * math.pi)) * (r1[mask] + r2[mask]) * cz[mask] / denom[mask]
        bz_total += abs(float(np.sum(bz_seg)))
    return bz_total, m_total


def evaluate_candidate(
    name: str,
    shape: str,
    od_mm: float,
    n_layer: int,
    w_mm: float,
    s_mm: float,
    stackup: PCBStackup,
    use_greenhouse: bool = True,
) -> Dict[str, object] | None:
    pitch_mm = w_mm + s_mm
    d_in_mm = od_mm - 2.0 * n_layer * pitch_mm + 2.0 * s_mm
    if d_in_mm < 10.0:
        return None

    sp25 = PlanarSpiralInductor(
        name=name,
        shape=shape,
        outer_diameter_m=od_mm * 1e-3,
        turns_per_layer=n_layer,
        trace_width_m=w_mm * 1e-3,
        trace_spacing_m=s_mm * 1e-3,
        stackup=stackup,
        layers_in_series=True,
        temp_c=25.0,
    )
    sp100 = PlanarSpiralInductor(
        name=name + "_100C",
        shape=shape,
        outer_diameter_m=od_mm * 1e-3,
        turns_per_layer=n_layer,
        trace_width_m=w_mm * 1e-3,
        trace_spacing_m=s_mm * 1e-3,
        stackup=stackup,
        layers_in_series=True,
        temp_c=100.0,
    )

    if use_greenhouse:
        l_h, _ = compute_spiral_inductance_greenhouse(sp25)
    else:
        l_h = compute_spiral_inductance_wheeler(sp25)

    r_dc_25, r_ac_3k, fr_3k = compute_spiral_ac_resistance(sp25, 3e3)
    _, r_ac_500k, fr_500k = compute_spiral_ac_resistance(sp25, 500e3)
    r_dc_100, _, _ = compute_spiral_ac_resistance(sp100, 3e3)
    c_par_f, srf_hz = compute_spiral_capacitance(sp25, l_h)

    bz_110mm_t_per_a, m_z_m2 = exact_biot_savart_bz_per_amp(sp25, 0.110)
    bz_55mm_t_per_a, _ = exact_biot_savart_bz_per_amp(sp25, 0.055)

    eta_b_110 = (bz_110mm_t_per_a * 1e6) / math.sqrt(r_dc_25)
    eta_b_55 = (bz_55mm_t_per_a * 1e6) / math.sqrt(r_dc_25)
    eta_m = (m_z_m2 * 1e4) / math.sqrt(r_dc_25)

    di_pp_500k = 48.0 / (4.0 * l_h * 500e3)
    di_pp_250k = 48.0 / (4.0 * l_h * 250e3)

    xl_3k = 2.0 * math.pi * 3e3 * l_h
    z_3k_100 = math.hypot(r_dc_100, xl_3k)
    v_pk_3a = math.sqrt(2.0) * 3.0 * z_3k_100

    q_3k = (2.0 * math.pi * 3e3 * l_h) / r_ac_3k
    q_500k = (2.0 * math.pi * 500e3 * l_h) / r_ac_500k

    p_1p5a_25 = (1.5**2) * r_dc_25
    p_3a_25 = (3.0**2) * r_dc_25
    p_3a_100 = (3.0**2) * r_dc_100

    area_mm2 = w_mm * 0.070
    j_3a = 3.0 / area_mm2
    j_6a = 6.0 / area_mm2

    len_total_m = sp25.total_length_per_layer_m() * 6.0
    mass_cu_g = len_total_m * (w_mm * 1e-3 * CU_THICK_M) * 8960.0 * 1000.0
    fill_ratio = (od_mm - d_in_mm) / (od_mm + d_in_mm)

    return {
        "name": name,
        "shape": shape,
        "od_mm": od_mm,
        "n_layer": n_layer,
        "n_total": n_layer * 6,
        "w_mm": round(w_mm, 3),
        "s_mm": round(s_mm, 3),
        "pitch_mm": round(pitch_mm, 3),
        "d_in_mm": round(d_in_mm, 3),
        "fill_ratio": round(fill_ratio, 4),
        "len_total_m": round(len_total_m, 4),
        "mass_cu_g": round(mass_cu_g, 3),
        "L_uH": round(l_h * 1e6, 3),
        "R_dc_25C_ohm": round(r_dc_25, 4),
        "R_dc_100C_ohm": round(r_dc_100, 4),
        "R_ac_3kHz_ohm": round(r_ac_3k, 4),
        "R_ac_500kHz_ohm": round(r_ac_500k, 4),
        "FR_3kHz": round(fr_3k, 4),
        "FR_500kHz": round(fr_500k, 4),
        "Q_3kHz": round(q_3k, 3),
        "Q_500kHz": round(q_500k, 2),
        "C_par_pF": round(c_par_f * 1e12, 2),
        "SRF_MHz": round(srf_hz * 1e-6, 3),
        "Bz_110mm_uT_per_A": round(bz_110mm_t_per_a * 1e6, 4),
        "Bz_55mm_uT_per_A": round(bz_55mm_t_per_a * 1e6, 4),
        "m_z_cm2": round(m_z_m2 * 1e4, 2),
        "eta_B_110_uT_per_rtW": round(eta_b_110, 4),
        "eta_B_55_uT_per_rtW": round(eta_b_55, 4),
        "eta_m_cm2_per_rtOhm": round(eta_m, 2),
        "dI_pp_500kHz_A": round(di_pp_500k, 4),
        "dI_pp_250kHz_A": round(di_pp_250k, 4),
        "V_pk_3kHz_3A_100C_V": round(v_pk_3a, 2),
        "P_1p5A_25C_W": round(p_1p5a_25, 3),
        "P_3A_25C_W": round(p_3a_25, 3),
        "P_3A_100C_W": round(p_3a_100, 3),
        "J_3A_A_mm2": round(j_3a, 2),
        "J_6A_A_mm2": round(j_6a, 2),
    }


def main():
    t0 = time.time()
    stackup = make_stackup(vias_per_transition=3)

    # Exact Greenhouse baseline
    baseline = evaluate_candidate("Baseline_11T_1p20_0p40", "rectangular", 48.0, 11, 1.20, 0.40, stackup, use_greenhouse=True)
    assert baseline is not None

    # Fast broad sweep using Wheeler (exact within ~2-3%), then re-evaluate top 50 with exact Greenhouse
    candidates: List[Dict[str, object]] = []
    for shape in ("rectangular", "octagonal"):
        for n_layer in range(7, 15):
            for s_mm in (0.20, 0.25, 0.30, 0.35, 0.40):
                for w_int in range(90, 245, 5):
                    w_mm = w_int / 100.0
                    d_in = 48.0 - 2.0 * n_layer * (w_mm + s_mm) + 2.0 * s_mm
                    if d_in < 10.0:
                        continue
                    res = evaluate_candidate(
                        f"{shape[:4]}_{n_layer}T_w{w_mm:.2f}_s{s_mm:.2f}",
                        shape, 48.0, n_layer, w_mm, s_mm, stackup, use_greenhouse=False
                    )
                    if res is not None:
                        candidates.append(res)

    print(f"Broad sweep: {len(candidates)} feasible candidates in {time.time()-t0:.2f}s.")

    practical = [
        c for c in candidates
        if c["s_mm"] >= 0.25
        and c["L_uH"] >= 80.0
        and c["V_pk_3kHz_3A_100C_V"] <= 30.0
        and c["d_in_mm"] >= 11.0
    ]

    # Re-evaluate top 20 rectangular & top 10 octagonal practical candidates with exact Greenhouse
    rect_prac = sorted([c for c in practical if c["shape"] == "rectangular"], key=lambda c: c["eta_B_110_uT_per_rtW"], reverse=True)
    oct_prac = sorted([c for c in practical if c["shape"] == "octagonal"], key=lambda c: c["eta_B_110_uT_per_rtW"], reverse=True)
    rect_lr = sorted([c for c in practical if c["shape"] == "rectangular" and c["L_uH"] >= 115.0], key=lambda c: c["eta_B_110_uT_per_rtW"], reverse=True)
    rect_s30 = sorted([c for c in practical if c["shape"] == "rectangular" and c["s_mm"] >= 0.30 and c["L_uH"] >= 100.0], key=lambda c: c["eta_B_110_uT_per_rtW"], reverse=True)

    # Deduplicated shortlist for exact Greenhouse verification
    shortlist_keys = set()
    shortlist_specs = []
    for lst, k in [(rect_prac, 12), (oct_prac, 6), (rect_lr, 10), (rect_s30, 8)]:
        for c in lst[:k]:
            key = (c["shape"], c["n_layer"], c["w_mm"], c["s_mm"])
            if key not in shortlist_keys:
                shortlist_keys.add(key)
                shortlist_specs.append(c)

    exact_shortlist = []
    for c in shortlist_specs:
        ex = evaluate_candidate(
            c["name"], c["shape"], c["od_mm"], c["n_layer"], c["w_mm"], c["s_mm"], stackup, use_greenhouse=True
        )
        if ex is not None:
            exact_shortlist.append(ex)
    exact_shortlist.sort(key=lambda c: c["eta_B_110_uT_per_rtW"], reverse=True)

    print(f"Exact Greenhouse shortlist ({len(exact_shortlist)} designs) finished in {time.time()-t0:.2f}s.")
    print("\n=== Baseline vs Exact Greenhouse Top Candidates ===")
    hdr = f"{'Name':<24} {'N':>3} {'w':>4} {'s':>4} {'d_in':>5} {'L(uH)':>6} {'R25':>6} {'R100':>6} {'P3A25':>6} {'etaB110':>7} {'Bz110/A':>7} {'dI500k':>6} {'SRF':>5}"
    print(hdr)
    for c in [baseline] + exact_shortlist[:20]:
        print(
            f"{c['name']:<24} {c['n_total']:>3} {c['w_mm']:>4.2f} {c['s_mm']:>4.2f} "
            f"{c['d_in_mm']:>5.1f} {c['L_uH']:>6.1f} {c['R_dc_25C_ohm']:>6.3f} {c['R_dc_100C_ohm']:>6.3f} "
            f"{c['P_3A_25C_W']:>6.2f} {c['eta_B_110_uT_per_rtW']:>7.3f} {c['Bz_110mm_uT_per_A']:>7.3f} "
            f"{c['dI_pp_500kHz_A']:>6.3f} {c['SRF_MHz']:>5.2f}"
        )

    out = {
        "baseline": baseline,
        "num_candidates": len(candidates),
        "num_practical": len(practical),
        "exact_shortlist": exact_shortlist,
        "all_candidates": candidates,
    }
    with open(os.path.join(OUT_DIR, "pareto_sweep.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nSaved {OUT_DIR}/pareto_sweep.json")


if __name__ == "__main__":
    main()
