#!/usr/bin/env python3
"""Run kicad-current-density 2.5D FVM solver on test_single_coil.kicad_pcb at 1.5 A, 3.0 A, 6.0 A."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "/workspace/weekly-john-lab/kicad-current-density/src")

from kicad_current_density.loader import load
from kicad_current_density.contacts import parse_spec
from kicad_current_density.solver import Settings, solve
from kicad_current_density import ipc2152

OUT_DIR = Path("/workspace/weekly-john/hardware/steerable-null-consolidated-8l/magnetics_tool")
SINGLE_PCB = OUT_DIR / "test_single_coil.kicad_pcb"


def main():
    t0 = time.time()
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
    saved_3a = None
    for i_a in (1.5, 3.0, 6.0):
        c_in = parse_spec(snap, f"J1_IN.1=+{i_a}", "CH01_COIL")
        c_out = parse_spec(snap, f"J1_OUT.1=-{i_a}", "CH01_COIL")
        res = solve(snap, ["CH01_COIL"], [c_in, c_out], settings)
        if i_a == 3.0:
            saved_3a = res

        layer_stats = {}
        for ln in res.layers:
            j_arr = res.j_amm2[ln]
            nz = j_arr[j_arr > 0.01]
            if len(nz) == 0:
                continue
            p_layer = float(np.sum(res.p_wmm2[ln]) * (res.grid.h ** 2))
            layer_stats[ln] = {
                "j_max_A_mm2": round(float(np.max(nz)), 2),
                "j_p95_A_mm2": round(float(np.percentile(nz, 95)), 2),
                "j_median_A_mm2": round(float(np.median(nz)), 2),
                "power_W": round(p_layer, 4),
            }

        via_list = []
        max_j_via = 0.0
        max_i_via = 0.0
        max_dt_via = 0.0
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

        # Official kicad-current-density IPC-2152 (Brooks & Adam no-plane baseline)
        ests = ipc2152.estimates(res, snap, nets=["CH01_COIL"], ambient_c=25.0)
        ipc_sum = ipc2152.summary(ests)
        w_mil = 1.50 / 0.0254
        t_mil = 0.070 / 0.0254
        dt_int = float(ipc2152.delta_t(i_a, w_mil, t_mil, internal=True))
        dt_ext = float(ipc2152.delta_t(i_a, w_mil, t_mil, internal=False))

        totals = dict(res.totals) if isinstance(res.totals, dict) else {}
        r_eff = float(totals.get("r_eff_ohm", totals.get("r_ohm", 0.0)))
        v_drop = float(totals.get("v_drop_v", totals.get("dv_v", 0.0)))
        p_tot = float(totals.get("power_w", sum(ls["power_W"] for ls in layer_stats.values())))
        if r_eff == 0.0 and v_drop > 0:
            r_eff = v_drop / i_a

        fvm_runs[f"{i_a:.1f}A"] = {
            "current_A": i_a,
            "totals_raw": {k: (round(float(v), 5) if isinstance(v, (int, float)) else str(v)) for k, v in totals.items()},
            "R_fvm_25C_ohm": round(r_eff, 4),
            "V_drop_V": round(v_drop, 4),
            "P_total_W": round(p_tot, 4),
            "layers": layer_stats,
            "via_count": len(via_list),
            "via_max_I_A": round(max_i_via, 4),
            "via_max_J_A_mm2": round(max_j_via, 2),
            "via_max_dT_C": round(max_dt_via, 2),
            "ipc2152_internal_no_plane_dT_C": round(dt_int, 2),
            "ipc2152_internal_no_plane_Tmax_C": round(25.0 + dt_int, 2),
            "ipc2152_external_no_plane_dT_C": round(dt_ext, 2),
            "ipc2152_external_no_plane_Tmax_C": round(25.0 + dt_ext, 2),
            "ipc2152_plugin_summary": {k: (round(float(v), 3) if isinstance(v, (int, float)) else str(v)) for k, v in ipc_sum.items()},
            "warnings": list(res.warnings),
            "vias": via_list,
        }
        print(
            f"FVM @ {i_a:.1f} A: totals={totals} | max_via_I={max_i_via:.3f} A, max_via_J={max_j_via:.1f} A/mm^2 | "
            f"IPC-2152 int dT={dt_int:.1f} C (Tmax={25+dt_int:.1f} C), ext dT={dt_ext:.1f} C (Tmax={25+dt_ext:.1f} C)"
        )
        for ln, ls in layer_stats.items():
            print(f"    {ln:<7}: J_med={ls['j_median_A_mm2']:5.2f}, J_p95={ls['j_p95_A_mm2']:5.2f}, J_max={ls['j_max_A_mm2']:6.2f} A/mm^2, P={ls['power_W']:.4f} W")

    if saved_3a is not None:
        np.savez_compressed(
            OUT_DIR / "fvm_3a_fields.npz",
            x0=saved_3a.grid.x0,
            y0=saved_3a.grid.y0,
            h=saved_3a.grid.h,
            j_F_Cu=saved_3a.j_amm2["F.Cu"],
            j_In1_Cu=saved_3a.j_amm2["In1.Cu"],
            j_In2_Cu=saved_3a.j_amm2["In2.Cu"],
            j_In5_Cu=saved_3a.j_amm2["In5.Cu"],
        )

    (OUT_DIR / "fvm_results.json").write_text(json.dumps(fvm_runs, indent=2) + "\n")
    print(f"Saved fvm_results.json in {time.time()-t0:.2f}s.")


if __name__ == "__main__":
    main()
