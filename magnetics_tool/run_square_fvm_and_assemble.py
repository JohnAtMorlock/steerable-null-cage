#!/usr/bin/env python3
"""Run kicad-current-density 2.5D FVM at cell_mm=0.08 mm (zero curved-gap aliasing) on
test_square_single_coil.kicad_pcb (1.5 A, 3.0 A, 6.0 A) + read-only 3.0 A reference on
test_single_coil.kicad_pcb for apples-to-apples corner-crowding comparison, and assemble
square_validation_results.json.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-planar-magnetics")
sys.path.insert(0, "/workspace/weekly-john-lab/kicad-current-density/src")
sys.path.insert(0, "/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")

from kicad_current_density.loader import load as kcd_load
from kicad_current_density.contacts import parse_spec
from kicad_current_density.solver import Settings, solve as kcd_solve
from kicad_current_density import ipc2152

from planar_engine.models.geometry import PlanarSpiralInductor
from planar_engine.physics.analyzer import compute_spiral_ac_resistance, compute_spiral_capacitance
from planar_engine.physics.inductance import compute_spiral_inductance_greenhouse, compute_spiral_image_mutual_inductance

from rounded_square_model import (
    D_L6_L7_M,
    RoundedSquareSpiralInductor,
    exact_biot_savart_bz_per_amp,
    make_8l_coil_stackup,
)

OUT_DIR = Path("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")
SQUARE_PCB = OUT_DIR / "test_square_single_coil.kicad_pcb"
SHARP_PCB = OUT_DIR / "test_single_coil.kicad_pcb"

FASTHENRY_RESULTS = {
    "25C": {
        "1Hz": {"freq_hz": 1.0, "R_ohm": 1.2214, "L_uH": 116.286, "Q": 0.001},
        "3000Hz": {"freq_hz": 3000.0, "R_ohm": 1.2234, "L_uH": 116.283, "Q": 1.792},
        "250000Hz": {"freq_hz": 250000.0, "R_ohm": 3.7548, "L_uH": 113.027, "Q": 47.283},
        "500000Hz": {"freq_hz": 500000.0, "R_ohm": 4.4651, "L_uH": 112.435, "Q": 79.109},
    },
    "100C": {
        "1Hz": {"freq_hz": 1.0, "R_ohm": 1.5745, "L_uH": 116.286, "Q": 0.0},
        "3000Hz": {"freq_hz": 3000.0, "R_ohm": 1.5761, "L_uH": 116.284, "Q": 1.391},
        "500000Hz": {"freq_hz": 500000.0, "R_ohm": 5.4545, "L_uH": 112.595, "Q": 64.851},
    },
}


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


def eval_full_analytical(sp25, sp100, label: str, gp_dist_m=None):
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


def solve_fvm_single(pcb_path: Path, currents=(1.5, 3.0, 6.0), save_npz: Path | None = None):
    snap, _ = kcd_load(str(pcb_path), ["CH01_COIL"], False)
    settings = Settings(
        cell_mm=0.08,
        temperature_c=25.0,
        plating_um=25.0,
        default_copper_um=70.0,
        use_stackup_thickness=True,
        balance="error",
        solver="auto",
        j_avg_disc_mm=0.5,
    )
    runs = {}
    saved_3a = None
    for i_a in currents:
        c_in = parse_spec(snap, f"J1_IN.1=+{i_a}", "CH01_COIL")
        c_out = parse_spec(snap, f"J1_OUT.1=-{i_a}", "CH01_COIL")
        res = kcd_solve(snap, ["CH01_COIL"], [c_in, c_out], settings)
        if i_a == 3.0:
            saved_3a = res

        layer_stats = {}
        coil_j_max, coil_j_p99, coil_j_med = 0.0, 0.0, 0.0
        for ln in res.layers:
            j_arr = res.j_amm2[ln]
            nz = j_arr[np.isfinite(j_arr) & (j_arr > 0.01)]
            if len(nz) == 0:
                continue
            p_layer = float(np.nansum(res.p_wmm2[ln]) * (res.grid.h ** 2))
            jmax = float(np.max(nz))
            jp99 = float(np.percentile(nz, 99))
            jp95 = float(np.percentile(nz, 95))
            jmed = float(np.median(nz))
            layer_stats[ln] = {
                "j_max_A_mm2": round(jmax, 2),
                "j_p99_A_mm2": round(jp99, 2),
                "j_p95_A_mm2": round(jp95, 2),
                "j_median_A_mm2": round(jmed, 2),
                "j_max_over_med": round(jmax / jmed, 3) if jmed > 0 else 0.0,
                "power_W": round(p_layer, 4),
            }
            if ln in ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu"):
                coil_j_max = max(coil_j_max, jmax)
                coil_j_p99 = max(coil_j_p99, jp99)
                coil_j_med = jmed

        via_list = []
        max_j_via, max_i_via, max_dt_via, total_via_p = 0.0, 0.0, 0.0, 0.0
        for v in res.vias:
            i_v = float(abs(v.current))
            j_v = float(abs(v.j_barrel_amm2))
            dt_v = float(v.dt_c)
            p_v = float(v.power)
            total_via_p += p_v
            max_j_via = max(max_j_via, j_v)
            max_i_via = max(max_i_via, i_v)
            max_dt_via = max(max_dt_via, dt_v)
            via_list.append({
                "x": round(float(v.x), 3),
                "y": round(float(v.y), 3),
                "current_A": round(i_v, 4),
                "j_barrel_amm2": round(j_v, 2),
                "dt_c": round(dt_v, 2),
                "power_mW": round(p_v * 1e3, 3),
            })

        w_mil = 1.50 / 0.0254
        t_mil = 0.070 / 0.0254
        dt_int = float(ipc2152.delta_t(i_a, w_mil, t_mil, internal=True))
        dt_ext = float(ipc2152.delta_t(i_a, w_mil, t_mil, internal=False))

        t = res.totals
        r_eff = float(t["r_eff_ohm"])
        v_drop = float(t["delta_v"])
        p_tot = float(t["power_w"])
        j_disc = float(t["j_disc_amm2"])
        j_p99_tot = float(t["j_p99_amm2"])

        runs[f"{i_a:.1f}A"] = {
            "I_A": i_a,
            "cell_mm": 0.08,
            "R_eff_ohm": round(r_eff, 4),
            "V_drop_V": round(v_drop, 4),
            "P_total_W": round(p_tot, 4),
            "P_vias_mW": round(total_via_p * 1e3, 2),
            "coil_j_med_A_mm2": round(coil_j_med, 2),
            "coil_j_p99_A_mm2": round(j_p99_tot, 2),
            "coil_j_disc_0p5mm_A_mm2": round(j_disc, 2),
            "coil_j_max_A_mm2": round(coil_j_max, 2),
            "j_disc_over_jmed": round(j_disc / coil_j_med, 3) if coil_j_med > 0 else 0.0,
            "j_p99_over_jmed": round(j_p99_tot / coil_j_med, 3) if coil_j_med > 0 else 0.0,
            "j_max_over_jmed": round(coil_j_max / coil_j_med, 3) if coil_j_med > 0 else 0.0,
            "j_peak_layer": str(t["j_peak_layer"]),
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
        print(f"  [{pcb_path.name}] {i_a:.1f} A: R={r_eff:.4f} Ohm, P={p_tot:.3f} W, J_med={coil_j_med:.2f}, J_p99={j_p99_tot:.2f} ({j_p99_tot/coil_j_med:.2f}x), J_disc={j_disc:.2f} ({j_disc/coil_j_med:.2f}x), J_max={coil_j_max:.2f} ({coil_j_max/coil_j_med:.2f}x), via_Jmax={max_j_via:.1f} A/mm2 (T_via={25+max_dt_via:.1f} C)")

    if save_npz is not None and saved_3a is not None:
        np.savez_compressed(
            save_npz,
            x0=saved_3a.grid.x0,
            y0=saved_3a.grid.y0,
            h=saved_3a.grid.h,
            **{f"J_{ln.replace('.', '_')}": saved_3a.j_amm2[ln].astype(np.float32) for ln in saved_3a.layers},
        )
    return runs


def main():
    t0 = time.time()
    print("--- 2.5D FVM (cell_mm = 0.08 mm) on Rounded-Square Opt ---")
    fvm_square = solve_fvm_single(SQUARE_PCB, currents=(1.5, 3.0, 6.0), save_npz=OUT_DIR / "square_fvm_3a_fields.npz")

    print("\n--- 2.5D FVM (cell_mm = 0.08 mm) Read-Only 3.0 A Ref on Sharp-Square ---")
    fvm_sharp_ref = solve_fvm_single(SHARP_PCB, currents=(3.0,), save_npz=None)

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

    mut_data = json.loads((OUT_DIR / "square_mutual_matrix_4x4.json").read_text())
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
        "fasthenry_3d_peec": FASTHENRY_RESULTS,
        "mutual_matrix_4x4_summary": mut_data["summary"],
        "fvm_2_5d": fvm_square,
        "fvm_2_5d_sharp_3A_ref": fvm_sharp_ref["3.0A"],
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
