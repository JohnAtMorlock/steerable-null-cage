#!/usr/bin/env python3
"""Full multi-physics validation of the optimized 6L 2 oz planar coil:
  1. planar_engine analytical (free-space & L7 PGND image limit, 25 C & 100 C, 3 kHz & 500 kHz)
  2. FastHenry 3.0.1 3D PEEC cross-check
  3. 4x4 (16x16) Mutual Inductance Matrix at 55 mm pitch
  4. kicad-current-density 2.5D FVM current-density & thermal hotspot check (1.5 A, 3.0 A, 6.0 A)
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys
import time
from pathlib import Path
from typing import Dict, List

import numpy as np

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-planar-magnetics")
sys.path.insert(0, "/workspace/weekly-john-lab/kicad-current-density/src")

from planar_engine.models.geometry import PCBStackup, PlanarSpiralInductor
from planar_engine.physics.analyzer import compute_spiral_ac_resistance, compute_spiral_capacitance
from planar_engine.physics.inductance import compute_spiral_inductance_greenhouse, compute_spiral_image_mutual_inductance
from planar_engine.physics.mutual_inductance import compute_grid_mutual_matrix
from planar_engine.solvers.fasthenry import generate_spiral_fasthenry_inp, run_fasthenry

OUT_DIR = Path("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")
SINGLE_PCB = OUT_DIR / "test_single_coil.kicad_pcb"

DIELECTRICS_COIL_M = [0.180e-3, 0.220e-3, 0.200e-3, 0.240e-3, 0.200e-3]
D_L6_L7_M = 0.220e-3


def make_stackup(vias_per_transition: int = 3) -> PCBStackup:
    return PCBStackup(
        num_layers=6,
        copper_oz=2.0,
        dielectric_thickness_m=0.208e-3,
        layer_dielectric_m=list(DIELECTRICS_COIL_M),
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


def make_spiral(name: str, n_layer: int, w_mm: float, s_mm: float, temp_c: float = 25.0, gp_dist_m: float | None = None) -> PlanarSpiralInductor:
    return PlanarSpiralInductor(
        name=name,
        shape="rectangular",
        outer_diameter_m=48.0e-3,
        turns_per_layer=n_layer,
        trace_width_m=w_mm * 1e-3,
        trace_spacing_m=s_mm * 1e-3,
        stackup=make_stackup(3),
        layers_in_series=True,
        temp_c=temp_c,
        ground_plane_distance_m=gp_dist_m,
        ground_plane_er=4.2,
        ground_plane_thickness_m=70.0e-6,
        ground_plane_sigma=5.8e7,
    )


def eval_analytical(name: str, n_layer: int, w_mm: float, s_mm: float, gp_dist_m: float | None = None) -> Dict[str, object]:
    sp25 = make_spiral(name, n_layer, w_mm, s_mm, temp_c=25.0, gp_dist_m=gp_dist_m)
    sp100 = make_spiral(name + "_100C", n_layer, w_mm, s_mm, temp_c=100.0, gp_dist_m=gp_dist_m)

    l_h, _ = compute_spiral_inductance_greenhouse(sp25)
    m_img_h = compute_spiral_image_mutual_inductance(sp25) if gp_dist_m else 0.0
    r_dc_25, r_ac_3k_25, fr_3k_25 = compute_spiral_ac_resistance(sp25, 3e3)
    _, r_ac_250k_25, fr_250k_25 = compute_spiral_ac_resistance(sp25, 250e3)
    _, r_ac_500k_25, fr_500k_25 = compute_spiral_ac_resistance(sp25, 500e3)
    r_dc_100, r_ac_3k_100, fr_3k_100 = compute_spiral_ac_resistance(sp100, 3e3)
    _, r_ac_500k_100, fr_500k_100 = compute_spiral_ac_resistance(sp100, 500e3)
    c_par_f, srf_hz = compute_spiral_capacitance(sp25, l_h)

    q_3k = (2.0 * math.pi * 3e3 * l_h) / r_ac_3k_25
    q_500k = (2.0 * math.pi * 500e3 * l_h) / r_ac_500k_25

    return {
        "name": name,
        "ground_plane_distance_mm": round(gp_dist_m * 1e3, 4) if gp_dist_m else None,
        "L_uH": round(l_h * 1e6, 3),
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
        "dI_pp_48V_500kHz_A": round(48.0 / (4.0 * l_h * 500e3), 4) if l_h > 0 else None,
        "dI_pp_48V_250kHz_A": round(48.0 / (4.0 * l_h * 250e3), 4) if l_h > 0 else None,
    }


def run_fasthenry_check() -> Dict[str, object]:
    """Run FastHenry 3.0.1 3D PEEC on the optimized 6L coil at 25 C and 100 C."""
    print("\n--- Running FastHenry 3.0.1 3D PEEC ---")
    t0 = time.time()
    os.environ["PATH"] = "/workspace/pcb-magnetics/bin:" + os.environ.get("PATH", "")

    results = {}
    for label, temp_c, freqs in [
        ("25C", 25.0, [1.0, 3e3, 50e3, 250e3, 500e3, 1e6]),
        ("100C", 100.0, [1.0, 3e3, 500e3]),
    ]:
        sp = make_spiral(f"Opt_6L_10T_{label}", 10, 1.50, 0.25, temp_c=temp_c)
        # Generate FastHenry input using planar_engine's generator, then customize frequency list for exact points
        inp = generate_spiral_fasthenry_inp(sp, fmin_hz=3e3, fmax_hz=1e6, ndec=1.0, nwinc=3, nhinc=2)
        # Replace .freq line with exact frequency points
        freq_lines = [f".freq fmin={f:.1f} fmax={f:.1f} ndec=1" for f in freqs]
        # FastHenry accepts one .freq directive; run each key frequency or sweep 3kHz..1MHz
        # Actually, FastHenry supports multiple frequencies via .freq fmin=3e3 fmax=3e6 ndec=3 or separate fast calls.
        # Let's run clean single-frequency calls for exact 1 Hz (DC), 3 kHz, 250 kHz, 500 kHz!
        pts = {}
        base_lines = [ln for ln in inp.splitlines() if not ln.strip().lower().startswith(".freq")]
        # Insert before .end
        end_idx = next(i for i, ln in enumerate(base_lines) if ln.strip().lower() == ".end")
        for f in freqs:
            lines_f = base_lines[:end_idx] + [f".freq fmin={f:.1f} fmax={f:.1f} ndec=1"] + base_lines[end_idx:]
            inp_f = "\n".join(lines_f) + "\n"
            fh_res = run_fasthenry(inp_f, timeout_s=120.0)
            z = fh_res.z_matrices[0][0, 0]
            r_ohm = float(np.real(z))
            l_uh = float(np.imag(z) / (2.0 * math.pi * f)) * 1e6
            pts[f"{f:.0f}Hz"] = {
                "freq_hz": f,
                "R_ohm": round(r_ohm, 4),
                "L_uH": round(l_uh, 3),
                "Q": round((2.0 * math.pi * f * l_uh * 1e-6) / r_ohm, 3) if r_ohm > 0 else 0.0,
            }
            print(f"  FastHenry {label} @ {f:>9.0f} Hz: R = {r_ohm:.4f} Ohm, L = {l_uh:.3f} uH")
        results[label] = pts
    print(f"FastHenry completed in {time.time()-t0:.1f}s.")
    return results


def run_mutual_matrix() -> Dict[str, object]:
    """Compute exact 4x4 (16x16) 3D Neumann mutual inductance matrix at 55 mm pitch."""
    print("\n--- Computing 4x4 Mutual Inductance Matrix (55 mm pitch) ---")
    t0 = time.time()
    sp = make_spiral("Opt_6L_10T_Mutual", 10, 1.50, 0.25, temp_c=25.0)
    res = compute_grid_mutual_matrix(sp, rows=4, cols=4, pitch_x_mm=55.0, pitch_y_mm=55.0)
    m_uh = res.m_matrix_h * 1e6
    k_mat = res.k_matrix

    # Extract key couplings (cell 0 = (0,0), cell 1 = (0,1) adj_x, cell 4 = (1,0) adj_y, cell 5 = (1,1) diag, cell 2 = (0,2) 2-pitch)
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
        "sum_offdiag_center_cell5_uH": round(float(np.sum(m_uh[5, :]) - m_uh[5, 5]), 4),
        "eigenvalues_L_uH_min_max": [
            round(float(np.min(np.linalg.eigvalsh(m_uh))), 3),
            round(float(np.max(np.linalg.eigvalsh(m_uh))), 3),
        ],
    }
    print("Mutual matrix summary:", json.dumps(summary, indent=2))
    print(f"Mutual matrix completed in {time.time()-t0:.2f}s.")

    # Save JSON and CSV
    mut_json = {
        "summary": summary,
        "M_matrix_uH": [[round(float(v), 5) for v in row] for row in m_uh],
        "k_matrix": [[round(float(v), 6) for v in row] for row in k_mat],
    }
    (OUT_DIR / "mutual_matrix_4x4.json").write_text(json.dumps(mut_json, indent=2) + "\n")

    with open(OUT_DIR / "mutual_matrix_4x4.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Coil"] + [f"CH{i:02d}_uH" for i in range(1, 17)])
        for i in range(16):
            w.writerow([f"CH{i+1:02d}"] + [f"{m_uh[i, j]:.5f}" for j in range(16)])

    return summary


def run_fvm_current_density() -> Dict[str, object]:
    """Run kicad-current-density 2.5D FVM solver on test_single_coil.kicad_pcb at 1.5 A, 3.0 A, 6.0 A."""
    print("\n--- Running kicad-current-density 2.5D FVM Solver ---")
    t0 = time.time()
    from kicad_current_density.loader import load
    from kicad_current_density.contacts import parse_spec
    from kicad_current_density.solver import Settings, solve
    from kicad_current_density import ipc2152

    snap, _ = load(str(SINGLE_PCB), ["CH01_COIL"], False)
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
    saved_3a_res = None
    for i_a in (1.5, 3.0, 6.0):
        c_in = parse_spec(snap, f"J1_IN.1=+{i_a}", "CH01_COIL")
        c_out = parse_spec(snap, f"J1_OUT.1=-{i_a}", "CH01_COIL")
        res = solve(snap, ["CH01_COIL"], [c_in, c_out], settings)
        if i_a == 3.0:
            saved_3a_res = res

        # Extract per-layer stats
        layer_stats = {}
        for ln in res.layers:
            j_arr = res.j_amm2[ln]
            nz = j_arr[j_arr > 0.01]
            if len(nz) == 0:
                continue
            p_layer = float(np.sum(res.power_w_per_mm2[ln]) * (res.grid.h ** 2))
            layer_stats[ln] = {
                "j_max_A_mm2": round(float(np.max(nz)), 2),
                "j_p95_A_mm2": round(float(np.percentile(nz, 95)), 2),
                "j_median_A_mm2": round(float(np.median(nz)), 2),
                "power_W": round(p_layer, 4),
            }

        # Extract via stats
        via_list = []
        max_j_via = 0.0
        max_i_via = 0.0
        for v in res.vias:
            # Find max current across spans of this via
            i_v = float(getattr(v, "current_a", 0.0))
            j_v = float(getattr(v, "j_amm2", 0.0))
            dt_v = float(getattr(v, "temp_rise_c", 0.0)) if hasattr(v, "temp_rise_c") else 0.0
            max_j_via = max(max_j_via, abs(j_v))
            max_i_via = max(max_i_via, abs(i_v))
            via_list.append({
                "x": round(float(v.x), 3),
                "y": round(float(v.y), 3),
                "current_A": round(i_v, 4),
                "j_amm2": round(j_v, 2),
                "dt_c": round(dt_v, 2),
            })

        # Compute IPC-2152 internal-layer Brooks & Adam no-plane baseline for 1.50 mm x 2 oz trace
        # Internal trace: I = k * dT^0.44 * A^0.725 with k_internal = 0.024 (mils^2) or IPC-2152 curve
        # Also use kicad_current_density.ipc2152 directly if available
        ipc_dt_internal = None
        ipc_dt_external = None
        try:
            # Check ipc2152 helper signature
            if hasattr(ipc2152, "temp_rise_c"):
                ipc_dt_internal = float(ipc2152.temp_rise_c(i_a, 1.50, 70.0, internal=True))
                ipc_dt_external = float(ipc2152.temp_rise_c(i_a, 1.50, 70.0, internal=False))
            elif hasattr(ipc2152, "rise_c"):
                ipc_dt_internal = float(ipc2152.rise_c(i_a, 1.50, 70.0, internal=True))
                ipc_dt_external = float(ipc2152.rise_c(i_a, 1.50, 70.0, internal=False))
        except Exception as e:
            print("  ipc2152 helper note:", e)

        # Fallback standard IPC-2221/IPC-2152 internal no-plane formula:
        # A_mils2 = (1.50 mm / 0.0254) * (0.070 mm / 0.0254) = 59.055 * 2.7559 = 162.75 mils^2
        # IPC-2152 internal no-plane (Brooks & Adam): dT = (I / (0.024 * A^0.725))^(1/0.44) (conservative upper bound)
        a_mils2 = (1.50 / 0.0254) * (0.070 / 0.0254)
        if ipc_dt_internal is None:
            ipc_dt_internal = (i_a / (0.024 * (a_mils2 ** 0.725))) ** (1.0 / 0.44)
            ipc_dt_external = (i_a / (0.048 * (a_mils2 ** 0.725))) ** (1.0 / 0.44)

        r_eff = float(res.r_eff_ohm) if hasattr(res, "r_eff_ohm") else float(res.v_drop_v / i_a)
        v_drop = float(res.v_drop_v) if hasattr(res, "v_drop_v") else float(r_eff * i_a)
        p_tot = float(res.power_w) if hasattr(res, "power_w") else float(v_drop * i_a)

        fvm_runs[f"{i_a:.1f}A"] = {
            "current_A": i_a,
            "R_fvm_25C_ohm": round(r_eff, 4),
            "V_drop_V": round(v_drop, 4),
            "P_total_W": round(p_tot, 4),
            "layers": layer_stats,
            "via_count": len(via_list),
            "via_max_I_A": round(max_i_via, 4),
            "via_max_J_A_mm2": round(max_j_via, 2),
            "ipc2152_internal_no_plane_dT_C": round(ipc_dt_internal, 2),
            "ipc2152_internal_no_plane_Tmax_C": round(25.0 + ipc_dt_internal, 2),
            "ipc2152_external_no_plane_dT_C": round(ipc_dt_external, 2),
            "ipc2152_external_no_plane_Tmax_C": round(25.0 + ipc_dt_external, 2),
            "vias": via_list,
        }
        print(
            f"  FVM @ {i_a:.1f} A: R_eff = {r_eff:.4f} Ohm, V_drop = {v_drop:.3f} V, P = {p_tot:.3f} W, "
            f"max_via_I = {max_i_via:.3f} A, max_via_J = {max_j_via:.1f} A/mm^2, "
            f"IPC-2152 int dT = {ipc_dt_internal:.1f} C (Tmax = {25+ipc_dt_internal:.1f} C)"
        )

    # Save 3A FVM J-field for plotting
    if saved_3a_res is not None:
        np.savez_compressed(
            OUT_DIR / "fvm_3a_fields.npz",
            x0=saved_3a_res.grid.x0,
            y0=saved_3a_res.grid.y0,
            h=saved_3a_res.grid.h,
            j_F_Cu=saved_3a_res.j_amm2["F.Cu"],
            j_In1_Cu=saved_3a_res.j_amm2["In1.Cu"],
            j_In5_Cu=saved_3a_res.j_amm2["In5.Cu"],
        )

    print(f"FVM completed in {time.time()-t0:.2f}s.")
    return fvm_runs


def main():
    # 1. Analytical comparison
    an_base_free = eval_analytical("Baseline_11T_1p20_0p40_Free", 11, 1.20, 0.40, gp_dist_m=None)
    an_base_l7 = eval_analytical("Baseline_11T_1p20_0p40_SolidL7", 11, 1.20, 0.40, gp_dist_m=D_L6_L7_M)
    an_opt_free = eval_analytical("Opt_10T_1p50_0p25_Free", 10, 1.50, 0.25, gp_dist_m=None)
    an_opt_l7 = eval_analytical("Opt_10T_1p50_0p25_SolidL7", 10, 1.50, 0.25, gp_dist_m=D_L6_L7_M)

    print("=== Analytical Results ===")
    for r in (an_base_free, an_base_l7, an_opt_free, an_opt_l7):
        print(json.dumps(r))

    # 2. FastHenry 3.0.1 3D PEEC
    fh_results = run_fasthenry_check()

    # 3. 4x4 Mutual Inductance Matrix
    mut_summary = run_mutual_matrix()

    # 4. kicad-current-density 2.5D FVM
    fvm_results = run_fvm_current_density()

    # Save complete validation_results.json
    full = {
        "analytical": {
            "baseline_free_space": an_base_free,
            "baseline_solid_L7_image_limit": an_base_l7,
            "optimized_free_space": an_opt_free,
            "optimized_solid_L7_image_limit": an_opt_l7,
        },
        "fasthenry_3d_peec": fh_results,
        "mutual_inductance_4x4": mut_summary,
        "fvm_2p5d_current_density": fvm_results,
    }
    out_path = OUT_DIR / "validation_results.json"
    out_path.write_text(json.dumps(full, indent=2) + "\n")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
