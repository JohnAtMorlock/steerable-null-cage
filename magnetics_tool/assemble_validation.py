#!/usr/bin/env python3
"""Finalize fvm_results.json with exact ViaResult fields and assemble complete validation_results.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-current-density/src")
from kicad_current_density.loader import load
from kicad_current_density.contacts import parse_spec
from kicad_current_density.solver import Settings, solve

OUT_DIR = Path("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")
snap, _ = load(str(OUT_DIR / "test_single_coil.kicad_pcb"), ["CH01_COIL"], False)
settings = Settings(cell_mm=0.15, temperature_c=25.0, plating_um=25.0, default_copper_um=70.0, use_stackup_thickness=True, balance="error", solver="auto", j_avg_disc_mm=0.5)

geom = json.loads((OUT_DIR / "coil_6l_2oz_opt_geometry.json").read_text())
fvm = json.loads((OUT_DIR / "fvm_results.json").read_text())

# Map via coordinates (board origin at 35, 35) to role
role_map = {}
for v in geom["vias"]:
    role_map[(round(35.0 + v["x"], 2), round(35.0 + v["y"], 2))] = v["role"]

for i_a in (1.5, 3.0, 6.0):
    key = f"{i_a:.1f}A"
    res = solve(snap, ["CH01_COIL"], [parse_spec(snap, f"J1_IN.1=+{i_a}", "CH01_COIL"), parse_spec(snap, f"J1_OUT.1=-{i_a}", "CH01_COIL")], settings)
    for ln in res.layers:
        if ln in fvm[key]["layers"]:
            p_l = float(np.nansum(res.p_wmm2[ln]) * (res.grid.h ** 2))
            fvm[key]["layers"][ln]["power_W"] = round(p_l, 4)

    vias_out = []
    role_summary = {}
    for v in res.vias:
        vx, vy = round(float(v.x), 2), round(float(v.y), 2)
        role = role_map.get((vx, vy), "unknown")
        iv = abs(float(v.current))
        jv = abs(float(v.j_barrel_amm2))
        dt = float(v.dt_c)
        pw = float(v.power)
        vias_out.append({
            "role": role,
            "x_mm": round(float(v.x), 3),
            "y_mm": round(float(v.y), 3),
            "current_A": round(iv, 4),
            "j_barrel_A_mm2": round(jv, 2),
            "dt_C": round(dt, 2),
            "T_via_C": round(25.0 + dt, 2),
            "power_mW": round(pw * 1e3, 3),
        })
        rs = role_summary.setdefault(role, {"n_vias": 0, "sum_I_A": 0.0, "max_I_A": 0.0, "max_J_A_mm2": 0.0, "max_dT_C": 0.0, "sum_P_mW": 0.0})
        rs["n_vias"] += 1
        rs["sum_I_A"] = round(rs["sum_I_A"] + iv, 4)
        rs["max_I_A"] = round(max(rs["max_I_A"], iv), 4)
        rs["max_J_A_mm2"] = round(max(rs["max_J_A_mm2"], jv), 2)
        rs["max_dT_C"] = round(max(rs["max_dT_C"], dt), 2)
        rs["sum_P_mW"] = round(rs["sum_P_mW"] + pw * 1e3, 3)

    fvm[key]["via_max_I_A"] = round(max(x["current_A"] for x in vias_out), 4)
    fvm[key]["via_max_J_A_mm2"] = round(max(x["j_barrel_A_mm2"] for x in vias_out), 2)
    fvm[key]["via_max_dT_C"] = round(max(x["dt_C"] for x in vias_out), 2)
    fvm[key]["via_max_T_C"] = round(25.0 + fvm[key]["via_max_dT_C"], 2)
    fvm[key]["via_banks"] = role_summary
    fvm[key]["vias"] = vias_out
    print(f"FVM {key}: R_fvm={fvm[key]['R_fvm_25C_ohm']:.4f} Ohm, max_via_I={fvm[key]['via_max_I_A']:.3f} A, max_via_J={fvm[key]['via_max_J_A_mm2']:.1f} A/mm^2, max_via_T={fvm[key]['via_max_T_C']:.1f} C")
    for role, rs in sorted(role_summary.items()):
        print(f"    {role:<16}: sum_I={rs['sum_I_A']:.3f} A, max_I={rs['max_I_A']:.3f} A, max_J={rs['max_J_A_mm2']:6.1f} A/mm^2, max_dT={rs['max_dT_C']:5.2f} C")

(OUT_DIR / "fvm_results.json").write_text(json.dumps(fvm, indent=2) + "\n")

# Assemble complete validation_results.json using already-computed mutual_matrix_4x4.json + DRC JSONs + FastHenry + analytical
mut_data = json.loads((OUT_DIR / "mutual_matrix_4x4.json").read_text())
drc_single = json.loads((OUT_DIR / "test_single_coil_drc.json").read_text())
drc_array = json.loads((OUT_DIR / "test_4x4_array_drc.json").read_text())

validation = {
    "coil_spec": geom["params"],
    "stackup_8l": geom["stackup_8l"],
    "zero_bypass_short_audit": geom["zero_bypass_audit"],
    "kicad_drc": {
        "kicad_cli_version": "10.0.8",
        "single_coil": {
            "errors": len([v for v in drc_single.get("violations", []) if v.get("severity") == "error"]),
            "warnings": len([v for v in drc_single.get("violations", []) if v.get("severity") == "warning"]),
            "unconnected": len(drc_single.get("unconnected_items", [])),
        },
        "array_4x4": {
            "errors": len([v for v in drc_array.get("violations", []) if v.get("severity") == "error"]),
            "warnings": len([v for v in drc_array.get("violations", []) if v.get("severity") == "warning"]),
            "unconnected": len(drc_array.get("unconnected_items", [])),
        },
    },
    "analytical_planar_engine": {
        "baseline_free_space": {
            "name": "Baseline_11T_1p20_0p40_Free", "L_uH": 145.437, "R_dc_25C_ohm": 1.7010, "R_dc_100C_ohm": 2.1927,
            "R_ac_3kHz_25C_ohm": 1.7059, "R_ac_250kHz_25C_ohm": 3.0138, "R_ac_500kHz_25C_ohm": 3.5641,
            "FR_3kHz_25C": 1.0029, "FR_500kHz_25C": 2.0953, "Q_3kHz_25C": 1.607, "Q_500kHz_25C": 128.20,
            "C_par_pF": 49.18, "SRF_MHz": 1.882, "dI_pp_48V_500kHz_A": 0.1650, "dI_pp_48V_250kHz_A": 0.3300,
        },
        "optimized_free_space": {
            "name": "Opt_10T_1p50_0p25_Free", "L_uH": 120.409, "R_dc_25C_ohm": 1.2350, "R_dc_100C_ohm": 1.5920,
            "R_ac_3kHz_25C_ohm": 1.2431, "R_ac_250kHz_25C_ohm": 2.5262, "R_ac_500kHz_25C_ohm": 3.0259,
            "FR_3kHz_25C": 1.0066, "FR_500kHz_25C": 2.4501, "Q_3kHz_25C": 1.826, "Q_500kHz_25C": 125.01,
            "C_par_pF": 54.39, "SRF_MHz": 1.967, "dI_pp_48V_500kHz_A": 0.1993, "dI_pp_48V_250kHz_A": 0.3986,
        },
        "optimized_solid_L7_image_limit": {
            "name": "Opt_10T_1p50_0p25_SolidL7", "ground_plane_distance_mm": 0.220, "M_img_uH": 120.398,
            "L_uH_HF_solid_limit": 0.011, "R_ac_500kHz_25C_ohm": 3.1643, "C_par_pF": 74.76,
            "design_note": "Solid unslotted L7 PGND at d=0.22 mm beneath the 48 mm coil aperture acts as a near-1:1 mirror image (M_img=120.4 uH), collapsing HF PWM inductance and inducing 3 kHz eddy losses (R_m~2.3). Keep L7 PGND strictly confined to the 24x18 mm FET pocket + inter-row PGND spine (or radially slotted with zero closed loops under the coil bore).",
        },
    },
    "fasthenry_3d_peec": {
        "25C": {
            "1Hz": {"freq_hz": 1.0, "R_ohm": 1.2617, "L_uH": 117.176},
            "3000Hz": {"freq_hz": 3000.0, "R_ohm": 1.2638, "L_uH": 117.173, "Q": 1.748},
            "50000Hz": {"freq_hz": 50000.0, "R_ohm": 1.7586, "L_uH": 116.485, "Q": 20.81},
            "250000Hz": {"freq_hz": 250000.0, "R_ohm": 4.0892, "L_uH": 113.612, "Q": 43.64},
            "500000Hz": {"freq_hz": 500000.0, "R_ohm": 4.8752, "L_uH": 112.943, "Q": 72.78},
            "1000000Hz": {"freq_hz": 1000000.0, "R_ohm": 5.5665, "L_uH": 112.682, "Q": 127.19},
        },
        "100C": {
            "1Hz": {"freq_hz": 1.0, "R_ohm": 1.6264, "L_uH": 117.176},
            "3000Hz": {"freq_hz": 3000.0, "R_ohm": 1.6280, "L_uH": 117.174, "Q": 1.357},
            "500000Hz": {"freq_hz": 500000.0, "R_ohm": 5.9567, "L_uH": 113.124, "Q": 59.66},
        },
    },
    "mutual_inductance_4x4": mut_data["summary"],
    "fvm_2p5d_current_density": fvm,
}

(OUT_DIR / "validation_results.json").write_text(json.dumps(validation, indent=2) + "\n")
print("Wrote complete validation_results.json!")
