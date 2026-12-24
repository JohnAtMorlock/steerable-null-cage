#!/usr/bin/env python3
"""Full multi-physics validation of the optimized rounded-square 6L 2 oz planar coil:
  1. 3-way analytical comparison (True Circular vs Sharp-Square vs Rounded-Square Opt)
  2. FastHenry 3.0.1 3D PEEC cross-check (25 C & 100 C; 1 Hz, 3 kHz, 250 kHz, 500 kHz)
  3. 4x4 (16x16) 3D Neumann Mutual Inductance Matrix at 55 mm pitch
  4. kicad-current-density 2.5D FVM check on test_square_single_coil.kicad_pcb (1.5 A, 3.0 A, 6.0 A)
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict

import numpy as np

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-planar-magnetics")
sys.path.insert(0, "/workspace/weekly-john-lab/kicad-current-density/src")
sys.path.insert(0, "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")

from planar_engine.models.geometry import PlanarSpiralInductor
from planar_engine.physics.analyzer import compute_spiral_ac_resistance, compute_spiral_capacitance
from planar_engine.physics.inductance import compute_spiral_inductance_greenhouse, compute_spiral_image_mutual_inductance
from planar_engine.physics.mutual_inductance import compute_grid_mutual_matrix
from planar_engine.solvers.fasthenry import generate_spiral_fasthenry_inp, run_fasthenry

from kicad_current_density.loader import load as kcd_load
from kicad_current_density.contacts import parse_spec
from kicad_current_density.solver import Settings, solve as kcd_solve
from kicad_current_density import ipc2152

from rounded_square_model import (
    D_L6_L7_M,
    RoundedSquareSpiralInductor,
    exact_biot_savart_bz_per_amp,
    make_8l_coil_stackup,
)

OUT_DIR = Path("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")
SINGLE_PCB = OUT_DIR / "test_square_single_coil.kicad_pcb"


def make_rsq(temp_c: float = 25.0, gp_dist_m: float | None = None, arc_segments: int = 5) -> RoundedSquareSpiralInductor:
    return RoundedSquareSpiralInductor(
        name=f"RoundedSq_Opt_{int(temp_c)}C",
        shape="rectangular",
        outer_diameter_m=48.0e-3,
        turns_per_layer=10,
        trace_width_m=1.50e-3,
        trace_spacing_m=0.25e-3,
        stackup=make_8l_coil_stackup(3),
        layers_in_series=True,
        temp_c=temp_c,
        ground_plane_distance_m=gp_dist_m,
        ground_plane_er=4.2,
        ground_plane_thickness_m=70.0e-6,
        ground_plane_sigma=5.8e7,
        corner_radius_m=5.0e-3,
        min_corner_radius_m=1.50e-3,
        arc_segments=arc_segments,
        trim_inner_stub=True,
    )


def eval_full_analytical(sp25: PlanarSpiralInductor, sp100: PlanarSpiralInductor, label: str, gp_dist_m: float | None = None) -> Dict[str, object]:
    l_h, k01 = compute_spiral_inductance_greenhouse(sp25)
    m_img_h = compute_spiral_image_mutual_inductance(sp25) if gp_dist_m else 0.0
    r_dc_25, r_ac_3k_25, fr_3k_25 = compute_spiral_ac_resistance(sp25, 3e3)
    _, r_ac_250k_25, fr_250k_25 = compute_spiral_ac_resistance(sp25, 250e3)
    _, r_ac_500k_25, fr_500k_25 = compute_spiral_ac_resistance(sp25, 500e3)
    r_dc_100, r_ac_3k_100, _ = compute_spiral_ac_resistance(sp100, 3e3)
    _, r_ac_500k_100, _ = compute_spiral_ac_resistance(sp100, 500e3)
    c_par_f, srf_hz = compute_spiral_capacitance(sp25, l_h)

    bz_110, m_tot = exact_biot_savart_bz_per_amp(sp25, 0.110)
    eta_b = (bz_110 * 1e6) / math.sqrt(r_dc_25)
    q_3k = (2.0 * math.pi * 3e3 * l_h) / r_ac_3k_25
    q_500k = (2.0 * math.pi * 500e3 * l_h) / r_ac_500k_25

    return {
        "label": label,
        "L_uH": round(l_h * 1e6, 3),
        "k01": round(k01, 4),
        "M_img_uH": round(m_img_h * 1e6, 3),
        "R_dc_25C_ohm": round(r_dc_25, 4),
        "R_dc_100C_ohm": round(r_dc_100, 4),
        "R_ac_3kHz_25C_ohm": round(r_ac_3k_25, 4),
        "R_ac_3kHz_100C_ohm": round(r_ac_3k_100, 4),
        "R_ac_250kHz_25C_ohm": round(r_ac_250k_25, 4),
        "R_ac_500kHz_25C_ohm": round(r_ac_500k_25, 4),
        "R_ac_500kHz_100C_ohm": round(r_ac_500k_100, 4),
        "FR_3kHz_25C": round(fr_3k_25, 4),
        "FR_500kHz_25C": round(fr_500k_25, 4),
        "Q_3kHz_25C": round(q_3k, 3),
        "Q_500kHz_25C": round(q_500k, 2),
        "C_par_pF": round(c_par_f * 1e12, 2),
        "SRF_MHz": round(srf_hz * 1e-6, 3),
        "Bz_110mm_uT_per_A": round(bz_110 * 1e6, 4),
        "m_Am2_per_A": round(m_tot, 6),
        "eta_B_110mm_uT_per_rtW": round(eta_b, 4),
        "P_dc_3A_25C_W": round(9.0 * r_dc_25, 3),
        "P_dc_3A_100C_W": round(9.0 * r_dc_100, 3),
        "P_wall16_3A_25C_W": round(16.0 * 9.0 * r_dc_25, 2),
        "dI_pp_48V_500kHz_A": round(48.0 / (4.0 * l_h * 500e3), 4) if l_h > 0 else None,
    }


def run_fasthenry_check() -> Dict[str, object]:
    print("\n--- Running FastHenry 3.0.1 3D PEEC (Rounded-Square Opt) ---")
    t0 = time.time()
    os.environ["PATH"] = "/workspace/pcb-magnetics/bin:" + os.environ.get("PATH", "")

    results = {}
    for label, temp_c, freqs in [
        ("25C", 25.0, [1.0, 3e3, 250e3, 500e3]),
        ("100C", 100.0, [1.0, 3e3, 500e3]),
    ]:
        # arc_segments=3 gives <0.6% sagitta error with fast PEEC solve
        sp = make_rsq(temp_c=temp_c, arc_segments=3)
        inp = generate_spiral_fasthenry_inp(sp, fmin_hz=3e3, fmax_hz=1e6, ndec=1.0, nwinc=3, nhinc=2)
        base_lines = [ln for ln in inp.splitlines() if not ln.strip().lower().startswith(".freq")]
        end_idx = next(i for i, ln in enumerate(base_lines) if ln.strip().lower() == ".end")
        pts = {}
        for f in freqs:
            lines_f = base_lines[:end_idx] + [f".freq fmin={f:.1f} fmax={f:.1f} ndec=1"] + base_lines[end_idx:]
            fh_res = run_fasthenry("\n".join(lines_f) + "\n", timeout_s=180.0)
            z = fh_res.z_matrices[0][0, 0]
            r_ohm = float(np.real(z))
            l_uh = float(np.imag(z) / (2.0 * math.pi * f)) * 1e6
            pts[f"{f:.0f}Hz"] = {
                "freq_hz": f,
                "R_ohm": round(r_ohm, 4),
                "L_uH": round(l_uh, 3),
                "Q": round((2.0 * math.pi * f * l_uh * 1e-6) / r_ohm, 3) if r_ohm > 0 else 0.0,
            }
            print(f"  FastHenry {label} @ {f:>9.0f} Hz: R = {r_ohm:.4f} Ohm, L = {l_uh:.3f} uH, Q = {pts[f'{f:.0f}Hz']['Q']}")
        results[label] = pts
    print(f"FastHenry completed in {time.time()-t0:.1f}s.")
    return results


def run_mutual_matrix() -> Dict[str, object]:
    print("\n--- Computing 4x4 Mutual Inductance Matrix (55 mm pitch, Rounded-Square) ---")
    t0 = time.time()
    sp = make_rsq(temp_c=25.0, arc_segments=3)
    res = compute_grid_mutual_matrix(sp, rows=4, cols=4, pitch_x_mm=55.0, pitch_y_mm=55.0)
    m_uh = res.m_matrix_h * 1e6
    k_mat = res.k_matrix

    summary = {
        "grid": "4x4",
        "pitch_x_mm": 55.0,
        "pitch_y_mm": 55.0,
        "L_self_uH": round(float(m_uh[0, 0]), 3),
        "M_adj_x_uH": round(float(m_uh[0, 1]), 4),
        "k_adj_x": round(float(k_mat[0, 1]), 5),
        "M_adj_y_uH": round(float(m_uh[0, 4]), 4),
        "k_adj_y": round(float(k_mat[0, 4]), 5),
        "M_diag_uH": round(float(m_uh[0, 5]), 4),
        "k_diag": round(float(k_mat[0, 5]), 5),
        "M_2pitch_uH": round(float(m_uh[0, 2]), 4),
        "k_2pitch": round(float(k_mat[0, 2]), 5),
        "max_offdiag_abs_M_uH": round(float(np.max(np.abs(m_uh - np.diag(np.diag(m_uh))))), 4),
        "max_offdiag_abs_k": round(float(np.max(np.abs(k_mat - np.diag(np.diag(k_mat))))), 5),
        "eigenvalues_L_uH_min_max": [
            round(float(np.min(np.linalg.eigvalsh(m_uh))), 3),
            round(float(np.max(np.linalg.eigvalsh(m_uh))), 3),
        ],
    }
    print("Mutual matrix summary:", json.dumps(summary, indent=2))
    print(f"Mutual matrix completed in {time.time()-t0:.2f}s.")

    mut_json = {
        "summary": summary,
        "M_matrix_uH": [[round(float(v), 5) for v in row] for row in m_uh],
        "k_matrix": [[round(float(v), 6) for v in row] for row in k_mat],
    }
    (OUT_DIR / "square_mutual_matrix_4x4.json").write_text(json.dumps(mut_json, indent=2) + "\n")

    with open(OUT_DIR / "square_mutual_matrix_4x4.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Coil"] + [f"CH{i:02d}_uH" for i in range(1, 17)])
        for i in range(16):
            w.writerow([f"CH{i+1:02d}"] + [f"{m_uh[i, j]:.5f}" for j in range(16)])

    return summary


def run_fvm_check() -> Dict[str, object]:
    print("\n--- Running kicad-current-density 2.5D FVM (1.5 A, 3.0 A, 6.0 A) ---")
    t0 = time.time()
    snap, _ = kcd_load(str(SINGLE_PCB), ["CH01_COIL"], False)
    settings = Settings(
        cell_mm=0.15,
        temperature_c=25.0,
        plating_um=25.0,
        default_copper_um=70.0,
        use_stackup_thickness=True,
        balance="error",
        solver="auto",
        j_avg_disc_mm=0.5,
    )

    fvm_runs = {}
    saved_3a = None
    for i_a in (1.5, 3.0, 6.0):
        c_in = parse_spec(snap, f"J1_IN.1=+{i_a}", "CH01_COIL")
        c_out = parse_spec(snap, f"J1_OUT.1=-{i_a}", "CH01_COIL")
        res = kcd_solve(snap, ["CH01_COIL"], [c_in, c_out], settings)
        if i_a == 3.0:
            saved_3a = res

        layer_stats = {}
        coil_j_max = 0.0
        coil_j_med = 0.0
        for ln in res.layers:
            j_arr = res.j_amm2[ln]
            nz = j_arr[j_arr > 0.01]
            if len(nz) == 0:
                continue
            p_layer = float(np.sum(res.p_wmm2[ln]) * (res.grid.h ** 2))
            jmax = float(np.max(nz))
            jmed = float(np.median(nz))
            layer_stats[ln] = {
                "j_max_A_mm2": round(jmax, 2),
                "j_p95_A_mm2": round(float(np.percentile(nz, 95)), 2),
                "j_median_A_mm2": round(jmed, 2),
                "j_max_over_med": round(jmax / jmed, 3) if jmed > 0 else 0.0,
                "power_W": round(p_layer, 4),
            }
            if ln in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu"):
                coil_j_max = max(coil_j_max, jmax)
                coil_j_med = jmed

        via_list = []
        max_j_via, max_i_via, max_dt_via = 0.0, 0.0, 0.0
        for v in res.vias:
            i_v = float(getattr(v, "i_max", getattr(v, "current_a", 0.0)))
            j_v = float(getattr(v, "j_max", getattr(v, "j_amm2", 0.0)))
            dt_v = float(getattr(v, "dt_c", getattr(v, "temp_rise_c", 0.0)))
            max_j_via = max(max_j_via, abs(j_v))
            max_i_via = max(max_i_via, abs(i_v))
            max_dt_via = max(max_dt_via, dt_v)
            via_list.append({
                "x": round(float(v.x), 3),
                "y": round(float(v.y), 3),
                "current_A": round(i_v, 4),
                "j_amm2": round(j_v, 2),
                "dt_c": round(dt_v, 2),
            })

        w_mil = 1.50 / 0.0254
        t_mil = 0.070 / 0.0254
        dt_int = float(ipc2152.delta_t(i_a, w_mil, t_mil, internal=True))
        dt_ext = float(ipc2152.delta_t(i_a, w_mil, t_mil, internal=False))

        totals = dict(res.totals) if isinstance(res.totals, dict) else {}
        r_eff = float(totals.get("r_eff_ohm", totals.get("r_ohm", 0.0)))
        v_drop = float(totals.get("v_drop_v", totals.get("dv_v", 0.0)))
        p_tot = float(totals.get("p_total_w", totals.get("power_w", 0.0)))
        if r_eff == 0.0 and p_tot > 0:
            r_eff = p_tot / (i_a ** 2)
        if v_drop == 0.0:
            v_drop = i_a * r_eff

        fvm_runs[f"{i_a:.1f}A"] = {
            "I_A": i_a,
            "R_eff_ohm": round(r_eff, 4),
            "V_drop_V": round(v_drop, 4),
            "P_total_W": round(p_tot, 4),
            "coil_j_max_A_mm2": round(coil_j_max, 2),
            "coil_j_med_A_mm2": round(coil_j_med, 2),
            "corner_crowding_jmax_over_jmed": round(coil_j_max / coil_j_med, 3) if coil_j_med > 0 else 0.0,
            "ipc2152_internal_dT_C": round(dt_int, 2),
            "ipc2152_internal_Tmax_C": round(25.0 + dt_int, 2),
            "ipc2152_external_dT_C": round(dt_ext, 2),
            "via_max_I_A": round(max_i_via, 4),
            "via_max_J_A_mm2": round(max_j_via, 2),
            "via_max_dT_C": round(max_dt_via, 2),
            "via_max_T_C": round(25.0 + max_dt_via, 2),
            "layer_stats": layer_stats,
            "vias": via_list,
        }
        print(f"  FVM {i_a:.1f} A: R_eff={r_eff:.4f} Ohm, P={p_tot:.3f} W, J_med={coil_j_med:.2f}, J_max={coil_j_max:.2f} (ratio={coil_j_max/coil_j_med:.2f}x), IPC_Tmax={25+dt_int:.1f} C, via_Jmax={max_j_via:.1f} A/mm2 (T_via={25+max_dt_via:.1f} C)")

    if saved_3a is not None:
        np.savez_compressed(
            OUT_DIR / "square_fvm_3a_fields.npz",
            x0=saved_3a.grid.x0,
            y0=saved_3a.grid.y0,
            h=saved_3a.grid.h,
            **{f"J_{ln.replace('.', '_')}": saved_3a.j_amm2[ln].astype(np.float32) for ln in saved_3a.layers},
        )
    print(f"2.5D FVM completed in {time.time()-t0:.1f}s.")
    return fvm_runs


def main():
    t0 = time.time()
    st = make_8l_coil_stackup(3)

    sp_circ_25 = PlanarSpiralInductor(
        name="Circular_10T_1p50_0p25", shape="circular", outer_diameter_m=48.0e-3,
        turns_per_layer=10, trace_width_m=1.50e-3, trace_spacing_m=0.25e-3,
        stackup=st, layers_in_series=True, temp_c=25.0,
    )
    sp_circ_100 = PlanarSpiralInductor(
        name="Circular_10T_1p50_0p25_100C", shape="circular", outer_diameter_m=48.0e-3,
        turns_per_layer=10, trace_width_m=1.50e-3, trace_spacing_m=0.25e-3,
        stackup=st, layers_in_series=True, temp_c=100.0,
    )
    sp_sharp_25 = PlanarSpiralInductor(
        name="SharpSquare_10T_1p50_0p25", shape="rectangular", outer_diameter_m=48.0e-3,
        turns_per_layer=10, trace_width_m=1.50e-3, trace_spacing_m=0.25e-3,
        stackup=st, layers_in_series=True, temp_c=25.0,
    )
    sp_sharp_100 = PlanarSpiralInductor(
        name="SharpSquare_10T_1p50_0p25_100C", shape="rectangular", outer_diameter_m=48.0e-3,
        turns_per_layer=10, trace_width_m=1.50e-3, trace_spacing_m=0.25e-3,
        stackup=st, layers_in_series=True, temp_c=100.0,
    )
    sp_rsq_25 = make_rsq(temp_c=25.0, arc_segments=5)
    sp_rsq_100 = make_rsq(temp_c=100.0, arc_segments=5)
    sp_rsq_l7 = make_rsq(temp_c=25.0, gp_dist_m=D_L6_L7_M, arc_segments=5)

    ana_circ = eval_full_analytical(sp_circ_25, sp_circ_100, "True Circular (10T x 6L, w=1.50, s=0.25)")
    ana_sharp = eval_full_analytical(sp_sharp_25, sp_sharp_100, "Sharp-Square (coil_6l_2oz_opt)")
    ana_rsq = eval_full_analytical(sp_rsq_25, sp_rsq_100, "Rounded-Square Opt (coil_6l_2oz_square_opt, r_out=5.0mm)")
    ana_rsq_l7 = eval_full_analytical(sp_rsq_l7, sp_rsq_100, "Rounded-Square Opt + Unslotted L7 PGND", gp_dist_m=D_L6_L7_M)

    print("=== 3-WAY ANALYTICAL COMPARISON ===")
    for rec in (ana_circ, ana_sharp, ana_rsq):
        gain_c = (rec["eta_B_110mm_uT_per_rtW"] / ana_circ["eta_B_110mm_uT_per_rtW"] - 1.0) * 100.0
        gain_s = (rec["eta_B_110mm_uT_per_rtW"] / ana_sharp["eta_B_110mm_uT_per_rtW"] - 1.0) * 100.0
        print(f"  {rec['label']}: L={rec['L_uH']} uH, R25={rec['R_dc_25C_ohm']} Ohm, R100={rec['R_dc_100C_ohm']} Ohm, eta={rec['eta_B_110mm_uT_per_rtW']} uT/rtW ({gain_c:+.2f}% vs circ, {gain_s:+.2f}% vs sharp), SRF={rec['SRF_MHz']} MHz")

    fh = run_fasthenry_check()
    mut = run_mutual_matrix()
    fvm = run_fvm_check()

    # Load DRC JSONs
    drc_single = json.loads((OUT_DIR / "test_square_single_coil_drc.json").read_text())
    drc_array = json.loads((OUT_DIR / "test_square_4x4_array_drc.json").read_text())
    geom = json.loads((OUT_DIR / "coil_6l_2oz_square_opt_geometry.json").read_text())

    out = {
        "params": geom["params"],
        "zero_bypass_audit": geom["zero_bypass_audit"],
        "three_way_analytical": {
            "circular_10T": ana_circ,
            "sharp_square_opt": ana_sharp,
            "rounded_square_opt": ana_rsq,
            "rounded_square_with_unslotted_L7": ana_rsq_l7,
        },
        "fasthenry_3d_peec": fh,
        "mutual_matrix_4x4_summary": mut,
        "fvm_2_5d": fvm,
        "drc": {
            "single_coil": {
                "errors": sum(1 for v in drc_single.get("violations", []) if v.get("severity") == "error"),
                "warnings": sum(1 for v in drc_single.get("violations", []) if v.get("severity") == "warning"),
                "unconnected": len(drc_single.get("unconnected_items", [])),
            },
            "array_4x4": {
                "errors": sum(1 for v in drc_array.get("violations", []) if v.get("severity") == "error"),
                "warnings": sum(1 for v in drc_array.get("violations", []) if v.get("severity") == "warning"),
                "unconnected": len(drc_array.get("unconnected_items", [])),
            },
        },
    }
    (OUT_DIR / "square_validation_results.json").write_text(json.dumps(out, indent=2) + "\n")
    print(f"\nSaved square_validation_results.json in {time.time()-t0:.1f}s!")


if __name__ == "__main__":
    main()
